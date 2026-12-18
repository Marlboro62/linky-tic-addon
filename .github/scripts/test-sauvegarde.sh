#!/bin/bash
# Essai de la sauvegarde Home Assistant à chaud dans l'image construite (mode démo : pas besoin de Home Assistant).
#  1. « avant » copie la base et pose le marqueur ; « apres » nettoie.
#  2. Restauration simulée : fichiers PostgreSQL absents (exclus des sauvegardes) => base recréée depuis la copie.
#  3. Copie oubliée (« apres » non lancé) avec la base en place : copie supprimée, base intacte.
set -euo pipefail
IMAGE=${1:-linky-tic:test}
DATA=$(mktemp -d)
PARTAGE=$(mktemp -d)
chmod 755 "$DATA"  # comme /data dans Home Assistant : PostgreSQL (utilisateur postgres) doit pouvoir y entrer
echo '{"mode_demo": true, "signaux": false, "rte_tempo": false}' > "$DATA/options.json"
NOM=linky-essai-sauvegarde

attendre() {  # attendre <texte> [n] : le texte apparaît au moins n fois dans le journal (120 s au plus)
  for _ in $(seq 120); do
    [ "$(docker logs "$NOM" 2>&1 | grep -c "$1" || true)" -ge "${2:-1}" ] && return 0
    sleep 1
  done
  echo "Introuvable dans le journal : $1"; docker logs "$NOM" 2>&1 | tail -40; exit 1
}
sql() { docker exec "$NOM" sh -c "runuser -u postgres -- \$(ls -d /usr/lib/postgresql/*/bin | sort -V | tail -1)/psql -d linky_tic -v ON_ERROR_STOP=1 -tA -c \"$1\""; }
nettoyer() { docker rm -f "$NOM" >/dev/null 2>&1 || true; sudo rm -rf "$DATA" "$PARTAGE"; }
trap nettoyer EXIT

# PROFIL_APPARMOR=linky_tic : le conteneur (et docker exec) tourne sous le profil de l'add-on, chargé avant
docker run -d --name "$NOM" ${PROFIL_APPARMOR:+--security-opt apparmor=$PROFIL_APPARMOR} -v "$DATA:/data" -v "$PARTAGE:/share" "$IMAGE" >/dev/null
attendre "Interface web sur le port"
if [ -n "${PROFIL_APPARMOR:-}" ]; then
  [ "$(docker inspect -f '{{.AppArmorProfile}}' "$NOM")" = "$PROFIL_APPARMOR" ] || { echo "Profil AppArmor non appliqué"; exit 1; }
  docker exec "$NOM" cat /proc/1/attr/current
fi
# HEALTHCHECK de l'image (suivi par le watchdog du Supervisor) : il doit réussir une fois l'interface prête
docker exec "$NOM" sh -c "$(docker inspect -f '{{index .Config.Healthcheck.Test 1}}' "$NOM")" && echo "HEALTHCHECK : OK"
sql "CREATE TABLE essai_sauvegarde (x int); INSERT INTO essai_sauvegarde VALUES (42)" >/dev/null

echo "0. copie dans un dossier de /share (rotation : 2 copies gardées)"
docker exec -i "$NOM" python - <<'PY'
import asyncio
from linky_tic import sauvegarde as sv
c = sv.ConfigDossier(chemin="/share/nas/linky_tic", garder=2, exiger_reseau=False)
print(asyncio.run(sv.tester_dossier(c, sv.RACINES_ADDON)))
for j in (1, 2, 3):
    asyncio.run(sv.copier_dossier(c, sv.RACINES_ADDON, f"linky_tic_2026010{j}-0300.sql.gz", b"essai"))
PY
[ "$(sudo ls "$PARTAGE/nas/linky_tic" | tr '\n' ' ')" = "linky_tic_20260102-0300.sql.gz linky_tic_20260103-0300.sql.gz " ]

echo "1. avant / apres"
docker exec "$NOM" linky-sauvegarde avant
sudo test -s "$DATA/sauvegarde_ha/linky_tic.dump" && sudo test -f "$DATA/sauvegarde_ha/A_RESTAURER"
docker exec "$NOM" linky-sauvegarde apres
sudo test ! -e "$DATA/sauvegarde_ha"

echo "2. restauration (fichiers PostgreSQL absents, comme après une restauration)"
docker exec "$NOM" linky-sauvegarde avant
sql "INSERT INTO essai_sauvegarde VALUES (99)" >/dev/null  # après la copie : ne doit pas revenir
docker stop "$NOM" >/dev/null
sudo rm -rf "$DATA/postgres" "$DATA/pglog"
docker start "$NOM" >/dev/null
attendre "Base restaurée depuis la sauvegarde Home Assistant"
attendre "Interface web sur le port" 2
[ "$(sql "SELECT string_agg(x::text, ',' ORDER BY x) FROM essai_sauvegarde")" = "42" ]
[ "$(sql "SELECT tableowner FROM pg_tables WHERE tablename = 'essai_sauvegarde'")" = "linky_tic" ]
sudo test ! -e "$DATA/sauvegarde_ha"

echo "3. copie oubliée, base en place : rien n'est restauré"
docker exec "$NOM" linky-sauvegarde avant
sql "INSERT INTO essai_sauvegarde VALUES (7)" >/dev/null
docker restart "$NOM" >/dev/null
attendre "Copie de sauvegarde restante supprimée"
attendre "Interface web sur le port" 3
[ "$(sql "SELECT string_agg(x::text, ',' ORDER BY x) FROM essai_sauvegarde")" = "7,42" ]
sudo test ! -e "$DATA/sauvegarde_ha"
echo "Sauvegarde à chaud : OK"

#!/bin/bash
# Linky TIC : PostgreSQL intégré (dans /data, inclus dans les sauvegardes) puis l'application.
set -euo pipefail

PGDATA=/data/postgres
PG_BIN=$(ls -d /usr/lib/postgresql/*/bin | sort -V | tail -1)
DB_NAME=linky_tic
DB_USER=linky_tic

log() { echo "[linky-tic] $*"; }
gen() { head -c "$1" /dev/urandom | od -An -tx1 | tr -d ' \n'; }

[ -s /data/pg_password ] || gen 24 > /data/pg_password
chmod 600 /data/pg_password
PGPASS=$(cat /data/pg_password)

mkdir -p /run/postgresql "$PGDATA" /data/pglog
chown postgres:postgres /run/postgresql "$PGDATA" /data/pglog
# Après une restauration, les fichiers peuvent appartenir à root : PostgreSQL refuserait de démarrer
if [ -n "$(find "$PGDATA" /data/pglog ! -user postgres -print -quit 2>/dev/null)" ]; then
  log "Droits des fichiers PostgreSQL corrigés"
  chown -R postgres:postgres "$PGDATA" /data/pglog
fi
chmod 700 "$PGDATA"
# Verrou laissé par un arrêt brutal
PG_PID=$(head -n 1 "$PGDATA/postmaster.pid" 2>/dev/null || true)
if [ -n "$PG_PID" ] && [ "$(cat "/proc/$PG_PID/comm" 2>/dev/null)" != "postgres" ]; then
  log "Verrou PostgreSQL d'un arrêt précédent supprimé"
  rm -f "$PGDATA/postmaster.pid"
fi
# Restauration d'une sauvegarde Home Assistant à chaud : la base est recréée depuis la copie faite par pg_dump
# (ses fichiers sont exclus des sauvegardes : après une restauration, $PGDATA est vide). Si la base existe, la copie
# est un reste d'une sauvegarde dont l'étape « apres » n'a pas tourné : elle est simplement supprimée.
RESTAURER=""
if [ -f /data/sauvegarde_ha/A_RESTAURER ] && [ -s /data/sauvegarde_ha/linky_tic.dump ]; then
  if [ -s "$PGDATA/PG_VERSION" ]; then
    log "Copie de sauvegarde restante supprimée (la base est en place)"
    rm -rf /data/sauvegarde_ha
  else
    RESTAURER=/data/sauvegarde_ha/linky_tic.dump
    log "Restauration d'une sauvegarde Home Assistant du $(cat /data/sauvegarde_ha/A_RESTAURER) : base recréée"
  fi
fi
if [ ! -s "$PGDATA/PG_VERSION" ]; then
  log "Première installation : création de la base PostgreSQL"
  runuser -u postgres -- "$PG_BIN/initdb" -D "$PGDATA" -U postgres -E UTF8 --locale=C.UTF-8 \
    --auth-local=trust --auth-host=scram-sha-256
fi

# Accès réseau facultatifs : grafana_ro (lecture seule) et linky_admin (lecture-écriture) ; PostgreSQL écoute alors
# sur le réseau. Mode démo : base séparée linky_tic_demo, la vraie base n'est pas touchée.
GRAFANA_PASS=$(jq -r '.grafana_password // ""' /data/options.json 2>/dev/null || true)
ADMIN_PASS=$(jq -r '.admin_password // ""' /data/options.json 2>/dev/null || true)
MODE_DEMO=$(jq -r '.mode_demo // false' /data/options.json 2>/dev/null || echo false)
APP_DB=$DB_NAME
[ "$MODE_DEMO" = "true" ] && APP_DB=linky_tic_demo
PG_LISTEN="127.0.0.1"
HBA="$PGDATA/pg_hba.conf"
sed -i '/# linky-tic-grafana$/d; /# linky-tic-admin$/d' "$HBA"
if [ -n "$GRAFANA_PASS" ]; then
  echo "host $DB_NAME grafana_ro 0.0.0.0/0 scram-sha-256 # linky-tic-grafana" >> "$HBA"
  PG_LISTEN="*"
fi
if [ -n "$ADMIN_PASS" ]; then
  echo "host $DB_NAME,linky_tic_demo linky_admin 0.0.0.0/0 scram-sha-256 # linky-tic-admin" >> "$HBA"
  PG_LISTEN="*"
fi

log "Démarrage de PostgreSQL ($("$PG_BIN/postgres" --version))"
runuser -u postgres -- "$PG_BIN/pg_ctl" -D "$PGDATA" -l /data/pglog/postgres.log \
  -o "-c listen_addresses=$PG_LISTEN -c shared_buffers=32MB -c max_connections=20" -w start

pg() { runuser -u postgres -- "$PG_BIN/psql" -v ON_ERROR_STOP=1 -tA "$@"; }
if [ "$(pg -c "SELECT 1 FROM pg_roles WHERE rolname='$DB_USER'")" = "1" ]; then
  pg -c "ALTER ROLE $DB_USER PASSWORD '$PGPASS'" >/dev/null
else
  pg -c "CREATE ROLE $DB_USER LOGIN PASSWORD '$PGPASS'" >/dev/null
fi
for base in $DB_NAME $APP_DB; do
  if [ "$(pg -c "SELECT 1 FROM pg_database WHERE datname='$base'")" != "1" ]; then
    pg -c "CREATE DATABASE $base OWNER $DB_USER" >/dev/null
  fi
done
if [ -n "$RESTAURER" ]; then
  if runuser -u postgres -- "$PG_BIN/pg_restore" --no-owner --no-privileges --role="$DB_USER" --exit-on-error       -d "$DB_NAME" "$RESTAURER"; then
    log "Base restaurée depuis la sauvegarde Home Assistant"
    rm -rf /data/sauvegarde_ha
  else
    # La copie est gardée pour une reprise à la main ; l'application repart sur une base vide (réimport depuis HA)
    mv /data/sauvegarde_ha "/data/sauvegarde_ha_echec_$(date +%Y%m%d%H%M%S)"
    log "ERREUR : restauration impossible ; copie gardée dans /data/sauvegarde_ha_echec_*"
  fi
fi
export DATABASE_URL="postgresql://$DB_USER:$PGPASS@127.0.0.1:5432/$APP_DB"
export PG_BIN  # pg_dump et psql pour l'export et la restauration de la base
[ "$MODE_DEMO" = "true" ] && log "MODE DÉMO : base $APP_DB (données fictives), la base $DB_NAME n'est pas utilisée"

# Accès complet facultatif (pgAdmin, DBeaver…) : linky_admin hérite des droits du propriétaire des tables
if [ -n "$ADMIN_PASS" ]; then
  pg -v pw="$ADMIN_PASS" >/dev/null <<'SQL'
DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'linky_admin') THEN CREATE ROLE linky_admin; END IF;
END $$;
ALTER ROLE linky_admin WITH LOGIN INHERIT PASSWORD :'pw';
GRANT linky_tic TO linky_admin;
SQL
  log "Accès complet activé : utilisateur linky_admin (lecture-écriture), base $DB_NAME, port 5432"
else
  pg -c "DO \$\$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='linky_admin') THEN ALTER ROLE linky_admin NOLOGIN; END IF; END \$\$;" >/dev/null
fi

# Les droits de lecture sur les tables sont donnés par l'application, après ses migrations (la table etat,
# qui contient les secrets des exports, reste fermée).
if [ -n "$GRAFANA_PASS" ]; then
  pg -v pw="$GRAFANA_PASS" >/dev/null <<'SQL'
DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'grafana_ro') THEN CREATE ROLE grafana_ro; END IF;
END $$;
ALTER ROLE grafana_ro WITH LOGIN PASSWORD :'pw';
GRANT CONNECT ON DATABASE linky_tic TO grafana_ro;
SQL
  log "Accès Grafana activé : utilisateur grafana_ro (lecture seule), base $DB_NAME, port 5432"
else
  pg -c "DO \$\$ BEGIN IF EXISTS (SELECT FROM pg_roles WHERE rolname='grafana_ro') THEN ALTER ROLE grafana_ro NOLOGIN; END IF; END \$\$;" >/dev/null
fi

arreter() {
  log "Arrêt demandé"
  [ -n "${APP_PID:-}" ] && kill -TERM "$APP_PID" 2>/dev/null || true
  wait "${APP_PID:-}" 2>/dev/null || true
  runuser -u postgres -- "$PG_BIN/pg_ctl" -D "$PGDATA" -m fast -w stop || true
  exit 0
}
trap arreter TERM INT

python -m linky_tic &
APP_PID=$!
set +e
wait "$APP_PID"
CODE=$?
runuser -u postgres -- "$PG_BIN/pg_ctl" -D "$PGDATA" -m fast -w stop || true
exit "$CODE"

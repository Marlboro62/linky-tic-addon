#!/bin/bash
# Essai de la copie directe (partages.py) depuis l'image construite, vers de vrais serveurs Samba et NFS (versions 3 et 4).
# L'export NFS garde l'option « secure » par défaut : le client doit donc utiliser un port source inférieur à 1024.
set -euo pipefail
IMAGE=${1:-linky-tic:test}
D=/srv/linky-essai
sudo DEBIAN_FRONTEND=noninteractive apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq samba nfs-kernel-server >/dev/null
id essai >/dev/null 2>&1 || sudo useradd -u 4321 essai
sudo rm -rf "$D"; sudo mkdir -p "$D/smb" "$D/nfs"; sudo chown essai "$D/smb" "$D/nfs"
printf '[essai]\npath=%s/smb\nread only=no\n' "$D" | sudo tee -a /etc/samba/smb.conf >/dev/null
printf 'Secret1\nSecret1\n' | sudo smbpasswd -s -a essai >/dev/null
sudo systemctl restart smbd
echo "$D/nfs 127.0.0.1(rw,sync,no_subtree_check)" | sudo tee /etc/exports >/dev/null

essayer() {
  docker run --rm -i --network host ${PROFIL_APPARMOR:+--security-opt apparmor=$PROFIL_APPARMOR} --entrypoint python "$IMAGE" - "$@" <<'PY'
import asyncio, os, sys
from linky_tic import sauvegarde as sv
donnees = os.urandom(3_000_000)
for type_, adresse in zip(sys.argv[1::2], sys.argv[2::2]):
    c = sv.config_destination({"type": type_, "adresse": adresse, "utilisateur": "essai", "mot_de_passe": "Secret1", "uid": 4321, "garder": 2})
    sv.valider_destination(c, ())
    print(asyncio.run(sv.essayer(c, ())))
    for j in (1, 2, 3):
        asyncio.run(sv.deposer(c, (), f"linky_tic_2026010{j}-0300.sql.gz", donnees))
PY
}
controler() {
  [ "$(sudo ls "$1" | tr '\n' ' ')" = "linky_tic_20260102-0300.sql.gz linky_tic_20260103-0300.sql.gz " ]
  [ "$(sudo stat -c %s "$1/linky_tic_20260103-0300.sql.gz")" = 3000000 ]
}
sudo systemctl restart nfs-server
essayer cifs '\\127.0.0.1\essai\a\b' nfs "127.0.0.1:$D/nfs/a/b"
controler "$D/smb/a/b"; controler "$D/nfs/a/b"
echo "CIFS et NFS : OK"
sudo mkdir -p /etc/nfs.conf.d; printf '[nfsd]\nvers3=n\n' | sudo tee /etc/nfs.conf.d/essai.conf >/dev/null
sudo systemctl restart nfs-server
essayer nfs "127.0.0.1:$D/nfs/v4"
controler "$D/nfs/v4"
sudo rm /etc/nfs.conf.d/essai.conf
echo "NFS 4 seul : OK"

"""Construit la démo en ligne (GitHub Pages) à partir d'une démo locale en marche.

    1. Lancer la démo, avec les panneaux solaires fictifs (onglet Production) :
                                   cd linky_tic/app ; LINKY_TIC_DEMO_SOLAIRE=1 python -m linky_tic.demo > demo.log 2>&1
    2. Ouvrir chaque onglet (Chrome sans interface le fait : voir --onglets), ce qui remplit demo.log
    3. python .github/scripts/demo_en_ligne.py --journal demo.log

Le script relève dans le journal de la démo toutes les requêtes GET /api/… faites par l'interface, les rejoue et
enregistre chaque réponse dans demo/donnees/. Il copie l'interface (index.html, app.js, style.css) dans
demo/ et y ajoute demo-en-ligne.js : ce script fige l'horloge au moment de la capture (l'interface redemande
alors exactement les mêmes adresses) et répond aux appels « api/… » avec ces fichiers. Les actions d'écriture sont
refusées avec un message. --sortie demo2 fabrique une seconde démo à côté de la première (essai d'un nouvel affichage). Toutes les données sont fictives (PRM 00000000000000).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import time
import http.client
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
WEB = RACINE / "linky_tic" / "app" / "linky_tic" / "web"
SORTIE = RACINE / "demo"  # GitHub Pages (branche main, racine) : https://marlboro62.github.io/linky-tic-addon/demo/
ONGLETS = ["accueil", "conso", "mois", "jours", "courbe", "puissance", "prix", "comparatif", "offres", "reseau",
           "exports", "etat", "production"]
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def cle(chemin: str) -> str:
    """Nom de fichier d'une adresse « api/jours?debut=… » ; le même calcul est fait en JavaScript."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", chemin)[:180] + ".json"


def ouvrir_onglets(base: str, profil: Path) -> None:
    for o in ONGLETS:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--window-size=1600,1100",
                        "--virtual-time-budget=20000", f"--user-data-dir={profil}", "--dump-dom", f"{base}/#/{o}"],
                       capture_output=True, timeout=180)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--journal", required=True, type=Path)
    p.add_argument("--base", default="http://localhost:8099")
    p.add_argument("--onglets", action="store_true", help="ouvrir d'abord chaque onglet avec Chrome sans interface")
    p.add_argument("--sortie", default=SORTIE.name, choices=("demo", "demo2"), help="dossier à (re)créer à la racine du dépôt")
    a = p.parse_args()
    sortie = RACINE / a.sortie
    instant = datetime.now(timezone.utc)
    if a.onglets:
        ouvrir_onglets(a.base, a.journal.parent / "chrome-demo")
        time.sleep(2)
    adresses = sorted({m.group(1) for m in re.finditer(r'"GET /(api/[^ "]*) HTTP', a.journal.read_text(encoding="utf-8", errors="replace"))})
    adresses = [x for x in adresses if not x.startswith(("api/base/export", "api/export/"))]
    if sortie.exists():
        shutil.rmtree(sortie)
    (sortie / "donnees").mkdir(parents=True)
    chemins = {}
    hote = urllib.parse.urlsplit(a.base)
    conn = http.client.HTTPConnection(hote.hostname, hote.port or 80, timeout=120)
    for x in adresses:
        # Connexion persistante, lue selon Content-Length : avec « Connection: close » (urllib), le serveur de la
        # démo sous Windows tarde à fermer après une grosse réponse
        conn.request("GET", f"/{x}")
        r = conn.getresponse()
        corps = r.read()
        if r.status != 200:
            raise SystemExit(f"{x} : HTTP {r.status}")
        nom = cle(x)
        if x.split("?")[0] == "api/etat":  # ZLinky fictif : il n'envoie rien en continu, on le montre en ligne
            e = json.loads(corps)
            e["tic_en_ligne"] = True
            corps = json.dumps(e, ensure_ascii=False).encode()
        (sortie / "donnees" / nom).write_bytes(corps)
        chemins.setdefault(x.split("?")[0], nom)  # repli : même route, autres paramètres
    for f in ("app.js", "style.css"):
        shutil.copy(WEB / f, sortie / f)
    for f in WEB.glob("*.png"):
        shutil.copy(f, sortie / f.name)
    page = (WEB / "index.html").read_text(encoding="utf-8")
    page = page.replace('<script src="app.js"></script>',
                        '<script src="demo-en-ligne.js"></script>\n<script src="app.js"></script>')
    (sortie / "index.html").write_text(page, encoding="utf-8", newline="\n")
    (sortie / "demo-en-ligne.js").write_text(
        (Path(__file__).with_name("demo-en-ligne.js")).read_text(encoding="utf-8")
        .replace("__INSTANT__", str(int(instant.timestamp() * 1000)))
        .replace("__REPLIS__", json.dumps(chemins, ensure_ascii=False)),
        encoding="utf-8", newline="\n")
    print(f"{len(adresses)} réponses enregistrées dans {sortie.relative_to(RACINE)} (instantané du {instant:%d/%m/%Y %H:%M} UTC)")


if __name__ == "__main__":
    main()

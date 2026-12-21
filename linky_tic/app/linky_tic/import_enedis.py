"""Historique journalier exporté du site Enedis (« Mon compte Enedis » › Mes données de consommation).

Enedis propose un fichier Excel (.xlsx), ou son contenu enregistré en CSV, avec quelques lignes d'en-tête
(« Identifiant PRM;… », « Type de données;… », « Période;… ») puis une ligne de titres (« Date;Valeur (en kWh) »)
et une ligne par jour. Le fichier peut contenir la consommation, la production (panneaux solaires avec vente
du surplus), ou les index ; un .xlsx peut en avoir plusieurs, un par onglet.

On en tire, par jour, l'énergie consommée et l'énergie injectée (kWh). Des index sont convertis en énergie
par différence d'un jour au suivant. Sans heure ni tarif, ces données ne servent qu'aux totaux journaliers.
"""

from __future__ import annotations

import csv
import io
import re
import zipfile
from dataclasses import dataclass, field
from datetime import date, timedelta
from xml.etree import ElementTree

_DATE_FR = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})")
_DATE_ISO = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")
_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


@dataclass
class DonneesEnedis:
    consommation: dict[date, float] = field(default_factory=dict)  # kWh consommés par jour
    production: dict[date, float] = field(default_factory=dict)  # kWh injectés par jour
    fichiers: list[str] = field(default_factory=list)
    option: str | None = None  # « Option tarifaire » de l'en-tête (Base, Heures creuses, Tempo…)
    avertissements: list[str] = field(default_factory=list)


# ------------------------------------------------------------------ lecture des tableaux

def _texte(contenu: bytes) -> str:
    for enc in ("utf-8-sig", "cp1252", "iso-8859-1"):
        try:
            return contenu.decode(enc)
        except UnicodeDecodeError:
            continue
    return contenu.decode("iso-8859-1", errors="replace")


def _lignes_csv(contenu: bytes) -> list[list[str]]:
    t = _texte(contenu)
    premiere = next((l for l in t.splitlines() if l.strip()), "")
    sep = max((";", ",", "\t"), key=premiere.count) if premiere else ";"
    return [[c.strip() for c in l] for l in csv.reader(io.StringIO(t), delimiter=sep)]


def _colonne(ref: str) -> int:
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def _feuilles_xlsx(contenu: bytes) -> list[tuple[str, list[list[str]]]]:
    """Onglets d'un .xlsx : (nom, lignes de cellules en texte). Dates Excel (nombres) converties en jj/mm/aaaa."""
    with zipfile.ZipFile(io.BytesIO(contenu)) as z:
        noms = set(z.namelist())
        partages: list[str] = []
        if "xl/sharedStrings.xml" in noms:
            racine = ElementTree.fromstring(z.read("xl/sharedStrings.xml"))
            partages = ["".join(t.text or "" for t in si.iter(f"{{{_NS['m']}}}t")) for si in racine.findall("m:si", _NS)]
        dates_styles = _styles_dates(z.read("xl/styles.xml")) if "xl/styles.xml" in noms else set()
        classeur = ElementTree.fromstring(z.read("xl/workbook.xml"))
        liens = {}
        if "xl/_rels/workbook.xml.rels" in noms:
            for r in ElementTree.fromstring(z.read("xl/_rels/workbook.xml.rels")):
                liens[r.get("Id")] = r.get("Target")
        sortie = []
        for i, f in enumerate(classeur.findall("m:sheets/m:sheet", _NS), 1):
            cible = liens.get(f.get(_REL), f"worksheets/sheet{i}.xml").lstrip("/")
            chemin = cible if cible.startswith("xl/") else f"xl/{cible}"
            if chemin not in noms:
                continue
            feuille = ElementTree.fromstring(z.read(chemin))
            lignes = []
            for row in feuille.iter(f"{{{_NS['m']}}}row"):
                cellules: dict[int, str] = {}
                for c in row.findall("m:c", _NS):
                    v = c.find("m:v", _NS)
                    t = c.get("t")
                    if t == "inlineStr":
                        texte = "".join(x.text or "" for x in c.iter(f"{{{_NS['m']}}}t"))
                    elif v is None:
                        continue
                    elif t == "s":
                        texte = partages[int(v.text)]
                    else:
                        texte = v.text or ""
                        if t is None and c.get("s") and int(c.get("s")) in dates_styles:
                            try:
                                j = date(1899, 12, 30) + timedelta(days=int(float(texte)))
                                texte = j.strftime("%d/%m/%Y")
                            except (ValueError, OverflowError):
                                pass
                    cellules[_colonne(c.get("r", "A1"))] = texte.strip()
                if cellules:
                    lignes.append([cellules.get(k, "") for k in range(max(cellules) + 1)])
            sortie.append((f.get("name") or f"Feuille {i}", lignes))
        return sortie


def _styles_dates(xml: bytes) -> set[int]:
    """Index des styles de cellule qui affichent une date (formats intégrés 14 à 22, ou format perso avec j/m/a)."""
    racine = ElementTree.fromstring(xml)
    perso = {}
    for f in racine.findall("m:numFmts/m:numFmt", _NS):
        perso[int(f.get("numFmtId"))] = f.get("formatCode", "").lower()
    out = set()
    for i, xf in enumerate(racine.findall("m:cellXfs/m:xf", _NS)):
        n = int(xf.get("numFmtId", "0"))
        code = perso.get(n, "")
        if 14 <= n <= 22 or (code and re.search(r"(d|j).*(m).*(y|a)|y.*m.*d", code) and "h" not in code.replace("ch", "")):
            out.add(i)
    return out


# ------------------------------------------------------------------ interprétation

def _jour(s: str) -> date | None:
    m = _DATE_FR.match(s)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            return None
    m = _DATE_ISO.match(s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def _jour_excel(s: str) -> date | None:
    """Date restée en nombre (jours depuis 1900) quand le format de la cellule n'est pas reconnu ; de 2010 à 2050."""
    v = _nombre(s)
    return date(1899, 12, 30) + timedelta(days=int(v)) if v is not None and 40179 <= v < 54790 else None


def _nombre(s: str) -> float | None:
    s = str(s).strip().replace("\xa0", "").replace(" ", "").replace(" ", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _nature(texte: str) -> str | None:
    t = texte.lower()
    if "production" in t or "injection" in t or "inject" in t:
        return "production"
    if "index" in t:
        return "index"
    if "consommation" in t or "conso" in t or "soutirage" in t:
        return "consommation"
    return None


def interpreter(nom: str, lignes: list[list[str]], d: DonneesEnedis) -> bool:
    """Un tableau Enedis → consommation ou production journalière dans `d`. Faux si rien de reconnu."""
    meta: dict[str, str] = {}
    entete: list[str] | None = None
    points: list[tuple[date, list[float | None]]] = []
    for l in lignes:
        if not any(l):
            continue
        l = l[next(i for i, x in enumerate(l) if x):]  # tableau décalé : logo ou marge dans les premières colonnes
        j = _jour(l[0]) or (_jour_excel(l[0]) if entete else None)
        if j and len(l) > 1:
            points.append((j, [_nombre(x) for x in l[1:]]))
            continue
        if entete is None and l[0].lower().startswith(("date", "jour")):
            entete = [x.lower() for x in l]
            continue
        if len(l) > 1 and l[0]:
            meta[l[0].lower().rstrip(" :")] = l[1]
    if not points:
        return False
    if meta.get("option tarifaire"):
        d.option = meta["option tarifaire"]
    # Nature : en-tête « Type de données », sinon nom de l'onglet ou du fichier, sinon titre de la colonne
    titre = " ".join(entete or [])
    nature = _nature(meta.get("type de données", "") or meta.get("type de donnees", "")) or _nature(nom) or _nature(titre) or "consommation"
    if "production" in (_nature(nom) or "") or "production" in (_nature(titre) or ""):
        nature = "production"
    unite = 0.001 if re.search(r"\bwh\b", titre) and "kwh" not in titre else 1.0
    # Une valeur par jour : la première colonne numérique (les autres sont des index par cadran, non repris)
    serie = {}
    for j, valeurs in points:
        v = next((x for x in valeurs if x is not None), None)
        if v is not None:
            serie[j] = v * unite
    if not serie:
        return False
    jours = sorted(serie)
    croissant = all(serie[b] >= serie[a] for a, b in zip(jours, jours[1:]))
    # « Index » annoncé mais valeurs non croissantes et petites : ce sont en fait des consommations journalières
    if nature == "index" and not (croissant and serie[jours[-1]] > 100):
        d.avertissements.append(f"{nom} : annoncé en index, lu comme consommation journalière (valeurs non cumulées)")
        nature = "consommation"
    if nature == "index":
        energie = {a: serie[b] - serie[a] for a, b in zip(jours, jours[1:]) if (b - a).days == 1}
        cible = d.consommation
    else:
        energie = serie
        cible = d.production if nature == "production" else d.consommation
    for j, v in energie.items():
        if v >= 0:
            cible[j] = round(v, 4)
    d.fichiers.append(nom)
    return True


def lire(fichiers: dict[str, bytes]) -> DonneesEnedis:
    """Fichiers déposés (.xlsx ou .csv) → consommation et production par jour."""
    d = DonneesEnedis()
    for nom, contenu in fichiers.items():
        n = nom.lower()
        if n.endswith(".xlsx") or contenu[:2] == b"PK":
            try:
                feuilles = _feuilles_xlsx(contenu)
            except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as e:
                d.avertissements.append(f"{nom} : fichier Excel illisible ({e})")
                continue
            for onglet, lignes in feuilles:
                interpreter(f"{nom} › {onglet}", lignes, d)
        elif n.endswith((".csv", ".txt")):
            interpreter(nom, _lignes_csv(contenu), d)
    return d


# ------------------------------------------------------------------ relevés d'index reconstitués

def releves_depuis_journalier(energie: dict[date, float], ancre: tuple[date, float] | None) -> tuple[list[tuple[date, float]], int]:
    """Index à minuit de chaque jour, reconstitué à rebours depuis `ancre` (premier jour relevé par le ZLinky et
    valeur de l'index à ce moment), en retirant l'énergie de chaque jour. Sans ancre, l'index part de 0 au
    premier jour du fichier. Seuls les jours d'avant l'ancre sont repris, et la reconstitution s'arrête au
    premier jour manquant (index inconnu au-delà). Retour : (jour, index à 0 h ce jour-là), jours écartés."""
    if not energie:
        return [], 0
    jours = sorted(energie)
    if ancre is None:
        valeur, out, j = 0.0, [], jours[0]
        out.append((j, 0.0))
        while j in energie:
            valeur += energie[j]
            j += timedelta(days=1)
            out.append((j, round(valeur, 4)))
        return out, len([x for x in jours if x >= j])
    jour_ancre, valeur = ancre
    out = [(jour_ancre, round(valeur, 4))]
    j = jour_ancre - timedelta(days=1)
    while j in energie:
        valeur -= energie[j]
        if valeur < 0:
            break
        out.append((j, round(valeur, 4)))
        j -= timedelta(days=1)
    gardes = {x for x, _ in out}
    ecartes = len([x for x in jours if x not in gardes and x < jour_ancre]) + len([x for x in jours if x >= jour_ancre])
    return sorted(out), ecartes

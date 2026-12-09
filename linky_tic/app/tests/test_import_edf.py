"""Import de l'archive « Télécharger mes données » d'EDF, avec des fichiers FICTIFS au format réel."""

import asyncio
import io
import zipfile
from datetime import UTC, date, datetime, timedelta

import pytest

from linky_tic import import_edf as ie
from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.tarifs import INDEX_TEMPO_DEFAUT, PARIS

from .test_service import FausseBase, FauxHA


def courbe_csv(jours: dict[date, float], extra=True) -> bytes:
    """Une puissance constante par jour, du plus récent au plus ancien, heure = fin de demi-heure."""
    l = ["", "Récapitulatif de mes puissances atteintes en W", "",
         "Date et heure de relève par le distributeur;Puissance atteinte (W);Nature de la donnée", ""]
    for j in sorted(jours, reverse=True):
        l.append(f"{j:%d/%m/%Y};;")
        fins = [datetime(j.year, j.month, j.day) + timedelta(minutes=30 * k) for k in range(48, 0, -1)]
        for f in fins:
            l.append(f"{f:%H:%M:%S};{jours[j]:.0f};Réelle")
        if extra:
            l.append("10:43:02;334;Réelle")  # relevé ponctuel hors demi-heure : ignoré
    return "\n".join(l).encode("iso-8859-1")


def index_csv(lignes: dict[date, tuple]) -> bytes:
    l = ["", "Récapitulatif de mes index", "",
         "Date de relevé de l'index;Type d'index;Index Heures Creuses Bleu (kWh);Index Heures Pleines Bleu (kWh);"
         "Index Heures Creuses Blanc (kWh);Index Heures Pleines Blanc (kWh);Index Heures Creuses Rouge (kWh);Index Heures Pleines Rouge (kWh)"]
    for j in sorted(lignes, reverse=True):
        l.append(f"{j:%d/%m/%Y};Index transmis par le distributeur;" + ";".join(map(str, lignes[j])))
    return "\n".join(l).encode("iso-8859-1")


def archive(fichiers: dict[str, bytes]) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, c in fichiers.items():
            z.writestr(n, c)
    return b.getvalue()


def test_lecture_courbe_index_et_pmax():
    d = ie.lire({"mes-donnees-elec-1-2.zip": archive({
        "mes-puissances-atteintes-30min-1-2.csv": courbe_csv({date(2025, 1, 6): 1000, date(2025, 1, 7): 2000}),
        "mes-index-elec-1-2.csv": index_csv({date(2025, 1, 6): (100, 200, 10, 20, 1, 2), date(2025, 1, 7): (106, 216, 10, 20, 1, 2),
                                             date(2025, 1, 8): (106, 216, 10, 20, 7, 18)}),
        "ma-puissance-max-1-2.csv": "Date de la puissance max;Puissance max (VA)\n07/01/2025;5790\n".encode("iso-8859-1"),
        "autre.txt": b"x"})})
    assert len(d.courbe) == 96 and len(d.fichiers) == 3
    # fin « 00:00:00 » du 7 = minuit du 8 : demi-heure 23 h 30 - 0 h du 7
    assert d.courbe[datetime(2025, 1, 7, 23, 30, tzinfo=PARIS).astimezone(UTC)] == 2000
    assert d.courbe[datetime(2025, 1, 6, 0, 0, tzinfo=PARIS).astimezone(UTC)] == 1000
    assert d.pmax == {date(2025, 1, 7): 5790}
    assert ie.couleurs_depuis_index(d.index) == {date(2025, 1, 6): "BLEU", date(2025, 1, 7): "ROUGE"}


def test_changement_d_heure_d_hiver():
    j = date(2025, 10, 26)
    l = [f"{j:%d/%m/%Y};;"]
    # 50 demi-heures, du plus récent au plus ancien : 02:30 et 02:00 apparaissent deux fois
    fins = ["00:00:00"] + [f"{h:02d}:{m:02d}:00" for h in range(23, -1, -1) for m in (30, 0)][:-1]
    i = fins.index("02:00:00")
    fins = fins[:i + 1] + ["02:30:00", "02:00:00"] + fins[i + 1:]
    l += [f"{f};{k};Réelle" for k, f in enumerate(fins)]
    c = ie.lire_courbe("\n".join(l))
    assert len(c) == 50
    assert sum(c.values()) == sum(range(50))  # aucune demi-heure perdue


def test_raccord_sans_saut_au_premier_releve_zlinky():
    jours = {date(2025, 1, 6) + timedelta(days=k): 1000 for k in range(3)}
    courbe = ie.lire_courbe(courbe_csv(jours).decode("iso-8859-1"))
    couleurs = {j: "BLEU" for j in jours} | {date(2025, 1, 5): "BLEU"}
    premier = datetime(2025, 1, 9, tzinfo=PARIS).astimezone(UTC)
    series, ecartees = ie.releves_synthetiques(courbe, couleurs, INDEX_TEMPO_DEFAUT,
                                               {"easf01": (premier, 5000.0), "easf02": (premier, 8000.0)})
    hc, hp = series["easf01"], series["easf02"]
    assert hc[-1] == (premier, 5000.0) and hp[-1][1] == 8000.0  # jonction exacte avec le ZLinky
    # 72 h à 1 kW : 24 h en HC (22 h - 6 h) et 48 h en HP
    assert hc[-1][1] - hc[0][1] == pytest.approx(24.0) and hp[-1][1] - hp[0][1] == pytest.approx(48.0)
    assert ecartees == {"sans_couleur": 0, "apres_releves_reels": 0, "completees_par_index": 0}


def test_import_complet_dans_le_service(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))
    jours = {date(2026, 10, 1) + timedelta(days=k): 500 for k in range(31)}  # octobre 2026, avant le ZLinky (1/11)
    index = {date(2026, 9, 1) + timedelta(days=k): (13000 + k, 11000 + 2 * k, 1900, 1100, 440, 480) for k in range(62)}
    fichiers = {"mes-donnees-elec-1-2.zip": archive({
        "mes-puissances-atteintes-30min-1-2.csv": courbe_csv(jours),
        "mes-index-elec-1-2.csv": index_csv(index),
        "ma-conso-quotidienne-1-2.csv": "Date de consommation;Consommation (kWh)\n15/10/2026;12;Réelle\n".encode("iso-8859-1")})}

    async def scenario():
        s = svc.Service(Config(), FausseBase(), FauxHA())
        await s.demarrer()
        monkeypatch.setattr(svc.asyncio, "create_task", lambda coro: coro.close())  # recalcul lancé à la main
        r = await s.importer_edf(fichiers)
        await s._apres_import_edf(date(2026, 9, 1), {})
        return s, r, await s.controle_edf(s.quotidien_edf)

    s, r, k = asyncio.run(scenario())
    assert r["courbe"] == [date(2026, 10, 1), date(2026, 10, 31)] and r["couleurs"]["BLEU"] >= 31
    assert r["jours_index_seuls"] == 30  # septembre : index journaliers seulement
    j = s.base.j[date(2026, 10, 15)]
    assert j["total_kwh"] == pytest.approx(12.0, abs=0.01) and j["couleur"] == "BLEU" and j["complet"]
    assert j["hc_kwh"] == pytest.approx(4.0, abs=0.01)  # 8 h × 0,5 kW
    assert s.base.j[date(2026, 9, 10)]["total_kwh"] == pytest.approx(3.0, abs=0.01)  # index : 1 + 2 kWh
    assert k == {"jours": 1, "ecart_moyen": 0.0, "ecart_max": 0.0}
    # données ZLinky intactes : le 7/12 reste 11,077 kWh
    assert s.base.j[date(2026, 12, 7)]["total_kwh"] == pytest.approx(11.077, abs=0.01)
    # réimport : aucun doublon
    n1 = sum(len(v) for v in s.base.r.values())
    asyncio.run(s.importer_edf(fichiers))
    assert sum(len(v) for v in s.base.r.values()) == n1

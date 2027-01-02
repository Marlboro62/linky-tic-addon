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


def test_trou_de_la_courbe_comble(monkeypatch):
    """ZLinky redémarré : les demi-heures sans CCASN (ou à 0) sont prises dans EDF, les vraies mesures restent."""
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))
    jour = date(2026, 12, 7)
    minuit = datetime(2026, 12, 7, tzinfo=PARIS).astimezone(UTC)
    fin = lambda k: minuit + timedelta(minutes=30 * k)
    fichiers = {"mes-donnees-elec-1-2.zip": archive({"mes-puissances-atteintes-30min-1-2.csv": courbe_csv({jour: 900.0})})}

    async def scenario():
        s = svc.Service(Config(), FausseBase(), FauxHA())
        await s.demarrer()
        s.base.r["ccasn"] = {}
        # compteur : 500 W à chaque demi-heure, rien pour la 26e, et 0 au redémarrage pour la 27e
        await s.base.ajouter_releves("ccasn", [(fin(k), 0 if k == 27 else 500) for k in range(1, 49) if k != 26], "temps_reel")
        monkeypatch.setattr(svc.asyncio, "create_task", lambda coro: coro.close())
        r = await s.importer_edf(fichiers)
        await s.recalculer(jour, jour)
        return s, r

    s, r = asyncio.run(scenario())
    assert r["trous_combles"] == 1 + 1
    w = [s.base.dh[fin(k)]["w_ccasn"] for k in range(48)]
    assert w[25] == w[26] == 900 and set(w[:25] + w[27:]) == {500}
    assert s.base.j[jour]["total_kwh"] == pytest.approx(11.077, abs=0.01)  # total du jour inchangé


def test_ccasn_nulle_contredite_par_les_index():
    """Mode historique, ou ZLinky redémarré : 0 W alors que l'index a monté n'est pas une mesure."""
    from linky_tic.moteur import Donnees, calculer
    from linky_tic.prix import Grille

    minuit = datetime(2026, 12, 7, tzinfo=PARIS).astimezone(UTC)
    pas = [minuit + timedelta(minutes=30 * k) for k in range(5)]
    d = Donnees(index={"easf01": list(zip(pas, (10, 10.5, 11, 11, 11)))}, correspondance={"easf01": ("BLEU", "HC")},
                grille=Grille([]), ccasn=[(pas[1], 0), (pas[2], 950), (pas[2] + timedelta(minutes=1), 0), (pas[3], 0)])
    dh = calculer(d, date(2026, 12, 7), date(2026, 12, 7)).demi_heures
    assert [(x.kwh, x.w_ccasn) for x in dh[:3]] == [(0.5, None), (0.5, 950), (0, 0)]


def test_heures_creuses_datees():
    """Deux plages par jour (une à la demie), et d'autres heures creuses avant une date."""
    local = lambda m, j, h, mi=0: datetime(2025, m, j, h, mi, tzinfo=PARIS).astimezone(UTC)
    c = ie.heures_creuses_datees("01:00-07:00, 14:30-16:30")
    assert [c(local(3, 3, h, mi)) for h, mi in ((0, 30), (1, 0), (6, 30), (7, 0), (14, 0), (14, 30), (16, 0), (16, 30), (22, 0))] \
        == [False, True, True, False, False, True, True, False, False]
    assert c(local(7, 3, 1)) and not c(local(7, 3, 0, 30))  # heure locale, été comme hiver
    d = ie.heures_creuses_datees("01:00-07:00, 14:30-16:30", "22:00-06:00", date(2025, 11, 1))
    assert d(local(10, 31, 23)) and not d(local(10, 31, 15)) and not d(local(11, 1, 23)) and d(local(11, 1, 15))
    for mauvais in (("", "", None), ("25h", "", None), ("01:00-07:00", "22:00-06:00", None), ("01:00-07:00", "", date(2025, 11, 1))):
        with pytest.raises(ValueError):
            ie.heures_creuses_datees(*mauvais)


def test_contrat_heures_creuses_reparti_selon_ses_plages(monkeypatch):
    """Signalé au forum : l'import comptait toujours 22 h - 6 h en heures creuses, le total seul était juste."""
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))
    jour, hors, dans = date(2026, 10, 15), 200.0, 2000.0
    creuses = lambda k: 2 <= k < 14 or 29 <= k < 33  # 1 h - 7 h et 14 h 30 - 16 h 30
    lignes = [f"{jour:%d/%m/%Y};;"]
    for k in range(47, -1, -1):  # k : demi-heure du jour ; le fichier donne sa fin
        f = (k + 1) % 48
        lignes.append(f"{f // 2:02d}:{30 * (f % 2):02d}:00;{dans if creuses(k) else hors:.0f};Réelle")
    fichiers = {"mes-donnees-elec-1-2.zip": archive({"mes-puissances-atteintes-30min-1-2.csv": "\n".join(lignes).encode("iso-8859-1")})}

    async def scenario():
        s = svc.Service(Config(option_tarifaire="HC"), FausseBase(), FauxHA())
        await s.demarrer()
        monkeypatch.setattr(svc.asyncio, "create_task", lambda coro: coro.close())
        etats = []

        async def importer(hc=None):
            r = await s.importer_edf(fichiers, hc)
            await s.recalculer(jour, jour)
            etats.append(({k: s.base.j[jour][k] for k in ("hc_kwh", "hp_kwh", "total_kwh")}, r["heures_creuses"]))

        await importer()  # sans saisie : 22 h - 6 h par défaut
        await importer({"plages": "01:00-07:00, 14:30-16:30", "avant": "", "change_le": ""})
        n = sum(len(v) for v in s.base.r.values())
        with pytest.raises(ValueError):
            await s.importer_edf(fichiers, {"plages": "n'importe quoi"})
        assert sum(len(v) for v in s.base.r.values()) == n  # l'ancien import reste intact
        await importer()  # sans nouvelle saisie : les dernières sont reprises
        propose = await s.heures_creuses_edf()
        return etats, propose

    etats, propose = asyncio.run(scenario())
    total = 8 * 2.0 + 16 * 0.2
    assert all(e["total_kwh"] == pytest.approx(total, abs=0.01) for e, _ in etats)
    assert etats[0][0]["hc_kwh"] == pytest.approx(5 * 2.0 + 3 * 0.2, abs=0.01)
    for e, hc in etats[1:]:
        assert e["hc_kwh"] == pytest.approx(16.0, abs=0.01) and e["hp_kwh"] == pytest.approx(3.2, abs=0.01)
        assert hc["plages"] == "01:00-07:00, 14:30-16:30"
    assert propose["utiles"] and propose["plages"] == "01:00-07:00, 14:30-16:30" and not propose["a_refaire"]


def test_ancien_import_a_refaire(monkeypatch):
    async def scenario(option):
        s = svc.Service(Config(option_tarifaire=option), FausseBase(), FauxHA())
        avant = await s.heures_creuses_edf()
        await s.base.ajouter_releves("ccasn", [(datetime(2025, 1, 6, tzinfo=UTC), 500)], "edf")
        return avant, await s.heures_creuses_edf()

    avant, apres = asyncio.run(scenario("HC"))
    assert avant["utiles"] and not avant["a_refaire"] and apres["a_refaire"]
    assert asyncio.run(scenario("TEMPO")) == ({"utiles": False}, {"utiles": False})

"""Import des fichiers journaliers du site Enedis (.csv, .xlsx)."""
import asyncio
import io
import zipfile
from datetime import date, datetime

import pytest

from linky_tic import import_enedis as ie
from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.tarifs import PARIS

from .test_service import FausseBase, FauxHA

# Fichier posté sur le forum (onglet du .xlsx Enedis enregistré en CSV), PRM remplacé
CSV_FORUM = """Identifiant PRM;12345678901;
Option tarifaire;Base;
Puissance souscrite;6 kVA;
Type de données;index;
Période;Du 13/12/2023 au 12/12/2026;

Date;Valeur (en kWh);
13/12/2023;8,57;
14/12/2023;7,72;
15/12/2023;11,2;
""".encode("cp1252")


def xlsx(onglets: dict[str, list[list]]) -> bytes:
    """Petit classeur Excel : chaînes partagées, dates en nombres de jours avec un style de date (numFmtId 14)."""
    chaines: list[str] = []

    def cellule(ref, v):
        if isinstance(v, date):
            return f'<c r="{ref}" s="1"><v>{(v - date(1899, 12, 30)).days}</v></c>'
        if isinstance(v, (int, float)):
            return f'<c r="{ref}"><v>{v}</v></c>'
        chaines.append(str(v))
        return f'<c r="{ref}" t="s"><v>{len(chaines) - 1}</v></c>'

    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        feuilles = []
        for i, (nom, lignes) in enumerate(onglets.items(), 1):
            rows = "".join(f'<row r="{n}">' + "".join(cellule(f"{chr(65 + k)}{n}", v) for k, v in enumerate(l) if v != "")
                           + "</row>" for n, l in enumerate(lignes, 1))
            z.writestr(f"xl/worksheets/sheet{i}.xml", '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                       f"<sheetData>{rows}</sheetData></worksheet>")
            feuilles.append(f'<sheet name="{nom}" sheetId="{i}" r:id="rId{i}"/>')
        z.writestr("xl/workbook.xml", '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                   + "".join(feuilles) + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + "".join(f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.xml" Type="x"/>' for i in range(1, len(onglets) + 1))
                   + "</Relationships>")
        z.writestr("xl/styles.xml", '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                   '<cellXfs count="2"><xf numFmtId="0"/><xf numFmtId="14"/></cellXfs></styleSheet>')
        z.writestr("xl/sharedStrings.xml", '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                   + "".join(f"<si><t>{s}</t></si>" for s in chaines) + "</sst>")
    return b.getvalue()


def test_csv_du_forum_lu_comme_consommation():
    d = ie.lire({"conso.csv": CSV_FORUM})
    assert d.option == "Base"
    assert d.consommation == {date(2023, 12, 13): 8.57, date(2023, 12, 14): 7.72, date(2023, 12, 15): 11.2}
    assert d.production == {} and d.avertissements  # « index » annoncé, valeurs non cumulées


def test_xlsx_consommation_et_production_en_wh():
    contenu = xlsx({
        "Consommation": [["Type de données", "Consommation journalière"], ["Date", "Valeur (en Wh)"],
                         [date(2026, 1, 1), 12500], [date(2026, 1, 2), 9800]],
        "Production": [["Date", "Valeur (en Wh)"], [date(2026, 1, 1), 3200], [date(2026, 1, 2), 0]],
    })
    d = ie.lire({"enedis.xlsx": contenu})
    assert d.consommation == {date(2026, 1, 1): 12.5, date(2026, 1, 2): 9.8}
    assert d.production == {date(2026, 1, 1): 3.2, date(2026, 1, 2): 0.0}
    assert len(d.fichiers) == 2


def test_index_cumules_convertis_en_energie():
    lignes = "Type de données;Index\nDate;Index (en kWh)\n01/03/2026;12000\n02/03/2026;12010,5\n03/03/2026;12019\n"
    d = ie.lire({"index.csv": lignes.encode()})
    assert d.consommation == {date(2026, 3, 1): 10.5, date(2026, 3, 2): 8.5}


def test_reconstitution_a_rebours_depuis_le_zlinky():
    energie = {date(2026, 3, 1): 10.0, date(2026, 3, 2): 8.0, date(2026, 3, 4): 5.0}
    # Premier relevé ZLinky le 4 mars à 15 000 kWh : le 3 manque, on ne remonte pas au-delà
    rel, ecartes = ie.releves_depuis_journalier(energie, (date(2026, 3, 4), 15000.0))
    assert rel == [(date(2026, 3, 4), 15000.0)] and ecartes == 3
    rel, _ = ie.releves_depuis_journalier(energie, (date(2026, 3, 3), 15000.0))
    assert rel == [(date(2026, 3, 1), 14982.0), (date(2026, 3, 2), 14992.0), (date(2026, 3, 3), 15000.0)]
    # Sans ZLinky : l'index part de 0
    rel, _ = ie.releves_depuis_journalier({date(2026, 3, 1): 10.0, date(2026, 3, 2): 8.0}, None)
    assert rel == [(date(2026, 3, 1), 0.0), (date(2026, 3, 2), 10.0), (date(2026, 3, 3), 18.0)]


def test_service_base_et_production(monkeypatch):
    async def scenario():
        base = FausseBase()
        s = svc.Service(Config(), base, FauxHA())
        s.cfg.option_tarifaire = "BASE"
        recalcul = []

        async def apres(premier, pmax, libelle="x"):
            recalcul.append(premier)

        monkeypatch.setattr(s, "_apres_import_edf", apres)
        t0 = datetime(2026, 1, 3, 10, 0, tzinfo=PARIS)
        await base.ajouter_releves("easf01", [(t0, 5000.0)], "temps_reel")
        contenu = xlsx({"Consommation": [["Date", "Valeur (en kWh)"], [date(2026, 1, 1), 12.0], [date(2026, 1, 2), 10.0]],
                        "Production": [["Date", "Valeur (en kWh)"], [date(2026, 1, 1), 3.0], [date(2026, 1, 2), 4.0]]})
        r = await s.importer_enedis({"enedis.xlsx": contenu}, attendre=True)
        assert r["consommation"]["jours_repris"] == 2 and r["production"]["jours_repris"] == 2
        easf = dict(sorted(base.r["easf01"].items()))
        minuit = lambda j: datetime(2026, 1, j, tzinfo=PARIS)
        assert easf[minuit(1)] == 4978.0 and easf[minuit(2)] == 4990.0 and easf[minuit(3)] == 5000.0 and easf[t0] == 5000.0
        assert base.r["eait"][minuit(1)] == 0.0 and base.r["eait"][minuit(3)] == 7.0
        assert recalcul == [date(2026, 1, 1)]
        # Hors base, la consommation n'est pas reprise (mais la production l'est)
        s.cfg.option_tarifaire = "TEMPO"
        r = await s.importer_enedis({"enedis.xlsx": contenu}, attendre=True)
        assert "consommation" not in r and r["production"]["jours_repris"] == 2 and r["avertissements"]
        with pytest.raises(ValueError):
            await s.importer_enedis({"vide.csv": b"rien;du;tout\n"})

    asyncio.run(scenario())


def test_fichier_enedis_avec_logo_et_entete():
    """Fichier d'origine (forum, message 59) : logo et numéro de compteur au-dessus, tableau décalé à droite."""
    haut = [["", "", "Mon compte Enedis"], ["", "Identifiant PRM :", "12345678901234"], ["", "Option tarifaire :", "Base"], []]
    conso = [["", "Date", "Valeur (en kWh)"], ["", "13/12/2023", "8,57"], ["", "14/12/2023", "7,72"]]
    prod = [["", "Date", "Valeur (en kWh)"], ["", "45273", "1,5"], ["", "45274", "0"]]  # dates restées en nombres
    d = ie.DonneesEnedis()
    assert ie.interpreter("export.xlsx › Export Consommation Quotidienne", haut + conso, d)
    assert ie.interpreter("export.xlsx › Export Production Quotidienne", haut + prod, d)
    assert d.consommation == {date(2023, 12, 13): 8.57, date(2023, 12, 14): 7.72}
    assert d.production == {date(2023, 12, 13): 1.5, date(2023, 12, 14): 0} and d.option == "Base"


def test_nombre_sans_titre_de_date_n_est_pas_un_jour():
    d = ie.DonneesEnedis()
    assert not ie.interpreter("notes.csv", [["45273", "12"], ["45274", "13"]], d)

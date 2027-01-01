"""Catalogue des offres dans l'add-on (catalogue livré : saisie initiale du 8/12/2026)."""

import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from linky_tic.offres import Catalogue, catalogue_livre, catalogue_valide

TEMPO_EDF_2027 = {
    "provider_name": "EDF", "data_source": "essai",
    "offers": [{"offer_name": "Tempo", "offer_type": "TEMPO", "valid_from": "2027-02-01", "valid_until": None,
                "power_variants": [{"power_kva": 6, "subscription_price": 16.1, "tempo_blue_hc": 0.14, "tempo_blue_hp": 0.17,
                                    "tempo_white_hc": 0.155, "tempo_white_hp": 0.195, "tempo_red_hc": 0.165, "tempo_red_hp": 0.74}]}],
}


def test_catalogue_livre_valide():
    cat = catalogue_livre()
    assert catalogue_valide(cat)
    assert {f["provider_name"] for f in cat["fournisseurs"]} >= {"EDF", "TotalEnergies", "Octopus"}


def test_historique_tempo_edf_avec_offre_renommee(tmp_path):
    c = Catalogue(tmp_path / "absent.json")
    h = c.historique_contrat("EDF", "Tempo", "TEMPO", 6)
    assert [(g["offer_name"], g["valid_from"], g["valid_until"]) for g in h] == [
        ("Tarif Bleu", None, "2026-07-31"), ("Tempo", "2026-08-01", None)]
    assert h[-1]["subscription_price"] == 15.8 and h[-1]["tempo_red_hp"] == 0.7295
    assert c.historique_contrat("EDF", "Tempo", "TEMPO", 3) == []


def test_resume_et_offres_actives(tmp_path):
    c = Catalogue(tmp_path / "absent.json")
    r = c.resume()
    edf = next(f for f in r["fournisseurs"] if f["nom"] == "EDF")
    assert edf["types"]["TEMPO"] == 1 and edf["grilles"] > edf["actives"]
    assert all(not o.get("valid_until") or o["valid_until"] >= "2026-12-08" for o in c.offres("EDF"))
    assert len(c.offres("EDF", "TEMPO", historique=True)) == 2


def test_cache_telecharge_plus_recent(tmp_path):
    cat = catalogue_livre()
    cat["genere_le"] = "2099-01-01T00:00:00+00:00"
    (tmp_path / "cat.json").write_text(json.dumps(cat), encoding="utf-8")
    assert Catalogue(tmp_path / "cat.json").source == "téléchargé"
    (tmp_path / "abime.json").write_text("{", encoding="utf-8")
    assert Catalogue(tmp_path / "abime.json").source == "livré avec l'add-on"


def test_contribution_verifiee_appliquee_et_lien_issue(tmp_path):
    c = Catalogue(tmp_path / "absent.json")
    texte = "Résumé : Tempo (TEMPO) 1 puissance\n```json\n" + json.dumps(TEMPO_EDF_2027) + "\n```"
    v = c.verifier(texte, "EDF", "https://exemple.fr/grille.pdf")
    assert v["ok"], v["erreurs"]
    assert v["differences"][0]["etat"] == "nouvelle"
    q = parse_qs(urlparse(v["issue_url"]).query)
    assert q["template"] == ["contribution.yml"] and q["fournisseur"] == ["EDF"]
    assert json.loads(q["offres"][0])["offers"][0]["valid_from"] == "2027-02-01"
    c.appliquer_locales([v["contribution"]])
    h = c.historique_contrat("EDF", "Tempo", "TEMPO", 6)
    assert [g["valid_from"] for g in h] == [None, "2026-08-01", "2027-02-01"]
    assert h[1]["valid_until"] == "2027-01-31"  # la grille précédente est fermée la veille
    assert not c.verifier("pas de json")["ok"]
    assert not c.verifier(json.dumps(TEMPO_EDF_2027), "Engie")["ok"]


def test_prompt_contient_les_offres_connues(tmp_path):
    p = Catalogue(tmp_path / "absent.json").prompt("EDF")
    assert "« EDF »" in p and '"offer_name":"Tempo"' in p and "tempo_red_hp" in p and "```json" in p
    assert "**FLEX** (Flex)" in p and "flex_sobriete_hp" in p and "Ne la range pas en SEASONAL" in p


def test_json_reel_de_manus(tmp_path):
    """Réponse de Manus au prompt EDF (8/12/2026, textes des « warning » abrégés) : grilles réduites aux puissances « encore commercialisées »,
    erreur de recopie à 18 kVA sur Zen Estival, prix « super creux » hors du type SEASONAL."""
    c = Catalogue(tmp_path / "absent.json")
    # Catalogue figé tel qu'il était avant la fusion de cette contribution (issue n° 1 de linky-tic-offres)
    fige = Path(__file__).parent / "donnees" / "catalogue_2026-12-08_avant_contribution_1.json"
    c.remplacer_base(json.loads(fige.read_text(encoding="utf-8")), "figé")
    texte = (Path(__file__).parent / "donnees" / "manus_edf_2026-12-08.json").read_text(encoding="utf-8")
    v = c.verifier(texte, "EDF")
    assert v["ok"]
    effets = {d["offre"]: d for d in v["differences"]}
    assert effets["Tarif Bleu (Base)"]["etat"] == "identique"  # mêmes prix : rien ne change, les 7 puissances restent
    assert effets["Tarif Bleu (Base)"]["puissances_reprises"] == [9, 12, 15, 18, 24, 30, 36]
    assert effets["Zen Online (Base)"]["puissances_reprises"] == [18, 24, 30, 36]
    assert effets["Tarif Bleu (HC/HP)"]["etat"] == "identique"  # le 3 kVA « nouveau » selon Manus est déjà au catalogue
    assert effets["EJP (EJP)"]["etat"] == "nouvelle"
    a = " | ".join(v["avertissements"])
    assert "7 puissance(s) absente(s)" in a
    assert "18 kVA : hc_price_summer = 0.1588" in a
    assert "super_hc_price_summer" in a
    # Avertissements regroupés : une ligne pour les 9 puissances de Zen Estival
    ignores = [x for x in v["avertissements"] if "champs ignorés" in x]
    assert ignores == ["offre 5 (Zen Estival), 3, 6, 9, 12, 15, 18, 24, 30, 36 kVA (9 puissances) : "
                       "champs ignorés ['super_hc_price_summer', 'super_hc_price_winter']"]
    # Sélection par défaut : ni les grilles déjà connues, ni Zen Estival (erreur probable)
    retenues = [d["offre"] for d in v["differences"] if d["retenue"]]
    assert retenues == ["EJP (EJP)", "Vert Électrique Auto (HC/HP)", "Vert Électrique Week-End (Base Week-end)",
                        "Vert Électrique Week-End (HC Week-end)"]
    assert effets["Zen Estival (Saisonnier)"]["suspecte"]
    assert [o["offer_name"] for o in v["contribution"]["offers"]] == ["EJP", "Vert Électrique Auto", "Vert Électrique Week-End", "Vert Électrique Week-End"]
    assert "Zen+Estival" not in v["issue_url"] and "Zen%20Estival" not in v["issue_url"]
    # Sélection explicite : seulement EJP
    seul = c.verifier(texte, "EDF", selection=[2])
    assert [o["offer_name"] for o in seul["contribution"]["offers"]] == ["EJP"] and seul["retenues"] == 1
    assert c.verifier(texte, "EDF", selection=[])["retenues"] == 0
    c.appliquer_locales([v["contribution"]])
    base = [o for o in c.offres("EDF", "BASE") if o["offer_name"] == "Tarif Bleu"]
    assert [x["power_kva"] for x in base[0]["power_variants"]] == [3, 6, 9, 12, 15, 18, 24, 30, 36]


def test_type_incoherent_decoche(tmp_path):
    """« FlexiWatt Nuit & Week-end » proposée en HC_HP : week-end compté en heures pleines."""
    c = Catalogue(tmp_path / "absent.json")
    contribution = {"provider_name": "Enercoop", "offers": [{
        "offer_name": "FlexiWatt Nuit & Week-end", "offer_type": "HC_HP", "valid_from": "2027-02-01", "valid_until": None,
        "power_variants": [{"power_kva": 6, "subscription_price": 9.9, "hc_price": 0.18, "hp_price": 0.31}]}]}
    v = c.verifier(json.dumps(contribution), "Enercoop")
    assert v["ok"] and v["differences"][0]["suspecte"] and not v["differences"][0]["retenue"]
    assert any("évoque le week-end" in a for a in v["avertissements"])
    # le catalogue livré porte la correction
    flexi = [o for o in c.offres("Enercoop", historique=True) if o["offer_name"] == "FlexiWatt Nuit & Week-end"]
    assert flexi and {o["offer_type"] for o in flexi} == {"HC_NUIT_WEEKEND"}


def test_types_ranges_a_part_dans_le_catalogue_publie():
    """Le fichier livré range Zen Estival sous « complements » (ignoré par les add-ons 3.0.1) ; il est relu à sa place."""
    from importlib import resources

    from linky_tic.catalogue_offres import TYPES_A_PART, reunir

    brut = json.loads((resources.files("linky_tic") / "donnees" / "catalogue.json").read_text(encoding="utf-8"))
    assert not [o for f in brut["fournisseurs"] for o in f["offers"] if o["offer_type"] in TYPES_A_PART]
    edf = next(f for f in catalogue_livre()["fournisseurs"] if f["provider_name"] == "EDF")
    assert [o["offer_type"] for o in edf["offers"] if o["offer_name"] == "Zen Estival"] == ["SUPER_HC"]
    brut["fournisseurs"][0]["offers"].append({"offer_name": "X", "offer_type": "TYPE_FUTUR"})
    assert not catalogue_valide(brut) and catalogue_valide(reunir(brut))  # un type futur n'écarte que son offre

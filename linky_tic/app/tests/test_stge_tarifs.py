from datetime import date

from linky_tic.stge import decoder_stge
from linky_tic.tarifs import jour_tempo, lire_ltarf, normaliser_couleur

from .outils import paris


def test_stge_reel_jour_rouge_lendemain_inconnu():
    # Relevé réel du 8/12/2026 à 6 h (LTARF « HP ROUGE »)
    s = decoder_stge("833AD401")
    assert s.couleur_jour == "ROUGE"
    assert s.couleur_demain is None
    assert s.index_fournisseur == 6  # EASF06 = HP ROUGE
    assert s.mode_standard
    assert s.contact_sec_ouvert
    assert s.organe_coupure == "fermé"
    assert not s.depassement_puissance


def test_stge_reel_nuit_rouge_lendemain_rouge():
    # Même nuit à 4 h (LTARF « HC ROUGE ») : le lendemain rouge est annoncé
    s = decoder_stge("AF3A9000")
    assert s.couleur_jour == "ROUGE"
    assert s.couleur_demain == "ROUGE"
    assert s.index_fournisseur == 5  # EASF05 = HC ROUGE


def test_stge_couleurs_bleu_blanc():
    # bits 24-25 = 1 (bleu), 26-27 = 2 (blanc)
    s = decoder_stge(f"{(1 << 24) | (2 << 26):08X}")
    assert (s.couleur_jour, s.couleur_demain) == ("BLEU", "BLANC")
    assert s.index_fournisseur == 1


def test_stge_valeurs_invalides():
    for v in (None, "", "unknown", "XYZ", "123456789"):
        assert decoder_stge(v) is None
    assert decoder_stge("0x833ad401").couleur_jour == "ROUGE"


def test_ltarf():
    assert lire_ltarf("HP ROUGE") == ("ROUGE", "HP")
    assert lire_ltarf("HC  BLEU") == ("BLEU", "HC")
    assert lire_ltarf("hp blanc") == ("BLANC", "HP")
    assert lire_ltarf("BLEU HC") == ("BLEU", "HC")
    assert lire_ltarf("HCJB") == ("BLEU", "HC")
    assert lire_ltarf("HPJR") == ("ROUGE", "HP")
    assert lire_ltarf("BASE") is None
    assert lire_ltarf(None) is None


def test_couleurs():
    assert normaliser_couleur("blue") == "BLEU"
    assert normaliser_couleur("Rouge") == "ROUGE"
    assert normaliser_couleur("violet") is None


def test_jour_tempo_commence_a_6h():
    assert jour_tempo(paris(2026, 12, 8, 4)) == date(2026, 12, 7)
    assert jour_tempo(paris(2026, 12, 8, 6)) == date(2026, 12, 8)
    assert jour_tempo(paris(2026, 12, 8, 23, 59)) == date(2026, 12, 8)

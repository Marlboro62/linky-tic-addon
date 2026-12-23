"""Le numéro de compteur ne sort pas dans les journaux."""
import asyncio
import io
import logging
import re

from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.masque import Formateur, Masque

from .test_service import FausseBase, FauxHA

PRM = "12345678901234"  # inventé


def test_numero_factice_garde_d_un_demarrage_a_l_autre():
    base = FausseBase()

    async def scenario():
        a, b = Masque(), Masque()
        await a.charger(base)
        await b.charger(base)
        assert a.factice == b.factice and re.fullmatch(r"00000\d{9}", a.factice)

    asyncio.run(scenario())


def test_journaux_sans_le_vrai_numero():
    s = svc.Service(Config(), FausseBase(), FauxHA())
    sortie = io.StringIO()
    h = logging.StreamHandler(sortie)
    h.setFormatter(Formateur("%(levelname)s %(message)s", s.masque))
    journal = logging.getLogger("linky_tic")
    journal.addHandler(h)
    niveau = journal.level
    journal.setLevel(logging.INFO)
    try:
        s.prm = PRM  # lu dans la TIC
        s.noter(f"Compteur {s.prm}, puissance souscrite 6 kVA")
        journal.warning("Écriture de %s refusée", f"sensor.tic_linky_{PRM}_today")
        try:
            raise ValueError(f"topic linky_tic/{PRM}/etat")
        except ValueError:
            journal.exception("Échec")
    finally:
        journal.removeHandler(h)
        journal.setLevel(niveau)
    texte = sortie.getvalue()
    assert PRM not in texte and texte.count(s.masque.factice) == 3
    assert s.journal[-1]["message"] == f"Compteur {s.masque.factice}, puissance souscrite 6 kVA"
    r = s.resume_instantane()
    assert (r["prm"], r["prm_factice"]) == (PRM, s.masque.factice)  # le vrai reste disponible pour le bouton et les exports


def test_numero_saisi_dans_la_configuration():
    s = svc.Service(Config(prm=PRM), FausseBase(), FauxHA())
    assert PRM not in s.masque(f"Compteur {PRM}") and s.prm == PRM

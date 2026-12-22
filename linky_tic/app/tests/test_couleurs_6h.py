"""Couleur Tempo au changement de jour (6 h) : horloge du compteur en avance sur celle de Home Assistant."""
import asyncio
from datetime import UTC, date, datetime

from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.tarifs import PARIS, pres_du_changement_de_jour

from .test_service import FausseBase, FauxHA

# Valeurs STGE réelles du 28 au 30 novembre 2026 (heures UTC) : samedi blanc, dimanche bleu, lundi rouge.
# Le compteur bascule sur le lundi à 05:59:58 heure de Paris, deux secondes avant 6 h selon Home Assistant ;
# à 17 h 18 le dimanche, HA republie une ancienne valeur (samedi, blanc).
STGE = [
    ("2026-11-28T05:00:05", "423ACC01"), ("2026-11-28T15:41:06", "423ACC01"), ("2026-11-28T21:00:02", "423A8800"),
    ("2026-11-29T04:10:51", "423A8800"), ("2026-11-29T05:00:05", "013AC401"), ("2026-11-29T16:18:22", "423A8800"),
    ("2026-11-29T16:18:25", "013AC401"), ("2026-11-29T19:00:05", "2D3AC401"), ("2026-11-29T21:00:05", "2D3A8000"),
    ("2026-11-30T04:59:58", "833AD401"), ("2026-11-30T09:00:00", "833AD401"),
]
instants = [(datetime.fromisoformat(t).replace(tzinfo=UTC), v) for t, v in STGE]


def test_fenetre_autour_de_6h():
    p = lambda h, m, s=0: datetime(2026, 11, 30, h, m, s, tzinfo=PARIS)  # noqa: E731
    assert pres_du_changement_de_jour(p(5, 59, 58)) and pres_du_changement_de_jour(p(5, 50))
    assert pres_du_changement_de_jour(p(6, 9, 59)) and not pres_du_changement_de_jour(p(6, 10))
    assert not pres_du_changement_de_jour(p(5, 49, 59)) and not pres_du_changement_de_jour(p(12, 0))


def test_valeur_de_5h59_ne_change_plus_la_veille():
    async def scenario():
        base = FausseBase()
        s = svc.Service(Config(), base, FauxHA())
        for t, v in instants:
            await s._couleurs_depuis_texte("stge", t, v)
        assert base.c[date(2026, 11, 29)][0] == "BLEU"  # et non ROUGE (valeur de 05:59:58 le lundi)
        assert base.c[date(2026, 11, 30)][0] == "ROUGE" and base.c[date(2026, 11, 28)][0] == "BLANC"

    asyncio.run(scenario())


def test_reconstruction_par_vote_majoritaire():
    async def scenario():
        base = FausseBase()
        s = svc.Service(Config(), base, FauxHA())
        await base.ajouter_textes("stge", instants, "historique")
        base.c = {date(2026, 11, 29): ("ROUGE", "stge"), date(2026, 11, 27): ("BLANC", "edf"),
                  date(2026, 11, 26): ("ROUGE", "manuel")}
        n = await s.reconstruire_couleurs()
        assert n == 3  # le 29 repasse en bleu ; le 28 (blanc) et le 30 (rouge) sont nouveaux
        assert base.c[date(2026, 11, 29)] == ("BLEU", "stge")  # la valeur périmée (blanc) de 17 h 18 est minoritaire
        assert base.c[date(2026, 11, 30)] == ("ROUGE", "stge") and base.c[date(2026, 11, 26)] == ("ROUGE", "manuel")
        # Une seule fois : l'état mémorisé empêche un second passage
        s.recalculer_tout = lambda: asyncio.sleep(0)
        await s.reparer_couleurs_une_fois()
        assert await base.lire_etat("couleurs_reconstruites")
        base.c[date(2026, 11, 29)] = ("ROUGE", "stge")
        await s.reparer_couleurs_une_fois()
        assert base.c[date(2026, 11, 29)][0] == "ROUGE"

    asyncio.run(scenario())


def test_cycle_ne_reprend_que_les_derniers_jours(monkeypatch):
    async def scenario():
        base = FausseBase()
        s = svc.Service(Config(), base, FauxHA())
        await base.ajouter_textes("stge", instants, "historique")
        base.c = {date(2026, 11, 28): ("ROUGE", "stge"), date(2026, 11, 29): ("ROUGE", "stge")}
        await s.reconstruire_couleurs(date(2026, 11, 29))
        assert base.c[date(2026, 11, 28)] == ("ROUGE", "stge")  # avant la période : inchangé
        assert base.c[date(2026, 11, 29)] == ("BLEU", "stge") and base.c[date(2026, 11, 30)] == ("ROUGE", "stge")

    asyncio.run(scenario())


def test_ancien_message_au_redemarrage():
    """22/12/2026, journée rouge : au redémarrage de 15 h 19, le broker redonne un message bleu du 19, remplacé 1,5 s plus
    tard. La valeur de 6 h 00 étant écartée, il y avait une voix pour chaque couleur."""
    t = lambda s: datetime.fromisoformat("2026-12-22T" + s).replace(tzinfo=UTC)  # noqa: E731
    for g, bleu, rouge in (("stge", "013AC401", "833AD401"), ("ltarf", "HP BLEU", "HP ROUGE")):
        async def scenario(textes, g=g):
            base = FausseBase()
            await base.ajouter_textes(g, textes, "historique")
            await svc.Service(Config(), base, FauxHA()).reconstruire_couleurs(date(2026, 12, 22))
            return base.c[date(2026, 12, 22)][0]
        avant = [(t("05:00:06"), rouge)]
        assert asyncio.run(scenario(avant + [(t("14:19:44"), bleu), (t("14:19:45"), rouge)])) == "ROUGE"
        # Remplacé au bout de 5 minutes : à égalité, la dernière valeur lue l'emporte
        assert asyncio.run(scenario(avant + [(t("14:19:44"), bleu), (t("14:24:45"), rouge)])) == "ROUGE"

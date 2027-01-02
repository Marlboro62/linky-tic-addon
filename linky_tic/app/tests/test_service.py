"""Service complet (import de l'historique, temps réel, publication) avec une base et un HA simulés en mémoire."""

import asyncio
from datetime import UTC, date, datetime, timedelta

import pytest

from linky_tic import service as svc
from linky_tic.config import Config
from linky_tic.moteur import Resultat
from linky_tic.prix import Grille, LignePrix

from .test_donnees_reelles import FIN_DE_JOUR, statistiques_ha


class FausseBase:
    def __init__(self):
        self.r, self.t, self.c, self.etat, self.prix = {}, {}, {}, {}, {}
        self.j, self.dh, self.h = {}, {}, {}

    async def lire_etat(self, k, d=None):
        return self.etat.get(k, d)

    async def ecrire_etat(self, k, v):
        self.etat[k] = v

    async def grille(self):
        return Grille(LignePrix(d, c, t, p) for (d, c, t), p in self.prix.items())

    async def enregistrer_prix(self, lignes):
        for l in lignes:
            self.prix[(l.debut, l.couleur, l.tarif)] = l.prix

    async def ajouter_releves(self, g, rel, source):
        s = self.r.setdefault(g, {})
        src = self.__dict__.setdefault("src", {})
        for t, v in rel:
            if t not in s:
                s[t] = v
                src[(g, t)] = source
        return len(rel)

    async def premier_releve(self, g, sauf_source=None):
        src = self.__dict__.setdefault("src", {})
        s = sorted((t, v) for t, v in self.r.get(g, {}).items() if src.get((g, t)) != sauf_source)
        return s[0] if s else None

    async def a_source(self, source):
        return source in self.__dict__.get("src", {}).values()

    async def supprimer_source(self, source):
        src = self.__dict__.setdefault("src", {})
        n = 0
        for (g, t), so in list(src.items()):
            if so == source:
                self.r[g].pop(t, None)
                del src[(g, t)]
                n += 1
        self.c = {k: v for k, v in self.c.items() if v[1] != source}
        return n

    async def noter_journaliers(self, jours):
        self.__dict__.setdefault("med", {}).update(jours)

    async def journaliers(self):
        return dict(self.__dict__.get("med", {}))

    async def oublier_journaliers(self, annee=None):
        self.med = {}

    async def totaux_manuels(self):
        return {}

    async def fixer_totaux(self, lignes):
        pass

    async def remplir_jours(self, lignes):
        pass  # vérifié sur une vraie base : test_import_med.py

    async def completer_pmax(self, pmax):
        for j, va in pmax.items():
            if j in self.j and self.j[j]["pmax_va"] is None:
                self.j[j]["pmax_va"] = va

    async def ajouter_textes(self, g, e, source):
        self.t.setdefault(g, {}).update(dict(e))

    async def releves(self, g, a, b):
        s = sorted(self.r.get(g, {}).items())
        avant = [x for x in s if x[0] < a][-1:]
        apres = [x for x in s if x[0] > b][:1]
        return avant + [x for x in s if a <= x[0] <= b] + apres

    async def bornes_releves(self, g):
        s = sorted(self.r.get(g, {}))
        return (s[0], s[-1]) if s else (None, None)

    async def dernier_releve(self, g):
        s = sorted(self.r.get(g, {}).items())
        return s[-1] if s else None

    async def noter_couleur(self, j, couleur, source):
        prio = {"index": 1, "ltarf": 2, "stge": 3, "manuel": 4}
        if j not in self.c or prio.get(self.c[j][1], 1) <= prio.get(source, 1):
            self.c[j] = (couleur, source)

    async def couleurs(self, a, b):
        return {k: v for k, v in self.c.items() if a <= k <= b}

    async def textes(self, g, depuis=None):
        return sorted((t, v) for t, v in self.t.get(g, {}).items() if depuis is None or t >= depuis)

    async def remplacer_couleurs_relevees(self, couleurs):
        if not couleurs:
            return
        a, b = min(couleurs), max(couleurs)
        self.c = {k: v for k, v in self.c.items() if not (v[1] in ("stge", "ltarf") and a <= k <= b)}
        for j, (couleur, source) in couleurs.items():
            await self.noter_couleur(j, couleur, source)

    async def oublier_couleur_manuelle(self, j):
        if self.c.get(j, (None, None))[1] == "manuel":
            del self.c[j]

    async def supprimer_releves(self, g, a, b):
        s = self.r.get(g, {})
        cles = [t for t in s if a <= t < b]
        for t in cles:
            del s[t]
        return len(cles)

    async def enregistrer(self, res: Resultat, kva):
        for jr in res.jours.values():
            if jr.total is None and jr.date in self.j:
                continue
            self.j[jr.date] = {"jour": jr.date, "total_kwh": jr.total, "hc_kwh": jr.hc, "hp_kwh": jr.hp, "detail": jr.detail,
                               "cout": jr.cout, "cout_hc": jr.cout_hc, "cout_hp": jr.cout_hp, "couleur": jr.couleur,
                               "source_couleur": jr.source_couleur, "pmax_va": jr.pmax_va, "pmax_heure": jr.pmax_heure,
                               "complet": jr.complet}
        for d in res.demi_heures:
            self.dh[d.debut] = {"debut": d.debut, "kwh": d.kwh, "w_ccasn": d.w_ccasn, "tarif": d.tarif, "couleur": d.couleur, "cout": d.cout}
        for h in res.horaires:
            for k, kwh in h.kwh.items():
                self.h[(h.debut, *k)] = (kwh, h.cout.get(k))

    async def jours(self, a, b):
        return [v for k, v in sorted(self.j.items()) if a <= k <= b]

    async def courbe(self, a, b):
        return [v for k, v in sorted(self.dh.items()) if a <= k < b]

    async def compter(self):
        out = {g: len(v) for g, v in self.r.items()}
        out["jours"] = sum(1 for v in self.j.values() if v["total_kwh"] is not None)
        return out

    async def lignes_prix(self):
        return [{"debut": d, "couleur": c, "tarif": t, "prix": p} for (d, c, t), p in sorted(self.prix.items(), reverse=True)]

    async def supprimer_prix(self, debut):
        self.prix = {k: v for k, v in self.prix.items() if k[0] != debut}

    async def horaires(self, a, b):
        return [{"debut": d, "couleur": c, "tarif": t, "kwh": k, "cout": co}
                for (d, c, t), (k, co) in sorted(self.h.items()) if a <= d < b]

    async def premier_jour(self):
        jours = [k for k, v in self.j.items() if v["total_kwh"] is not None]
        return min(jours) if jours else None

    async def taux(self):
        from linky_tic.facturation import TAUX_DEFAUT
        return sorted(getattr(self, "tx", {}).values(), key=lambda t: t.debut) or [TAUX_DEFAUT]

    async def enregistrer_taux(self, t):
        self.tx = getattr(self, "tx", {})
        self.tx[t.debut] = t

    async def supprimer_taux(self, debut):
        getattr(self, "tx", {}).pop(debut, None)

    async def abonnements(self):
        return sorted(getattr(self, "ab", {}).items())

    async def enregistrer_abonnement(self, debut, montant):
        self.ab = getattr(self, "ab", {})
        self.ab[debut] = montant

    async def supprimer_abonnement(self, debut):
        getattr(self, "ab", {}).pop(debut, None)

    async def remplacer_contrat(self, prix, abonnements, remplacer):
        if remplacer:
            self.prix, self.ab = {}, {}
        await self.enregistrer_prix(prix)
        self.ab = getattr(self, "ab", {})
        self.ab.update(dict(abonnements))

    async def contrats(self):
        return sorted(getattr(self, "ct", {}).values(), key=lambda c: c.debut)

    async def enregistrer_contrat(self, ct):
        self.ct = getattr(self, "ct", {})
        self.ct[ct.debut] = ct

    async def supprimer_contrat(self, debut):
        getattr(self, "ct", {}).pop(debut, None)

    async def cumul_horaire(self, depuis):
        out, sommes = {}, {}
        for (debut, c, t), (kwh, cout) in sorted(self.h.items()):
            sk, sc = sommes.get((c, t), (0.0, 0.0))
            sk, sc = sk + kwh, sc + (cout or 0)
            sommes[(c, t)] = (sk, sc)
            if debut >= depuis:
                out.setdefault((c, t), []).append((debut, kwh, sk, cout, sc))
        return out


class FauxHA:
    def __init__(self):
        self.connecte = asyncio.Event()
        self.connecte.set()
        self.ecrits, self.stats, self.rappel = {}, [], None

    async def etats(self):
        e = {"sensor.lixee_site_id": "12345678901234", "sensor.lixee_pref": "6", "sensor.lixee_status_register": "833AD401",
             "sensor.lixee_current_price": "HP ROUGE", "sensor.lixee_sinsts": "416"}
        e.update({f"sensor.prix_tempo_{c}_{t}": p for c, t, p in [
            ("blue", "hc", "0.1356"), ("blue", "hp", "0.1654"), ("white", "hc", "0.1536"), ("white", "hp", "0.1921"),
            ("red", "hc", "0.1615"), ("red", "hp", "0.7295")]})
        return [{"entity_id": k, "state": v} for k, v in e.items()]

    async def statistiques(self, ids, a, b, periode):
        out = {}
        for g, v in FIN_DE_JOUR.items():
            eid = f"sensor.lixee_{g}"
            if eid in ids:
                out[eid] = [l for l in statistiques_ha(v) if a.timestamp() * 1000 <= l["start"] < b.timestamp() * 1000]
        return out

    async def historique(self, ids, a, b):
        t = datetime(2026, 12, 7, 18, 0, tzinfo=UTC)
        if not a <= t < b:
            return {}
        return {
            "sensor.lixee_status_register": [{"s": "AF3A9000", "lu": (t - timedelta(hours=1)).timestamp()}],
            "sensor.lixee_smaxsn": [{"s": "5200", "lu": t.timestamp()}],
            "sensor.lixee_ccasn": [{"s": "2400", "lu": t.timestamp()}],
        }

    async def panneaux(self):
        return []

    async def abonner_etats(self, rappel):
        self.rappel = rappel

    async def ecrire_etat(self, entite, etat, attributs):
        self.ecrits[entite] = (etat, attributs)

    async def importer_statistiques(self, meta, lignes):
        self.stats.append((meta, lignes))


@pytest.fixture
def service(monkeypatch):
    monkeypatch.setattr(svc, "aujourd_hui", lambda: date(2026, 12, 8))
    base = FausseBase()
    # grille choisie dans « Mon offre » (EDF Tempo du 1er août 2026), valable pour toutes les dates
    base.prix = {(date(2000, 1, 1), c, t): p for c, t, p in [
        ("BLEU", "HC", 0.1356), ("BLEU", "HP", 0.1654), ("BLANC", "HC", 0.1536), ("BLANC", "HP", 0.1921),
        ("ROUGE", "HC", 0.1615), ("ROUGE", "HP", 0.7295)]}
    s = svc.Service(Config(), base, FauxHA())
    return s


def test_import_initial_puis_publication(service):
    async def scenario():
        await service.demarrer()
        await service.publier()

    asyncio.run(scenario())
    base, ha = service.base, service.ha
    assert service.prm == "12345678901234" and service.puissance_kva == 6
    assert len(base.prix) == 6
    assert base.etat["import_initial"]["statistiques"] == 38 * 6
    assert base.j[date(2026, 12, 7)]["total_kwh"] == pytest.approx(11.077, abs=0.01)
    # STGE de l'historique : le 7 rouge et le 8 rouge annoncé (lendemain), sources STGE
    assert base.c[date(2026, 12, 7)] == ("ROUGE", "stge")
    assert base.c[date(2026, 12, 8)] == ("ROUGE", "stge")
    etat, attributs = ha.ecrits["sensor.tic_linky_12345678901234_consumption"]
    assert etat == pytest.approx(11.08, abs=0.01)
    assert attributs["dailyweek_MP"].split(",")[0] == "5.2"
    assert attributs["curves"][-1]["kw"][37] == 2.4  # CCASN publié à 19 h : demi-heure de 18 h 30 à 19 h (Paris)
    ids = {m["statistic_id"] for m, _ in ha.stats}
    # unit_class toujours présente, explicite (None pour les euros) : sinon avertissement de HA, refus à partir de 2026.11
    assert all("unit_class" in m and "mean_type" in m for m, _ in ha.stats)
    assert {m["unit_class"] for m, _ in ha.stats if m["statistic_id"].startswith("linky_tic:cout_")} == {None}
    assert {m["unit_class"] for m, _ in ha.stats if m["statistic_id"].startswith("linky_tic:conso_")} == {"energy"}
    assert "linky_tic:conso_rouge_hp" in ids and "linky_tic:cout_bleu_hc" in ids
    conso_rouge_hp = [l for m, l in ha.stats if m["statistic_id"] == "linky_tic:conso_rouge_hp"][0]
    assert conso_rouge_hp[-1]["sum"] == pytest.approx(501.409 - 484.244, abs=0.01)
    assert service.base.etat["statistiques_jusqua"]


def test_temps_reel_index_et_stge(service):
    async def scenario():
        await service.demarrer()
        t = "2026-12-08T11:00:00+01:00"
        for eid, etat in (("sensor.lixee_easf06", "502.5"), ("sensor.lixee_status_register", "873AD401"),
                          ("sensor.lixee_sinsts", "1200"), ("sensor.autre", "1")):
            await ha.rappel({"data": {"entity_id": eid, "new_state": {"state": etat, "last_changed": t}}})

    ha = service.ha
    asyncio.run(scenario())
    assert service.base.r["easf06"][datetime.fromisoformat("2026-12-08T11:00:00+01:00")] == 502.5
    # 0x873AD401 : bits 26-27 = 01 → demain bleu
    assert service.base.c[date(2026, 12, 9)] == ("BLEU", "stge")
    assert service.resume_instantane()["sinsts_va"] == 1200
    assert service.resume_instantane()["couleur_demain"] == "BLEU"


def test_stge_restaure_apres_unavailable_ignore(service):
    async def scenario():
        await service.demarrer()
        t = "2026-12-08T11:00:00+01:00"
        # 0x8B3AD401 : demain blanc, mais publié au retour d'un « unavailable » : valeur peut-être périmée
        await service.ha.rappel({"data": {"entity_id": "sensor.lixee_status_register",
                                          "old_state": {"state": "unavailable"},
                                          "new_state": {"state": "8B3AD401", "last_changed": t}}})

    asyncio.run(scenario())
    assert date(2026, 12, 9) not in service.base.c
    assert service.base.t["stge"][datetime.fromisoformat("2026-12-08T11:00:00+01:00")] == "8B3AD401"


def test_appliquer_offre_du_catalogue(service, monkeypatch):
    async def scenario():
        await service.demarrer()
        monkeypatch.setattr(service, "recalculer_tout", lambda: asyncio.sleep(0))
        return await service.appliquer_contrat("EDF", "Tempo", "TEMPO", 6)

    c = asyncio.run(scenario())
    base = service.base
    # Historique : « Tarif Bleu » Tempo jusqu'au 31/07/2026, puis « Tempo » depuis le 01/08/2026
    assert c["grilles"] == 2
    assert base.prix[(date(2026, 8, 1), "ROUGE", "HP")] == 0.7295
    assert base.prix[(date(2000, 1, 1), "ROUGE", "HP")] == 0.6468
    assert base.ab == {date(2000, 1, 1): 15.5, date(2026, 8, 1): 15.8}
    assert base.etat["contrat"]["offre"] == "Tempo"
    with pytest.raises(ValueError):
        asyncio.run(service.appliquer_contrat("EDF", "Zen Fixe", "BASE", 6))

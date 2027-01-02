"""Accès à la base PostgreSQL de l'add-on (asyncpg)."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterable
from datetime import UTC, date, datetime
from importlib import resources
from typing import Any

import asyncpg

from .decoupage import Releve
from .facturation import Taux
from .mensuel import Contrat
from .moteur import Resultat
from .prix import Grille, LignePrix
from .tarifs import PARIS

log = logging.getLogger(__name__)

TABLES_GRAFANA = ("releve", "releve_texte", "couleur_tempo", "jour", "conso_horaire", "courbe_30min",
                  "grille_prix", "abonnement", "mensualite", "taux_taxes")

# Une couleur observée par le STGE n'est jamais remplacée par une couleur déduite
PRIORITE_COULEUR = {"index": 1, "ltarf": 2, "stge": 3, "manuel": 4}


class Base:
    def __init__(self, pool: asyncpg.Pool):
        self.pool = pool

    @classmethod
    async def ouvrir(cls, dsn: str) -> Base:
        async def init(conn):
            await conn.set_type_codec("jsonb", encoder=json.dumps, decoder=json.loads, schema="pg_catalog")

        pool = await asyncpg.create_pool(dsn, min_size=1, max_size=4, init=init)
        base = cls(pool)
        await base.migrer()
        return base

    async def fermer(self) -> None:
        await self.pool.close()

    async def ping(self) -> None:
        """Requête minimale : la base répond (route de santé du watchdog)."""
        async with self.pool.acquire() as c:
            await c.fetchval("SELECT 1")

    async def migrer(self) -> None:
        fichiers = sorted(
            (f for f in (resources.files("linky_tic") / "migrations").iterdir() if f.name.endswith(".sql")),
            key=lambda f: f.name,
        )
        async with self.pool.acquire() as c:
            await c.execute("CREATE TABLE IF NOT EXISTS schema_version (version int PRIMARY KEY, applique timestamptz NOT NULL DEFAULT now())")
            faites = {r["version"] for r in await c.fetch("SELECT version FROM schema_version")}
            for f in fichiers:
                v = int(f.name.split("_", 1)[0])
                if v in faites:
                    continue
                async with c.transaction():
                    await c.execute(f.read_text(encoding="utf-8"))
                    await c.execute("INSERT INTO schema_version (version) VALUES ($1)", v)
                log.info("Base : migration %s appliquée", f.name)
            # Lecture seule pour Grafana (rôle créé par run.sh si grafana_password est renseigné). La table etat,
            # qui contient les secrets des exports, n'est jamais ouverte.
            if await c.fetchval("SELECT 1 FROM pg_roles WHERE rolname = 'grafana_ro'"):
                await c.execute("GRANT USAGE ON SCHEMA public TO grafana_ro")
                for t in TABLES_GRAFANA:
                    if await c.fetchval("SELECT to_regclass($1)", f"public.{t}"):
                        await c.execute(f"GRANT SELECT ON {t} TO grafana_ro")
                await c.execute("REVOKE ALL ON etat FROM grafana_ro")

    # ------------------------------------------------------------------ relevés

    async def ajouter_releves(self, grandeur: str, releves: Iterable[Releve], source: str) -> int:
        lignes = [(grandeur, t, float(v), source) for t, v in releves]
        if not lignes:
            return 0
        async with self.pool.acquire() as c:
            await c.executemany(
                "INSERT INTO releve (grandeur, instant, valeur, source) VALUES ($1, $2, $3, $4) ON CONFLICT DO NOTHING",
                lignes,
            )
        return len(lignes)

    async def ajouter_textes(self, grandeur: str, etats: Iterable[tuple[datetime, str]], source: str) -> None:
        lignes = [(grandeur, t, v, source) for t, v in etats]
        if lignes:
            async with self.pool.acquire() as c:
                await c.executemany(
                    "INSERT INTO releve_texte (grandeur, instant, valeur, source) VALUES ($1, $2, $3, $4) ON CONFLICT DO NOTHING",
                    lignes,
                )

    async def releves(self, grandeur: str, debut: datetime, fin: datetime) -> list[Releve]:
        """Relevés entre debut et fin, plus le dernier d'avant et le premier d'après (pour interpoler)."""
        async with self.pool.acquire() as c:
            rows = await c.fetch(
                """
                (SELECT instant, valeur FROM releve WHERE grandeur = $1 AND instant < $2 ORDER BY instant DESC LIMIT 1)
                UNION ALL
                (SELECT instant, valeur FROM releve WHERE grandeur = $1 AND instant >= $2 AND instant <= $3)
                UNION ALL
                (SELECT instant, valeur FROM releve WHERE grandeur = $1 AND instant > $3 ORDER BY instant LIMIT 1)
                """,
                grandeur, debut, fin,
            )
        return sorted((r["instant"], r["valeur"]) for r in rows)

    async def maxima_journaliers(self, grandeur: str) -> list[tuple[date, float]]:
        """Plus haute valeur d'un index pour chaque jour (heure de Paris). Un relevé à minuit pile clôt la veille
        (index à 0 h = fin du jour précédent), comme les relevés journaliers importés."""
        # Heures UTC, puis jour de Paris en Python : le décalage de Paris étant d'un nombre entier d'heures, une heure
        # UTC tombe toujours dans un seul jour.
        jours: dict[date, float] = {}
        for h, v in await self.maxima_horaires(grandeur):
            j = h.astimezone(PARIS).date()
            jours[j] = max(jours.get(j, v), v)
        return sorted(jours.items())

    async def maxima_horaires(self, grandeur: str) -> list[tuple[datetime, float]]:
        """Plus haute valeur d'un index pour chaque heure (UTC, sans dépendre des fuseaux du serveur)."""
        async with self.pool.acquire() as c:
            rows = await c.fetch(
                """SELECT date_trunc('hour', (instant - interval '1 microsecond') AT TIME ZONE 'UTC') AS h, max(valeur) AS v
                   FROM releve WHERE grandeur = $1 AND valeur > 0 AND valeur <> 'NaN' GROUP BY 1""",
                grandeur)
        return sorted((r["h"].replace(tzinfo=UTC), r["v"]) for r in rows)

    async def bornes_releves(self, grandeur: str) -> tuple[datetime | None, datetime | None]:
        async with self.pool.acquire() as c:
            r = await c.fetchrow("SELECT min(instant) AS a, max(instant) AS b FROM releve WHERE grandeur = $1", grandeur)
        return r["a"], r["b"]

    async def premier_releve(self, grandeur: str, sauf_source: str | None = None) -> Releve | None:
        async with self.pool.acquire() as c:
            r = await c.fetchrow(
                "SELECT instant, valeur FROM releve WHERE grandeur = $1 AND ($2::text IS NULL OR source <> $2) "
                "ORDER BY instant LIMIT 1", grandeur, sauf_source)
        return (r["instant"], r["valeur"]) if r else None

    async def a_source(self, source: str) -> bool:
        async with self.pool.acquire() as c:
            return await c.fetchval("SELECT EXISTS (SELECT 1 FROM releve WHERE source = $1)", source)

    async def supprimer_source(self, source: str) -> int:
        """Retire les relevés d'une source importée (réimport) ; les couleurs de cette source aussi."""
        async with self.pool.acquire() as c:
            n = await c.fetchval("WITH s AS (DELETE FROM releve WHERE source = $1 RETURNING 1) SELECT count(*) FROM s", source)
            await c.execute("DELETE FROM couleur_tempo WHERE source = $1", source)
        return n

    async def completer_pmax(self, pmax: dict[date, float]) -> None:
        """Puissance max (VA) des jours qui n'en ont pas (historique importé, sans l'heure)."""
        async with self.pool.acquire() as c:
            await c.executemany(
                "UPDATE jour SET pmax_va = $2 WHERE jour = $1 AND pmax_va IS NULL", list(pmax.items()))

    async def dernier_releve(self, grandeur: str) -> Releve | None:
        async with self.pool.acquire() as c:
            r = await c.fetchrow("SELECT instant, valeur FROM releve WHERE grandeur = $1 ORDER BY instant DESC LIMIT 1", grandeur)
        return (r["instant"], r["valeur"]) if r else None

    # ------------------------------------------------------------------ totaux journaliers importés (MyElectricalData)

    async def noter_journaliers(self, jours: dict[date, float]) -> None:
        """Totaux journaliers importés ; un jour déjà importé est remplacé."""
        async with self.pool.acquire() as c:
            await c.executemany(
                "INSERT INTO conso_journaliere (jour, kwh) VALUES ($1, $2) "
                "ON CONFLICT (jour) DO UPDATE SET kwh = EXCLUDED.kwh, maj = now()", list(jours.items()))

    async def journaliers(self) -> dict[date, float]:
        async with self.pool.acquire() as c:
            return {r["jour"]: r["kwh"] for r in await c.fetch("SELECT jour, kwh FROM conso_journaliere ORDER BY jour")}

    async def oublier_journaliers(self, annee: int | None = None) -> None:
        """Totaux importés : ceux d'une année, ou tous."""
        async with self.pool.acquire() as c:
            await c.execute("DELETE FROM conso_journaliere WHERE $1::int IS NULL OR extract(year FROM jour) = $1::int", annee)

    async def remplir_jours(self, lignes: list[tuple[date, float, dict | None, float | None]]) -> None:
        """Jours sans mesure : (jour, kWh, répartition, coût) d'après les totaux importés. Un jour calculé d'après des
        relevés n'est jamais modifié ; un total retiré de l'import disparaît."""
        async with self.pool.acquire() as c, c.transaction():
            await c.execute(
                "UPDATE jour SET total_kwh = NULL, hc_kwh = NULL, hp_kwh = NULL, detail = NULL, cout = NULL, cout_hc = NULL, "
                "cout_hp = NULL, complet = false, source_total = NULL, maj = now() "
                "WHERE source_total = 'med' AND jour <> ALL($1::date[])", [l[0] for l in lignes])
            await c.executemany(
                """
                INSERT INTO jour (jour, total_kwh, hc_kwh, hp_kwh, detail, cout, cout_hc, cout_hp, complet, source_total, maj)
                VALUES ($1, $2::float8, CASE WHEN $3::jsonb IS NULL THEN NULL ELSE 0 END,
                        CASE WHEN $3::jsonb IS NULL THEN NULL ELSE $2::float8 END, $3::jsonb, $4::float8,
                        CASE WHEN $4::float8 IS NULL THEN NULL ELSE 0 END, $4::float8, true, 'med', now())
                ON CONFLICT (jour) DO UPDATE SET
                  total_kwh = EXCLUDED.total_kwh, hc_kwh = EXCLUDED.hc_kwh, hp_kwh = EXCLUDED.hp_kwh, detail = EXCLUDED.detail,
                  cout = EXCLUDED.cout, cout_hc = EXCLUDED.cout_hc, cout_hp = EXCLUDED.cout_hp, complet = true,
                  source_total = 'med', maj = now()
                WHERE jour.total_kwh IS NULL OR jour.source_total = 'med'
                """, lignes)

    async def totaux_manuels(self) -> dict[date, float]:
        async with self.pool.acquire() as c:
            return {r["jour"]: r["total_kwh"] for r in await c.fetch("SELECT jour, total_kwh FROM jour WHERE source_total = 'manuel' ORDER BY jour")}

    async def fixer_totaux(self, lignes: list[tuple[date, float, dict | None, float | None]]) -> None:
        """Totaux saisis à la main : (jour, kWh, répartition, coût). Ils remplacent la mesure, qui reste dans les relevés."""
        async with self.pool.acquire() as c:
            await c.executemany(
                """
                INSERT INTO jour (jour, total_kwh, hc_kwh, hp_kwh, detail, cout, cout_hc, cout_hp, complet, source_total, maj)
                VALUES ($1, $2::float8, CASE WHEN $3::jsonb IS NULL THEN NULL ELSE 0 END,
                        CASE WHEN $3::jsonb IS NULL THEN NULL ELSE $2::float8 END, $3::jsonb, $4::float8,
                        CASE WHEN $4::float8 IS NULL THEN NULL ELSE 0 END, $4::float8, true, 'manuel', now())
                ON CONFLICT (jour) DO UPDATE SET
                  total_kwh = EXCLUDED.total_kwh, hc_kwh = EXCLUDED.hc_kwh, hp_kwh = EXCLUDED.hp_kwh, detail = EXCLUDED.detail,
                  cout = EXCLUDED.cout, cout_hc = EXCLUDED.cout_hc, cout_hp = EXCLUDED.cout_hp, complet = true,
                  source_total = 'manuel', maj = now()
                """, lignes)

    async def oublier_total(self, jour: date) -> bool:
        """Total saisi retiré : le jour est vidé, à recalculer d'après les relevés."""
        async with self.pool.acquire() as c:
            r = await c.execute(
                "UPDATE jour SET total_kwh = NULL, hc_kwh = NULL, hp_kwh = NULL, detail = NULL, cout = NULL, cout_hc = NULL, "
                "cout_hp = NULL, complet = false, source_total = NULL, maj = now() WHERE jour = $1 AND source_total = 'manuel'", jour)
        return r.endswith(" 1")

    async def compter(self) -> dict[str, int]:
        async with self.pool.acquire() as c:
            rows = await c.fetch("SELECT grandeur, count(*) AS n FROM releve GROUP BY grandeur ORDER BY grandeur")
            n_jours = await c.fetchval("SELECT count(*) FROM jour WHERE total_kwh IS NOT NULL")
        out = {r["grandeur"]: r["n"] for r in rows}
        out["jours"] = n_jours
        return out

    async def taille(self) -> dict[str, Any]:
        """Taille de la base, des plus grosses tables, et relevés ajoutés sur les 30 derniers jours (croissance)."""
        async with self.pool.acquire() as c:
            total = await c.fetchval("SELECT pg_database_size(current_database())")
            tables = await c.fetch(
                "SELECT relname AS nom, pg_total_relation_size(relid) AS octets, n_live_tup AS lignes "
                "FROM pg_stat_user_tables ORDER BY pg_total_relation_size(relid) DESC LIMIT 6")
            mois = await c.fetchval("SELECT count(*) FROM releve WHERE instant >= now() - interval '30 days'")
            mois += await c.fetchval("SELECT count(*) FROM releve_texte WHERE instant >= now() - interval '30 days'")
        return {"octets": total, "tables": [dict(t) for t in tables], "releves_30_jours": mois}

    # ------------------------------------------------------------------ couleurs

    async def noter_couleur(self, jour: date, couleur: str, source: str) -> None:
        async with self.pool.acquire() as c:
            await c.execute(
                """
                INSERT INTO couleur_tempo (jour, couleur, source) VALUES ($1, $2, $3)
                ON CONFLICT (jour) DO UPDATE SET couleur = EXCLUDED.couleur, source = EXCLUDED.source, maj = now()
                WHERE (CASE couleur_tempo.source WHEN 'manuel' THEN 4 WHEN 'stge' THEN 3 WHEN 'ltarf' THEN 2 ELSE 1 END)
                   <= (CASE EXCLUDED.source WHEN 'manuel' THEN 4 WHEN 'stge' THEN 3 WHEN 'ltarf' THEN 2 ELSE 1 END)
                """,
                jour, couleur, source,
            )

    async def textes(self, grandeur: str, depuis: datetime | None = None) -> list[tuple[datetime, str]]:
        async with self.pool.acquire() as c:
            rows = await c.fetch("SELECT instant, valeur FROM releve_texte WHERE grandeur = $1 AND ($2::timestamptz IS NULL "
                                 "OR instant >= $2) ORDER BY instant", grandeur, depuis)
        return [(r["instant"], r["valeur"]) for r in rows]

    async def remplacer_couleurs_relevees(self, couleurs: dict[date, tuple[str, str]]) -> None:
        """Couleurs lues sur le compteur (sources stge et ltarf) entièrement remplacées ; les corrections manuelles
        restent prioritaires, et une couleur du compteur reste prioritaire sur l'import EDF."""
        async with self.pool.acquire() as c:
            async with c.transaction():
                if couleurs:  # seulement sur les jours recalculés
                    await c.execute("DELETE FROM couleur_tempo WHERE source IN ('stge', 'ltarf') AND jour BETWEEN $1 AND $2",
                                    min(couleurs), max(couleurs))
                await c.executemany(
                    """
                    INSERT INTO couleur_tempo (jour, couleur, source) VALUES ($1, $2, $3)
                    ON CONFLICT (jour) DO UPDATE SET couleur = EXCLUDED.couleur, source = EXCLUDED.source, maj = now()
                    WHERE (CASE couleur_tempo.source WHEN 'manuel' THEN 4 WHEN 'stge' THEN 3 WHEN 'ltarf' THEN 2 ELSE 1 END)
                       <= (CASE EXCLUDED.source WHEN 'manuel' THEN 4 WHEN 'stge' THEN 3 WHEN 'ltarf' THEN 2 ELSE 1 END)
                    """,
                    [(j, c_, s) for j, (c_, s) in couleurs.items()],
                )

    async def couleurs(self, debut: date, fin: date) -> dict[date, tuple[str, str]]:
        async with self.pool.acquire() as c:
            rows = await c.fetch("SELECT jour, couleur, source FROM couleur_tempo WHERE jour BETWEEN $1 AND $2", debut, fin)
        return {r["jour"]: (r["couleur"], r["source"]) for r in rows}

    # ------------------------------------------------------------------ corrections manuelles

    async def oublier_couleur_manuelle(self, jour: date) -> None:
        async with self.pool.acquire() as c:
            await c.execute("DELETE FROM couleur_tempo WHERE jour = $1 AND source = 'manuel'", jour)

    @staticmethod
    def _table_de(grandeur: str) -> str:
        return "releve_texte" if grandeur in ("ltarf", "stge", "ngtf") else "releve"

    async def releves_periode(self, grandeur: str, debut: datetime, fin: datetime, limite: int = 500) -> tuple[int, list[dict]]:
        t = self._table_de(grandeur)
        async with self.pool.acquire() as c:
            n = await c.fetchval(f"SELECT count(*) FROM {t} WHERE grandeur = $1 AND instant >= $2 AND instant < $3",
                                 grandeur, debut, fin)
            rows = await c.fetch(f"SELECT instant, valeur, source FROM {t} WHERE grandeur = $1 AND instant >= $2 "
                                 f"AND instant < $3 ORDER BY instant LIMIT $4", grandeur, debut, fin, limite)
        return n, [dict(r) for r in rows]

    async def supprimer_releves(self, grandeur: str, debut: datetime, fin: datetime) -> int:
        t = self._table_de(grandeur)
        async with self.pool.acquire() as c:
            r = await c.execute(f"DELETE FROM {t} WHERE grandeur = $1 AND instant >= $2 AND instant < $3", grandeur, debut, fin)
        return int(r.split()[-1])

    # ------------------------------------------------------------------ résultats

    async def enregistrer(self, res: Resultat, puissance_souscrite_kva: float | None) -> None:
        async with self.pool.acquire() as c, c.transaction():
            for j, (couleur, source) in res.couleurs.items():
                if source == "index":
                    await c.execute(
                        """
                        INSERT INTO couleur_tempo (jour, couleur, source) VALUES ($1, $2, 'index')
                        ON CONFLICT (jour) DO UPDATE SET couleur = EXCLUDED.couleur, maj = now()
                        WHERE couleur_tempo.source = 'index' AND couleur_tempo.couleur <> EXCLUDED.couleur
                        """,
                        j, couleur,
                    )
            await c.executemany(
                """
                INSERT INTO jour (jour, total_kwh, hc_kwh, hp_kwh, detail, cout, cout_hc, cout_hp, couleur, source_couleur,
                                  pmax_va, pmax_heure, pmax_depasse, complet, maj)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, now())
                ON CONFLICT (jour) DO UPDATE SET
                  total_kwh = CASE WHEN EXCLUDED.total_kwh IS NULL OR jour.source_total = 'manuel' THEN jour.total_kwh ELSE EXCLUDED.total_kwh END,
                  hc_kwh = CASE WHEN jour.source_total = 'manuel' THEN jour.hc_kwh ELSE COALESCE(EXCLUDED.hc_kwh, jour.hc_kwh) END,
                  hp_kwh = CASE WHEN jour.source_total = 'manuel' THEN jour.hp_kwh ELSE COALESCE(EXCLUDED.hp_kwh, jour.hp_kwh) END,
                  detail = CASE WHEN jour.source_total = 'manuel' THEN jour.detail ELSE COALESCE(EXCLUDED.detail, jour.detail) END,
                  cout = CASE WHEN EXCLUDED.total_kwh IS NULL OR jour.source_total = 'manuel' THEN jour.cout ELSE EXCLUDED.cout END,
                  cout_hc = CASE WHEN EXCLUDED.total_kwh IS NULL OR jour.source_total = 'manuel' THEN jour.cout_hc ELSE EXCLUDED.cout_hc END,
                  cout_hp = CASE WHEN EXCLUDED.total_kwh IS NULL OR jour.source_total = 'manuel' THEN jour.cout_hp ELSE EXCLUDED.cout_hp END,
                  couleur = COALESCE(EXCLUDED.couleur, jour.couleur),
                  source_couleur = COALESCE(EXCLUDED.source_couleur, jour.source_couleur),
                  pmax_va = COALESCE(EXCLUDED.pmax_va, jour.pmax_va),
                  pmax_heure = COALESCE(EXCLUDED.pmax_heure, jour.pmax_heure),
                  pmax_depasse = COALESCE(EXCLUDED.pmax_depasse, jour.pmax_depasse),
                  complet = CASE WHEN jour.source_total = 'manuel' THEN true
                                 ELSE EXCLUDED.complet OR (EXCLUDED.total_kwh IS NULL AND jour.complet) END,
                  source_total = CASE WHEN EXCLUDED.total_kwh IS NULL OR jour.source_total = 'manuel' THEN jour.source_total END,
                  maj = now()
                """,
                [
                    (
                        jr.date, jr.total, jr.hc, jr.hp, jr.detail or None, jr.cout, jr.cout_hc, jr.cout_hp,
                        jr.couleur, jr.source_couleur, jr.pmax_va, jr.pmax_heure,
                        (jr.pmax_va / 1000 > puissance_souscrite_kva) if jr.pmax_va is not None and puissance_souscrite_kva else None,
                        jr.complet,
                    )
                    for jr in res.jours.values()
                ],
            )
            lignes_h = [
                (h.debut, couleur, tarif, kwh, h.cout.get((couleur, tarif)))
                for h in res.horaires
                for (couleur, tarif), kwh in h.kwh.items()
            ]
            await c.executemany(
                """
                INSERT INTO conso_horaire (debut, couleur, tarif, kwh, cout) VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT (debut, couleur, tarif) DO UPDATE SET kwh = EXCLUDED.kwh, cout = EXCLUDED.cout
                """,
                lignes_h,
            )
            await c.executemany(
                """
                INSERT INTO courbe_30min (debut, kwh, w_ccasn, tarif, couleur, cout) VALUES ($1, $2, $3, $4, $5, $6)
                ON CONFLICT (debut) DO UPDATE SET
                  kwh = COALESCE(EXCLUDED.kwh, courbe_30min.kwh),
                  w_ccasn = COALESCE(EXCLUDED.w_ccasn, NULLIF(courbe_30min.w_ccasn, 0)),
                  tarif = EXCLUDED.tarif,
                  couleur = COALESCE(EXCLUDED.couleur, courbe_30min.couleur),
                  cout = COALESCE(EXCLUDED.cout, courbe_30min.cout)
                """,
                [(d.debut, d.kwh, d.w_ccasn, d.tarif, d.couleur, d.cout) for d in res.demi_heures],
            )

    async def jours(self, debut: date, fin: date) -> list[dict[str, Any]]:
        async with self.pool.acquire() as c:
            rows = await c.fetch("SELECT * FROM jour WHERE jour BETWEEN $1 AND $2 ORDER BY jour", debut, fin)
        return [dict(r) for r in rows]

    async def horaires(self, debut: datetime, fin: datetime) -> list[dict[str, Any]]:
        async with self.pool.acquire() as c:
            rows = await c.fetch("SELECT * FROM conso_horaire WHERE debut >= $1 AND debut < $2 ORDER BY debut", debut, fin)
        return [dict(r) for r in rows]

    async def premier_jour(self) -> date | None:
        async with self.pool.acquire() as c:
            return await c.fetchval("SELECT min(jour) FROM jour WHERE total_kwh IS NOT NULL")

    async def courbe(self, debut: datetime, fin: datetime) -> list[dict[str, Any]]:
        async with self.pool.acquire() as c:
            rows = await c.fetch("SELECT * FROM courbe_30min WHERE debut >= $1 AND debut < $2 ORDER BY debut", debut, fin)
        return [dict(r) for r in rows]

    async def cumul_horaire(self, depuis: datetime) -> dict[tuple[str, str], list[tuple[datetime, float, float, float | None, float | None]]]:
        """Par (couleur, tarif) : (heure, kwh, somme kWh depuis l'origine, coût, somme des coûts) à partir de `depuis`."""
        async with self.pool.acquire() as c:
            rows = await c.fetch(
                """
                SELECT * FROM (
                  SELECT debut, couleur, tarif, kwh, cout,
                         sum(kwh) OVER w AS somme_kwh,
                         sum(COALESCE(cout, 0)) OVER w AS somme_cout
                  FROM conso_horaire
                  WINDOW w AS (PARTITION BY couleur, tarif ORDER BY debut)
                ) t WHERE debut >= $1 ORDER BY debut
                """,
                depuis,
            )
        out: dict[tuple[str, str], list] = {}
        for r in rows:
            out.setdefault((r["couleur"], r["tarif"]), []).append(
                (r["debut"], r["kwh"], r["somme_kwh"], r["cout"], r["somme_cout"])
            )
        return out

    # ------------------------------------------------------------------ prix

    async def grille(self) -> Grille:
        async with self.pool.acquire() as c:
            rows = await c.fetch("SELECT debut, couleur, tarif, prix FROM grille_prix")
        return Grille(LignePrix(r["debut"], r["couleur"], r["tarif"], r["prix"]) for r in rows)

    async def lignes_prix(self) -> list[dict[str, Any]]:
        async with self.pool.acquire() as c:
            rows = await c.fetch("SELECT debut, couleur, tarif, prix FROM grille_prix ORDER BY debut DESC, couleur, tarif")
        return [dict(r) for r in rows]

    async def enregistrer_prix(self, lignes: Iterable[LignePrix]) -> None:
        async with self.pool.acquire() as c:
            await c.executemany(
                """
                INSERT INTO grille_prix (debut, couleur, tarif, prix) VALUES ($1, $2, $3, $4)
                ON CONFLICT (debut, couleur, tarif) DO UPDATE SET prix = EXCLUDED.prix
                """,
                [(l.debut, l.couleur, l.tarif, l.prix) for l in lignes],
            )

    async def supprimer_prix(self, debut: date) -> None:
        async with self.pool.acquire() as c:
            await c.execute("DELETE FROM grille_prix WHERE debut = $1", debut)

    # ------------------------------------------------------------------ mensualités

    async def contrats(self) -> list[Contrat]:
        async with self.pool.acquire() as c:
            rows = await c.fetch("SELECT debut, mensualite, abonnement FROM mensualite ORDER BY debut")
        return [Contrat(r["debut"], r["mensualite"], r["abonnement"]) for r in rows]

    async def enregistrer_contrat(self, ct: Contrat) -> None:
        async with self.pool.acquire() as c:
            await c.execute(
                """
                INSERT INTO mensualite (debut, mensualite, abonnement) VALUES ($1, $2, $3)
                ON CONFLICT (debut) DO UPDATE SET mensualite = EXCLUDED.mensualite, abonnement = EXCLUDED.abonnement
                """,
                ct.debut, ct.mensualite, ct.abonnement,
            )

    async def supprimer_contrat(self, debut: date) -> None:
        async with self.pool.acquire() as c:
            await c.execute("DELETE FROM mensualite WHERE debut = $1", debut)

    # ------------------------------------------------------------------ contrat choisi dans le catalogue

    async def abonnements(self) -> list[tuple[date, float]]:
        async with self.pool.acquire() as c:
            rows = await c.fetch("SELECT debut, montant FROM abonnement ORDER BY debut")
        return [(r["debut"], r["montant"]) for r in rows]

    async def enregistrer_abonnement(self, debut: date, montant: float) -> None:
        async with self.pool.acquire() as c:
            await c.execute(
                "INSERT INTO abonnement (debut, montant) VALUES ($1, $2) ON CONFLICT (debut) DO UPDATE SET montant = EXCLUDED.montant",
                debut, montant,
            )

    async def supprimer_abonnement(self, debut: date) -> None:
        async with self.pool.acquire() as c:
            await c.execute("DELETE FROM abonnement WHERE debut = $1", debut)

    async def remplacer_contrat(self, prix: list[LignePrix], abonnements: list[tuple[date, float]], remplacer: bool) -> None:
        """Grille de prix et abonnements datés d'une offre du catalogue, en une transaction."""
        async with self.pool.acquire() as c, c.transaction():
            if remplacer:
                await c.execute("DELETE FROM grille_prix")
                await c.execute("DELETE FROM abonnement")
            await c.executemany(
                """
                INSERT INTO grille_prix (debut, couleur, tarif, prix) VALUES ($1, $2, $3, $4)
                ON CONFLICT (debut, couleur, tarif) DO UPDATE SET prix = EXCLUDED.prix
                """,
                [(l.debut, l.couleur, l.tarif, l.prix) for l in prix],
            )
            await c.executemany(
                "INSERT INTO abonnement (debut, montant) VALUES ($1, $2) ON CONFLICT (debut) DO UPDATE SET montant = EXCLUDED.montant",
                abonnements,
            )

    # ------------------------------------------------------------------ taux de taxes

    async def taux(self) -> list[Taux]:
        async with self.pool.acquire() as c:
            rows = await c.fetch("SELECT debut, accise, tva, tva_abonnement FROM taux_taxes ORDER BY debut")
        return [Taux(r["debut"], r["accise"], r["tva"], r["tva_abonnement"]) for r in rows]

    async def enregistrer_taux(self, t: Taux) -> None:
        async with self.pool.acquire() as c:
            await c.execute(
                """
                INSERT INTO taux_taxes (debut, accise, tva, tva_abonnement) VALUES ($1, $2, $3, $4)
                ON CONFLICT (debut) DO UPDATE SET accise = EXCLUDED.accise, tva = EXCLUDED.tva,
                                                  tva_abonnement = EXCLUDED.tva_abonnement
                """,
                t.debut, t.accise, t.tva, t.tva_abonnement,
            )

    async def supprimer_taux(self, debut: date) -> None:
        async with self.pool.acquire() as c:
            await c.execute("DELETE FROM taux_taxes WHERE debut = $1", debut)

    # ------------------------------------------------------------------ état

    async def lire_etat(self, cle: str, defaut: Any = None) -> Any:
        async with self.pool.acquire() as c:
            v = await c.fetchval("SELECT valeur FROM etat WHERE cle = $1", cle)
        return defaut if v is None else v

    async def ecrire_etat(self, cle: str, valeur: Any) -> None:
        async with self.pool.acquire() as c:
            await c.execute(
                "INSERT INTO etat (cle, valeur) VALUES ($1, $2) ON CONFLICT (cle) DO UPDATE SET valeur = EXCLUDED.valeur, maj = now()",
                cle, valeur,
            )

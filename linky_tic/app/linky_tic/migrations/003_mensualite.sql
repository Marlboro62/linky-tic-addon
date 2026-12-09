-- 0.3.0 : mensualité prélevée par le fournisseur et abonnement mensuel TTC, datés (premier mois concerné)
CREATE TABLE mensualite (
    debut       date             PRIMARY KEY,
    mensualite  double precision NOT NULL CHECK (mensualite >= 0),
    abonnement  double precision NOT NULL DEFAULT 0 CHECK (abonnement >= 0)
);

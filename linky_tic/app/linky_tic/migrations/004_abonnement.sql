-- 0.4.0 : abonnement mensuel TTC daté, rempli à partir de l'offre choisie dans le catalogue
CREATE TABLE abonnement (
    debut    date             PRIMARY KEY,
    montant  double precision NOT NULL CHECK (montant >= 0)
);

-- 0.4.0-beta11 : taux de taxes datés pour le détail estimé de la facture.
-- Valeurs par défaut : grilles tarifaires EDF applicables au 15 septembre 2026 (accise 3,062 c€/kWh HT, TVA 20 %).
CREATE TABLE taux_taxes (
    debut           date             PRIMARY KEY,
    accise          double precision NOT NULL CHECK (accise >= 0),      -- c€/kWh HT
    tva             double precision NOT NULL CHECK (tva >= 0),         -- % sur la consommation
    tva_abonnement  double precision NOT NULL CHECK (tva_abonnement >= 0)
);
INSERT INTO taux_taxes (debut, accise, tva, tva_abonnement) VALUES ('2026-08-01', 3.062, 20, 20);

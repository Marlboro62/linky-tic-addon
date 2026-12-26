-- Totaux journaliers venus de MyElectricalData (kWh, sans heure ni tarif) : ils ne servent qu'aux jours sans mesure
CREATE TABLE conso_journaliere (
    jour  date             PRIMARY KEY,
    kwh   double precision NOT NULL CHECK (kwh > 0),
    maj   timestamptz      NOT NULL DEFAULT now()
);

-- Origine du total d'un jour : NULL = calculé d'après les relevés, « med » = total journalier importé
ALTER TABLE jour ADD COLUMN source_total text;

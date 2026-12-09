-- Linky TIC : schéma initial. Aucune table n'est jamais purgée.

-- Relevés numériques bruts, par grandeur (easf01 … easf06, east, eait, smaxsn, smaxsn_1, ccasn)
CREATE TABLE releve (
    grandeur  text             NOT NULL,
    instant   timestamptz      NOT NULL,
    valeur    double precision NOT NULL,
    source    text             NOT NULL,  -- temps_reel, historique, statistiques
    PRIMARY KEY (grandeur, instant)
);

-- Relevés textuels bruts (ltarf, stge, ngtf)
CREATE TABLE releve_texte (
    grandeur  text        NOT NULL,
    instant   timestamptz NOT NULL,
    valeur    text        NOT NULL,
    source    text        NOT NULL,
    PRIMARY KEY (grandeur, instant)
);

-- Couleur de chaque jour Tempo (de 6 h à 6 h)
CREATE TABLE couleur_tempo (
    jour     date        PRIMARY KEY,
    couleur  text        NOT NULL CHECK (couleur IN ('BLEU', 'BLANC', 'ROUGE')),
    source   text        NOT NULL,  -- stge, ltarf, index
    maj      timestamptz NOT NULL DEFAULT now()
);

-- Jours (minuit à minuit, heure de Paris)
CREATE TABLE jour (
    jour            date PRIMARY KEY,
    total_kwh       double precision,
    hc_kwh          double precision,
    hp_kwh          double precision,
    detail          jsonb,  -- {"BLEU": {"HC": 3.2, "HP": 8.1}, …}
    cout            double precision,
    cout_hc         double precision,
    cout_hp         double precision,
    couleur         text,
    source_couleur  text,
    pmax_va         double precision,
    pmax_heure      timestamptz,
    pmax_depasse    boolean,
    complet         boolean NOT NULL DEFAULT false,
    maj             timestamptz NOT NULL DEFAULT now()
);

-- Consommation horaire par couleur et tarif (statistiques du tableau de bord Énergie)
CREATE TABLE conso_horaire (
    debut    timestamptz      NOT NULL,
    couleur  text             NOT NULL,
    tarif    text             NOT NULL,
    kwh      double precision NOT NULL,
    cout     double precision,
    PRIMARY KEY (debut, couleur, tarif)
);

-- Courbe de charge par demi-heure
CREATE TABLE courbe_30min (
    debut    timestamptz PRIMARY KEY,
    kwh      double precision,  -- d'après les index
    w_ccasn  double precision,  -- courbe de charge du Linky (W moyens)
    tarif    text NOT NULL,
    couleur  text,
    cout     double precision
);

-- Grille de prix Tempo datée (€/kWh TTC)
CREATE TABLE grille_prix (
    debut    date             NOT NULL,
    couleur  text             NOT NULL CHECK (couleur IN ('BLEU', 'BLANC', 'ROUGE')),
    tarif    text             NOT NULL CHECK (tarif IN ('HC', 'HP')),
    prix     double precision NOT NULL CHECK (prix >= 0),
    PRIMARY KEY (debut, couleur, tarif)
);

-- Paramètres internes (import initial, dernière statistique exportée…)
CREATE TABLE etat (
    cle     text PRIMARY KEY,
    valeur  jsonb NOT NULL,
    maj     timestamptz NOT NULL DEFAULT now()
);

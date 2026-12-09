-- 0.4.0-beta14 : taux de taxes historiques, pour les coûts d'avant août 2026 (import EDF) et la saisie des prix HT
-- d'une facture. Accise sur l'électricité des ménages (≤ 36 kVA), en c€/kWh HT ; la TVA de l'abonnement est passée
-- de 5,5 % à 20 % le 1er août 2025. Les trois dernières lignes sont celles d'une facture EDF Tempo d'octobre 2026.
INSERT INTO taux_taxes (debut, accise, tva, tva_abonnement) VALUES
    ('2022-02-01', 0.100, 20, 5.5),
    ('2024-02-01', 2.100, 20, 5.5),
    ('2025-02-01', 3.370, 20, 5.5),
    ('2025-08-01', 2.998, 20, 20),
    ('2026-02-01', 3.085, 20, 20)
ON CONFLICT (debut) DO NOTHING;

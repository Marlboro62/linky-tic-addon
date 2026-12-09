-- 0.1.1 : la puissance max vient de SMAXSN (SMAXSN-1 du ZLinky peut rester figé plusieurs jours).
-- Les valeurs calculées en 0.1.0 sont effacées, et l'import complet est relancé au démarrage :
-- tous les jours sont recalculés (les relevés déjà en base sont conservés, rien n'est dupliqué).
UPDATE jour SET pmax_va = NULL, pmax_heure = NULL, pmax_depasse = NULL;
DELETE FROM etat WHERE cle = 'import_initial';

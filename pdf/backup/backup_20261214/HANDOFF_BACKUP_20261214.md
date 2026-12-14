# HANDOFF BACKUP ZETA (14/12/2026)

## État

- **Calculs sur PC3 :** oui depuis 19 h 17 (2241 fichiers, 8,69 Go).
- **Test de restauration :** 10/10 identiques (`sha256`), dont 4 fichiers de calculs.
- **S9 (O11) :** « sauvegarde sur PC3 vérifiée » est vrai **sur échantillon** ; la comparaison complète du contenu reste à faire. La décision de lever le prérequis appartient à SECURITE ZETA.

## Modifié

- PC1 `scripts/zeta_backup_now.sh` (ancien : `.bak-20261214` ; le `.nouveau` est identique au script en place).
- PC3 `~/bin/zeta_proton.sh` : `calculs/` exclu de ProtonDrive (ancien : `.bak-20261214`).

## À faire le 15/12

1. Vérifier les passages de 01 h 50 et 02 h 00 (`zeta-backup-status`, journaux).
2. Comparaison complète `rsync -anc`, de préférence à la maison.

## En attente d'accord

- **Commit :** `zeta_backup_now.sh`, `zeta_backup_status.py`, `zeta_script.py`, `pdf/backup/backup_20261214/`. Rien n'est commité.
- Suppression de `zeta_backup_now.sh.nouveau`.

## Points ouverts

- `check_proton.sh` utilise encore l'ancien `rclone`.
- VAULT, `/mnt/data`, `~/.ssh`, `~/.config/zeta-secrets` : pas de sauvegarde dans les scripts lus.
- `rclone` 32 bits plante encore par moments.

Détails : `RAPPORT_VERIF_PC1_PC3_20261214.md`.

*Mis à jour le 2026-12-14*

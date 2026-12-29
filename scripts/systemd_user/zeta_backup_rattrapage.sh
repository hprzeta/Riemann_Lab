#!/bin/bash
# zeta_backup_rattrapage.sh — lance zeta_backup_now.sh pc3, avec attente de PC3 (appelé par le timer utilisateur).
# Pourquoi : le cron de 01:50 est manqué quand PC1 est éteint la nuit ; le timer (Persistent=true) rattrape au 1er démarrage.
# Sortie : même format que le cron (ajoutée à ~/rsync_cron.log), donc zeta-backup-status continue de lire ce journal.
# Codes de sortie : 0 = copie faite OU déjà en cours (le cron ou un autre lancement tient le verrou) ; 1 = PC3 injoignable ou copie en erreur.
SSH="ssh -i $HOME/.ssh/id_acer -o BatchMode=yes -o ConnectTimeout=10"      # mêmes options que zeta_backup_now.sh
CIBLE="pjexosql@zeta-backup"                                                  # même cible que zeta_backup_now.sh
MAX_ESSAIS=10                                                                 # 10 essais x 60 s = 10 min d'attente au plus
echo "=== $(date -Iseconds) RATTRAPAGE : début (timer utilisateur) ==="
for i in $(seq 1 "$MAX_ESSAIS"); do                                           # attend que PC3 réponde en SSH
  if $SSH "$CIBLE" true 2>/dev/null; then ok=1; break; fi                     # PC3 répond : on sort de la boucle
  echo "=== $(date -Iseconds) RATTRAPAGE : PC3 ne répond pas (essai $i/$MAX_ESSAIS) ==="
  sleep 60                                                                    # pause avant le prochain essai
done
if [ -z "$ok" ]; then                                                         # PC3 toujours injoignable
  echo "=== $(date -Iseconds) RATTRAPAGE : PC3 injoignable, abandon (rc=1) ==="
  exit 1                                                                      # le service sera relancé par Restart=on-failure
fi
"$HOME/projet_zeta/scripts/zeta_backup_now.sh" pc3                            # la copie elle-même (verrou flock inclus)
rc=$?                                                                         # code de retour de la copie
if [ "$rc" -eq 3 ]; then                                                      # 3 = « sauvegarde déjà en cours » (cron ou autre)
  echo "=== $(date -Iseconds) RATTRAPAGE : copie déjà en cours ailleurs, rien à faire ==="
  exit 0                                                                      # pas une erreur
fi
echo "=== $(date -Iseconds) RATTRAPAGE : fin (rc=$rc) ==="
exit "$rc"                                                                    # 0 = tout OK, 1 = au moins un dossier en erreur

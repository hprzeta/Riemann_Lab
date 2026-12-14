#!/bin/bash
# Usage : zeta_backup_now.sh [pc3|proton|tout]
cible=${1:-tout}
case $cible in pc3|proton|tout) ;; *) echo "usage : $0 [pc3|proton|tout]"; exit 2;; esac
exec 9>"$HOME/.zeta_backup_now.lock"
flock -n 9 || { echo "sauvegarde déjà en cours"; exit 3; }
SSH="ssh -i $HOME/.ssh/id_acer -o BatchMode=yes -o ConnectTimeout=10"
bilan=0
if [ "$cible" != proton ]; then
  for p in logs:logs Riemann_Lab.wiki:wiki pdf:pdf calculs:calculs src/calculs/optimisation/calculs:calculs/optimisation; do
    n=${p#*:}
    echo "=== $(date -Iseconds) START $n ==="
    rsync -aq --partial --timeout=120 -e "$SSH" "$HOME/projet_zeta/${p%:*}/" "pjexosql@zeta-backup:backup/$n/"
    r=$?
    echo "=== $(date -Iseconds) END $n (rc=$r) ==="
    [ $r -eq 0 ] || bilan=1
  done
fi
if [ "$cible" != pc3 ]; then
  echo "=== $(date -Iseconds) START proton ==="
  $SSH pjexosql@zeta-backup /home/pjexosql/bin/zeta_proton.sh
  r=$?
  echo "=== $(date -Iseconds) END proton (rc=$r) ==="
  [ $r -eq 0 ] || bilan=1
fi
exit $bilan

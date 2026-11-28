#!/usr/bin/env bash
# zeta_cle_installer.sh : range la clé API Anthropic dans un fichier privé, lu seulement par le traducteur.
# - dossier ~/.config/zeta-secrets (droits 700), fichier anthropic.env (droits 600), propriétaire : toi ;
# - ce dossier n'est référencé par AUCUN script de sauvegarde (voir zeta_backup_horsgit.sh, jeu 7 = ~/.config/zeta) ;
# - la clé est saisie sans écho ; elle n'est jamais affichée, jamais passée en argument de commande ;
# - à lancer dans un terminal NORMAL (pas dans Claude Code).
set -euo pipefail
umask 077                                              # tout fichier créé ici : lisible par toi seul

DIR="$HOME/.config/zeta-secrets"                       # dossier privé, voisin de ~/.config/zeta
FIC="$DIR/anthropic.env"                               # une seule ligne : ANTHROPIC_API_KEY=...

mkdir -p "$DIR"                                        # crée le dossier s'il manque
chmod 700 "$DIR"                                       # accès réservé au propriétaire

if [ -e "$FIC" ]; then                                 # une clé existe déjà : demander avant de remplacer
  read -rp "Une clé est déjà enregistrée. La remplacer ? [o/N] " rep
  [ "$rep" = "o" ] || { echo "Rien changé."; exit 0; }
  cp -p "$FIC" "$FIC.bak-$(date +%Y%m%d-%H%M%S)"       # ancienne clé gardée (mêmes droits 600)
fi

read -rsp "Colle la clé API (rien ne s'affiche), puis Entrée : " cle   # saisie invisible
echo

case "$cle" in                                         # contrôle du format sans jamais l'afficher
  sk-ant-*) ;;
  *) echo "Format inattendu (une clé commence par sk-ant-) : rien n'a été écrit." >&2; exit 1 ;;
esac
[[ "$cle" =~ ^[A-Za-z0-9_-]+$ ]] || { echo "Caractères inattendus dans la clé : rien n'a été écrit." >&2; exit 1; }

printf 'ANTHROPIC_API_KEY=%s\n' "$cle" > "$FIC.tmp"    # écriture dans un fichier temporaire (printf = commande interne)
chmod 600 "$FIC.tmp"                                   # droits avant le renommage
mv -f "$FIC.tmp" "$FIC"                                # remplacement atomique
unset cle                                              # la clé quitte la mémoire du script

echo "Clé enregistrée : $FIC"
echo "Droits : $(stat -c '%a %U' "$FIC") (attendu : 600 $USER) ; $(wc -c < "$FIC") octets."
echo "Lance maintenant : zeta-traducteur"

#!/usr/bin/env bash
# installer_alias_tools_zeta.sh : installe (ou met à jour) le bloc d'alias TOOLS ZETA dans ~/.bashrc.
# - idempotent : le bloc est repéré par deux lignes-marqueurs ; relancer ne le duplique pas ;
# - sauvegarde ~/.bashrc.bak-AAAAMMJJ-HHMMSS avant toute modification ;
# - validation `bash -n` du résultat avant de l'écrire ;
# - option --dry-run : affiche la différence sans rien modifier.
# La clé API n'est écrite nulle part : elle est demandée (saisie invisible) au lancement.
set -euo pipefail

BASHRC="${BASHRC:-$HOME/.bashrc}"
DEBUT="# >>> zeta-tools (TOOLS ZETA) >>>"
FIN="# <<< zeta-tools (TOOLS ZETA) <<<"
DRY=0
[ "${1:-}" = "--dry-run" ] && DRY=1

BLOC=$(cat <<'EOF'
# >>> zeta-tools (TOOLS ZETA) >>>
# zeta-traducteur : lance le traducteur de vidéo EN -> FR (http://127.0.0.1:5000).
# La clé API est demandée (saisie invisible) si elle n'est pas déjà dans ce terminal ;
# elle n'est passée qu'au serveur lancé, pas conservée dans le terminal.
zeta-traducteur() {
  local dossier="$HOME/traducteur_video"
  local cle="${ANTHROPIC_API_KEY:-}"
  [ -x "$dossier/venv/bin/python" ] || { echo "Introuvable : $dossier/venv/bin/python" >&2; return 1; }
  if [ -z "$cle" ]; then
    read -rsp "Clé API (invisible, Entrée pour valider) : " cle
    echo
  fi
  [ -n "$cle" ] || { echo "Clé vide : arrêt." >&2; return 1; }
  ( cd "$dossier" && ANTHROPIC_API_KEY="$cle" ./venv/bin/python app.py )
}
# zeta-tools : va dans le dossier des scripts TOOLS ZETA du dépôt.
alias zeta-tools='cd "$HOME/projet_zeta/scripts/tools"'
# <<< zeta-tools (TOOLS ZETA) <<<
EOF
)

[ -f "$BASHRC" ] || : > "$BASHRC"

# Bloc actuellement installé (vide si absent)
ACTUEL=$(awk -v d="$DEBUT" -v f="$FIN" '$0==d{p=1} p{print} $0==f{p=0}' "$BASHRC")
if [ "$ACTUEL" = "$BLOC" ]; then
  echo "Déjà à jour : rien à faire."
  exit 0
fi

TMP=$(mktemp)
trap 'rm -f "$TMP"' EXIT
# Fichier sans l'ancien bloc, puis le nouveau bloc ajouté à la fin
awk -v d="$DEBUT" -v f="$FIN" '$0==d{skip=1;next} $0==f{skip=0;next} !skip' "$BASHRC" > "$TMP"
printf '\n%s\n' "$BLOC" >> "$TMP"

bash -n "$TMP" || { echo "ERREUR : syntaxe invalide, ~/.bashrc non modifié." >&2; exit 1; }

if [ "$DRY" -eq 1 ]; then
  echo "== Simulation (rien n'est modifié) =="
  diff -u "$BASHRC" "$TMP" || true
  exit 0
fi

SAUVEGARDE="$BASHRC.bak-$(date +%Y%m%d-%H%M%S)"
cp -p "$BASHRC" "$SAUVEGARDE"
cat "$TMP" > "$BASHRC"
echo "Fait. Sauvegarde : $SAUVEGARDE"
echo "Ouvre un nouveau terminal, ou tape : source ~/.bashrc"
echo "Retour en arrière : cp -p \"$SAUVEGARDE\" \"$BASHRC\""

#!/usr/bin/env bash
# installer_alias_tools_zeta.sh : installe (ou met à jour) le bloc d'alias TOOLS ZETA dans ~/.bashrc.
# - idempotent : le bloc est repéré par deux lignes-marqueurs ; relancer ne le duplique pas ;
# - sauvegarde ~/.bashrc.bak-AAAAMMJJ-HHMMSS avant toute modification ;
# - validation `bash -n` du résultat avant de l'écrire ;
# - option --dry-run : affiche la différence sans rien modifier.
# La clé API n'est jamais écrite dans ~/.bashrc : elle vit dans ~/.config/zeta-secrets/anthropic.env (600).
set -euo pipefail

BASHRC="${BASHRC:-$HOME/.bashrc}"
DEBUT="# >>> zeta-tools (TOOLS ZETA) >>>"
FIN="# <<< zeta-tools (TOOLS ZETA) <<<"
DRY=0
[ "${1:-}" = "--dry-run" ] && DRY=1

BLOC=$(cat <<'EOF'
# >>> zeta-tools (TOOLS ZETA) >>>
# zeta-traducteur : lance le traducteur de vidéo EN -> FR et ouvre la page dans le navigateur.
# La clé API est lue dans ~/.config/zeta-secrets/anthropic.env (droits 600, créé par zeta-cle-installer) ;
# elle n'est jamais affichée ni écrite ailleurs, et seul le serveur lancé la reçoit.
zeta-traducteur() {
  local dossier="$HOME/traducteur_video"
  local fic="$HOME/.config/zeta-secrets/anthropic.env"
  local url="http://127.0.0.1:5000"
  [ -x "$dossier/venv/bin/python" ] || { echo "Introuvable : $dossier/venv/bin/python" >&2; return 1; }
  if ss -ltn 2>/dev/null | grep -q '127.0.0.1:5000'; then       # serveur déjà en marche : on ouvre seulement la page
    echo "Serveur déjà actif sur $url : ouverture de la page."
    xdg-open "$url" >/dev/null 2>&1 &
    return 0
  fi
  [ -r "$fic" ] || { echo "Clé absente : lance d'abord  zeta-cle-installer" >&2; return 1; }
  [ "$(stat -c %a "$fic")" = "600" ] || { echo "Droits de $fic différents de 600 : arrêt." >&2; return 1; }
  (
    local ligne
    IFS= read -r ligne < "$fic"                                 # lecture de la ligne, sans exécuter le fichier
    export ANTHROPIC_API_KEY="${ligne#ANTHROPIC_API_KEY=}"      # la clé n'existe que dans ce sous-shell
    [ -n "$ANTHROPIC_API_KEY" ] || { echo "Fichier de clé vide : arrêt." >&2; exit 1; }
    cd "$dossier" || exit 1
    ./venv/bin/python app.py &                                  # serveur en arrière-plan du sous-shell
    local pid=$!
    trap 'kill "$pid" 2>/dev/null' EXIT INT TERM                # Ctrl+C arrête aussi le serveur
    for _ in $(seq 1 40); do                                    # attend jusqu'à 20 s que le port réponde
      ss -ltn 2>/dev/null | grep -q '127.0.0.1:5000' && break
      sleep 0.5
    done
    xdg-open "$url" >/dev/null 2>&1 &                           # ouvre le navigateur par défaut (Chrome)
    wait "$pid"
  )
}
# zeta-cle-installer : range la clé API dans le fichier privé (saisie invisible, droits 600).
alias zeta-cle-installer='bash "$HOME/projet_zeta/scripts/tools/zeta_cle_installer.sh"'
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

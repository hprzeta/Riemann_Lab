#!/bin/bash
# wg_auto.sh — monte/démonte wg0 selon la localisation de PC1
# 🏠 Maison (PC4 joignable direct LAN) → wg0 DOWN | 🧳 Déplacement → wg0 UP
# Auteur : hprzeta — Projet Riemann_Lab
# Usage : wg_auto.sh [--quiet]

LOG="$HOME/projet_zeta/logs/wg_auto.log"
# Adresses du cluster : fichier LOCAL hors git (jamais d'IP en dur dans le dépôt)
HOTES="$HOME/.config/zeta/cluster_hosts.env"
if [ ! -r "$HOTES" ]; then                   # absent : on ne touche PAS au tunnel
    echo "$(date '+%F %T') | wg_auto | fichier d'adresses absent : $HOTES" >> "$LOG"
    exit 1
fi
. "$HOTES"                                   # définit ZETA_PC4 et ZETA_BASTION
PC4_LAN="$ZETA_PC4"

# ── Anti-boucle (29/11/2026) ─────────────────────────────────────────────────
# wg-quick up/down déclenche lui-même un événement réseau, donc un nouveau passage du
# script : sans garde, « tunnel mort → relance → événement → tunnel mort… » tournait
# toutes les ~9 s (292 cycles en 45 min le 29/11).
# 1. Verrou : un seul passage à la fois (les événements créés par la relance sont ignorés).
# 2. Délai : pas de nouvelle relance avant DELAI_REPARATION secondes ; après 3 échecs de
#    suite, le délai passe à DELAI_LONG (la cause est alors presque sûrement côté PC4/box).
ETAT_DIR="/run/user/$(id -u)"; [ -d "$ETAT_DIR" ] && [ -w "$ETAT_DIR" ] || ETAT_DIR="/tmp"
exec 9>"$ETAT_DIR/wg_auto.lock"
flock -n 9 || exit 0                         # un passage est déjà en cours : on sort sans rien faire
ETAT="$ETAT_DIR/wg_auto.etat"                # contenu : « <epoch dernière relance> <échecs de suite> »
DELAI_REPARATION=180
DELAI_LONG=900
SEUIL_ECHECS=3
lire_etat() { read -r DERNIERE ECHECS < "$ETAT" 2>/dev/null; DERNIERE=${DERNIERE:-0}; ECHECS=${ECHECS:-0}; }
ecrire_etat() { echo "$1 $2" > "$ETAT"; }    # $1 = epoch, $2 = nombre d'échecs de suite
reparation_permise() {                       # 0 = oui ; 1 = trop tôt (journal discret, pas de notification)
    lire_etat
    local delai=$DELAI_REPARATION
    [ "$ECHECS" -ge "$SEUIL_ECHECS" ] && delai=$DELAI_LONG
    local ecoule=$(( $(date +%s) - DERNIERE ))
    if [ "$ecoule" -lt "$delai" ]; then
        echo "$(date '+%F %T') | (silencieux) relance déjà tentée il y a ${ecoule}s (délai ${delai}s) — cycle ignoré" >> "$LOG"
        return 1
    fi
    return 0
}

notifier() {  # $1 = titre, $2 = message, $3 = icône
    echo "$1 — $2"
    echo "$(date '+%F %T') | $1 | $2" >> "$LOG"
    command -v notify-send > /dev/null && \
        DISPLAY=:0 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u riemann)/bus \
        notify-send -i "$3" "$1" "$2" 2>/dev/null
}

# Ping en forçant l'interface physique (jamais wg0, sinon test faussé)
IFACE=$(ip route | awk '/default/ {print $5; exit}' | grep -v wg0)
[ -z "$IFACE" ] && IFACE=$(ip -o link | awk -F': ' '!/lo|wg/ {print $2; exit}')

# IPv6 globale disponible ? (exclut fe80:: lien-local)
# Sans elle, l'endpoint DuckDNS (IPv6 seul) est injoignable par construction —
# ce n'est pas une panne du tunnel, inutile de tenter/réparer/notifier.
a_ipv6_globale() {
    ip -6 addr show scope global 2>/dev/null | grep -q inet6
}

if ping -c 1 -W 1 -I "$IFACE" "$PC4_LAN" > /dev/null 2>&1; then
    # ═══ MAISON ═══
    if sudo wg show wg0 > /dev/null 2>&1; then
        sudo wg-quick down wg0
        ecrire_etat 0 0                      # retour à la maison : on repart de zéro
        notifier "🏠 MAISON — WireGuard DÉSACTIVÉ" "LAN direct (PC4 joignable). Cluster accessible en 192.168.1.x" "network-wired"
    else
        [ "$1" != "--quiet" ] && notifier "🏠 MAISON — WireGuard déjà désactivé" "LAN direct, rien à faire" "network-wired"
    fi
else
    # ═══ DÉPLACEMENT ═══
    if ! a_ipv6_globale; then
        # Pas d'IPv6 globale (VPN tiers actif, opérateur, etc.) : on attend le
        # prochain event réseau en silence — pas de wg-quick, pas de notify-send.
        echo "$(date '+%F %T') | (silencieux) pas d'IPv6 globale — cycle ignoré" >> "$LOG"
        exit 0
    fi

    if ! sudo wg show wg0 > /dev/null 2>&1; then
        reparation_permise || exit 0
        ecrire_etat "$(date +%s)" "$ECHECS"  # on date la tentative AVANT le montage (il crée un événement)
        sudo wg-quick up wg0
        sleep 2
        if ping -c 1 -W 3 "$ZETA_BASTION" > /dev/null 2>&1; then
            ecrire_etat 0 0
            notifier "🧳 DÉPLACEMENT — WireGuard ACTIVÉ" "Tunnel OK, cluster accessible via le bastion" "network-vpn"
        else
            ecrire_etat "$(date +%s)" $((ECHECS + 1))
            notifier "⚠️ DÉPLACEMENT — WireGuard activé mais tunnel NE RÉPOND PAS" "PC1 a une IPv6 et wg0 est monté : cause probable côté PC4 ou box (règle IPv6, wg0 de PC4). Voir la fiche PC4 du 29/11." "dialog-warning"
        fi
    else
        # wg0 existe — mais est-il VIVANT ? On teste le handshake, pas juste la présence.
        if ping -c 1 -W 3 "$ZETA_BASTION" > /dev/null 2>&1; then
            ecrire_etat 0 0
            [ "$1" != "--quiet" ] && notifier "🧳 DÉPLACEMENT — WireGuard OK" "Tunnel vivant (le bastion répond)" "network-vpn"
        else
            reparation_permise || exit 0
            ecrire_etat "$(date +%s)" "$ECHECS"      # date AVANT la relance (elle crée un événement)
            notifier "🧳 DÉPLACEMENT — tunnel MORT, réparation" "wg0 présent sans réponse du bastion — relance (essai $((ECHECS + 1)))" "dialog-warning"
            sudo wg-quick down wg0 2>/dev/null
            sudo wg-quick up wg0
            sleep 2
            if ping -c 1 -W 3 "$ZETA_BASTION" > /dev/null 2>&1; then
                ecrire_etat 0 0
                notifier "🧳 DÉPLACEMENT — WireGuard RÉPARÉ" "Tunnel rétabli, cluster via le bastion" "network-vpn"
            else
                ecrire_etat "$(date +%s)" $((ECHECS + 1))
                notifier "⚠️ DÉPLACEMENT — échec réparation" "Relancer ne suffit pas : cause probable côté PC4 ou box (règle IPv6, wg0 de PC4). Voir la fiche PC4 du 29/11. Prochain essai dans $(( ECHECS + 1 >= SEUIL_ECHECS ? DELAI_LONG : DELAI_REPARATION ))s." "dialog-warning"
            fi
        fi
    fi
fi

exit 0

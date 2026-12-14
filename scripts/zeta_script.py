#!/usr/bin/env python3
# ==============================================================================
# zeta_script.py — menu des alias de ~/.bashrc (alias : zeta-script)
# Liste les alias « zeta » (zeta, zeta-*) RÉELLEMENT présents dans ~/.bashrc, avec un libellé d'une phrase,
# puis les FONCTIONS du monitoring (monitoring/zeta_monitoring_alias.sh, chargé par ~/.bashrc).
# Aucune écriture : lecture de ~/.bashrc et du fichier monitoring ; rien n'est lancé sans confirmation.
# Doc monitoring : monitoring/README.md (procédure avant / pendant / après un run) et Monitoring-Runs.md.
# Usage : zeta-script            (menu)  |  zeta-script --liste  (liste seule)
# Limite : un alias qui fait « cd » ou « source » n'agit que dans le sous-shell
#          lancé ici ; pour qu'il agisse sur votre terminal, tapez-le directement.
# ==============================================================================
import os
import re
import shlex
import subprocess
import sys

BASHRC = os.path.expanduser("~/.bashrc")  # fichier lu en lecture seule
# Fonctions bash du monitoring (ce ne sont pas des « alias » : lues séparément, source chargé par ~/.bashrc)
MONITORING_SH = os.path.expanduser("~/projet_zeta/monitoring/zeta_monitoring_alias.sh")
# Fonctions et alias des couleurs de terminal par machine (chargé par ~/.bashrc, ligne « source ~/zeta_colors.sh »)
COLORS_SH = os.path.expanduser("~/zeta_colors.sh")

# Libellé d'une phrase par alias (un alias absent d'ici est listé « (pas de libellé) »)
LIBELLES = {
    "ll": "Liste détaillée du dossier, fichiers cachés inclus.",
    "la": "Liste des fichiers, cachés inclus.",
    "l": "Liste compacte en colonnes.",
    "alert": "Notification bureau à la fin d'une longue commande.",
    "zeta-proj": "Aller dans le dossier du projet.",
    "zeta": "Aller dans le projet et activer l'environnement Python.",
    "zeta-docs": "Aller dans le dossier docs.",
    "zeta-data": "Aller dans le dossier de données /mnt/data.",
    "zeta-logs": "Suivre en direct le journal du projet.",
    "zeta-monitor": "Moniteur texte du cluster.",
    "zeta-webmonitor": "Moniteur web du cluster.",
    "zeta-notebook": "Lancer Jupyter Notebook.",
    "zeta-jupyter": "Lancer JupyterLab.",
    "zeta-spyder": "Lancer l'éditeur Spyder.",
    "zeta-code": "Ouvrir le projet dans VS Code.",
    "zeta-python": "Activer l'environnement Python dans src/calculs.",
    "zeta-tmux": "Ouvrir ou rejoindre la session tmux « zeta ».",
    "zeta-run": "Lancer un run de calcul de zéros (avec turbo).",
    "zeta-turbo-on": "Activer le mode turbo avant un calcul (sudo).",
    "zeta-turbo-off": "Désactiver le mode turbo après un calcul (sudo).",
    "zeta-wg-auto": "Gérer le tunnel WireGuard automatiquement (maison : coupé ; déplacement : monté).",
    "zeta-vpn-on": "Tunnel WireGuard : wg_auto décide (maison : coupé, déplacement : monté).",
    "zeta-vpn-off": "Couper le tunnel WireGuard wg0 (sudo ; sans erreur s'il est déjà coupé).",
    "zeta-cluster": "Ouvrir la vue tmux de tout le cluster.",
    "zeta-distribute": "Répartir un run sur plusieurs machines.",
    "zeta-progress-tmux": "Rejoindre la session tmux de progression.",
    "zeta-log": "Dernière ligne du journal du run réparti.",
    "zeta-pid": "Dire si un run réparti est actif.",
    "zeta-progress": "Afficher la progression du run en cours.",
    "zeta-backup-status": "État des sauvegardes.",
    "zeta-clone": "Menu de clonage et restauration du disque (sudo).",
    "zeta-temp": "Surveiller les températures du cluster.",
    "zeta-update": "Mettre à jour les machines du cluster.",
    "zeta-proton": "État de la sauvegarde vers Proton.",
    "zeta-ecran-off": "Désactiver le fond d'écran animé.",
    "zeta-ecran-on": "Réactiver le fond d'écran animé.",
    "zeta-inventaire": "Faire l'inventaire du cluster.",
    "zeta-rag": "Menu du RAG (base de connaissances locale).",
    "zeta-backup-horsgit": "Sauvegarder les fichiers hors dépôt git.",
    "zeta-backup-tout": "Sauvegarder maintenant : PC1 vers PC3, puis PC3 vers ProtonDrive.",
    "zeta-backup-pc3": "Sauvegarder maintenant : PC1 vers PC3 seulement.",
    "zeta-backup-proton": "Sauvegarder maintenant : PC3 vers ProtonDrive seulement.",
    "zeta-capture-conv": "Enregistrer la session du terminal (avant claude).",
    "zeta-convert-jsontomd": "Convertir une session Claude Code en Markdown masqué.",
    "zeta-export-claudeai": "Exporter l'état du projet masqué pour claude.ai.",
    "zeta-script": "Ce menu des alias.",
    # --- monitoring (fonctions bash, PC1) ---
    "zeta-mon-on": "Démarrer le logger 1 s (5 machines) et le détecteur de runs.",
    "zeta-mon-off": "Arrêter le logger et le détecteur de runs.",
    "zeta-mon-status": "Vérifier logger, dernière mesure, dernier run, watcher.",
    "zeta-run-hint": "AVANT un run : nommer le run (+ CSV de sortie).",
    "zeta-live": "Zéros par tranche en direct (fenêtre graphique).",
    "zeta-metrics": "T°/fréquence/load/RAM du cluster en direct (fenêtre).",
    "zeta-gue": "Histogramme des espacements vs GUE.",
    "zeta-report": "Régénérer le rapport d'un run (--lang en = définitif).",
    "zeta-index": "Régénérer Monitoring-Runs.md (liste des runs).",
    "zeta-runs": "Lister les derniers runs enregistrés.",
    "zeta-runs-suivre": "Suivre dans git les livrables de monitoring/runs (audit ; --ajouter pour indexer).",
    # --- couleurs de terminal par machine (~/zeta_colors.sh) ---
    "zeta-set-bg": "Changer le fond (et le texte) du terminal : couleurs #RRGGBB.",
    "zeta-reset-bg": "Remettre le fond et le texte par défaut du terminal.",
    "zeta-reset": "Alias de zeta-reset-bg (utile après le plantage d'une session).",
    "zeta-hp": "SSH vers PC2 (fond jaune), couleurs remises au retour.",
    "zeta-acer": "SSH vers PC3 (fond bleu clair), couleurs remises au retour.",
    "zeta-del": "SSH vers PC4 (fond noir), couleurs remises au retour.",
    "zeta-color-test": "Prévisualiser les 3 couleurs sans SSH.",
    "zeta-mon-exec": "Lancer une commande SOUS monitoring (rapport MD+PDF à la fin).",
    "zeta-mon-start": "Démarrer le suivi d'un run lancé à côté (--pid PID = clôture auto).",
    "zeta-mon-stop": "Clore le suivi d'un run (--code N = code retour).",
    "zeta-mon-fenetres": "Ouvrir les 3 fenêtres de graphiques rangées (sans run).",
    "zeta-mon-fermer": "Fermer les fenêtres de graphiques.",
    # --- ajouts du 01/12/2026 : observation d'un run, diagnostic, outils (alias de ~/.bashrc) ---
    "zeta-proc": "Échantillonner les processus d'un run (CSV dans ~/zeta_captures).",
    "zeta-proc-plot": "Graphique en direct des processus d'un run (fenêtre).",
    "zeta-log-graph": "6 graphiques PNG tirés du journal d'un run (lecture seule).",
    "zeta-log-live": "Fenêtre en direct du journal d'un run (à lancer avant le run).",
    "zeta-diag": "Tableau de bord de diagnostic local (navigateur, lecture seule).",
    "zeta-diag-stop": "Arrêter le serveur du tableau de diagnostic.",
    "zeta-cle-installer": "Ranger la clé API dans un fichier privé (terminal normal, pas Claude Code).",
    "zeta-tools": "Aller dans le dossier scripts/tools.",
    "zeta-scan-tel": "Copier les nouveaux fichiers d'un lot du téléphone (demande avant d'écrire).",  # 07/12/2026
}

# Alias à confirmer avec un avertissement renforcé (sudo, runs lourds, écritures disque)
SENSIBLES = {"zeta-scan-tel", "zeta-clone", "zeta-turbo-on", "zeta-turbo-off", "zeta-run",
             "zeta-distribute", "zeta-update", "zeta-backup-horsgit", "zeta-backup-tout", "zeta-backup-pc3", "zeta-backup-proton",
             "zeta-cle-installer", "zeta-diag-stop",
             "zeta-wg-auto", "zeta-vpn-on", "zeta-vpn-off"}   # tunnel WireGuard : sudo / modifie wg0   # (01/12/2026) clé API ; arrêt d'un processus

# Fonctions monitoring qui ouvrent une fenêtre graphique : à ne PAS lancer pendant un run (écran gelé déjà vu)
FENETRES = {"zeta-live", "zeta-metrics", "zeta-gue", "zeta-mon-fenetres",
            "zeta-proc-plot", "zeta-log-live"}   # (01/12/2026) fenêtres graphiques ajoutées
# Fonctions monitoring qui demandent des arguments (saisie proposée avant lancement)
AVEC_ARGS = {"zeta-set-bg": '"#RRGGBB" ["#RRGGBB"] (guillemets obligatoires)', "zeta-hp": "[commande ssh]", "zeta-acer": "[commande ssh]", "zeta-del": "[commande ssh]",
             "zeta-run-hint": "NOM [CSV|dossier]", "zeta-scan-tel": "[--dry-run] [N | CaptureLotN | ScreenLotN ...] (sans lot : choix)", "zeta-report": "[dossier_run] [--lang en]",
             "zeta-mon-exec": "--nom N --type test|prod [--csv X] -- commande", "zeta-mon-start": "--nom N --type test|prod [--pid PID]",
             "zeta-mon-stop": "--code N", "zeta-live": "[csv|dossier]", "zeta-metrics": "[minutes] [refresh_s]", "zeta-gue": "[csv]"}


def lire_alias():
    """Retourne la liste [(nom, commande)] des alias définis dans ~/.bashrc."""
    resultat = []  # accumulateur
    with open(BASHRC, encoding="utf-8") as f:  # lecture seule
        for ligne in f:  # parcours ligne à ligne
            m = re.match(r"^alias\s+([^=\s]+)=(.*)$", ligne.rstrip("\n"))  # « alias nom=... »
            if not m:
                continue  # ligne qui n'est pas un alias
            nom, brut = m.group(1), m.group(2)  # nom et valeur brute
            if nom != "zeta" and not nom.startswith("zeta-"):
                continue  # on ne garde que les alias zêta (pas ll, la, alert...)
            try:
                cmd = " ".join(shlex.split(brut))  # retire les guillemets du shell
            except ValueError:
                cmd = brut  # guillemets mal appariés : valeur brute
            resultat.append((nom, cmd))  # on garde dans l'ordre du fichier
    return resultat


def lire_fonctions_monitoring():
    """Retourne [(nom, commande)] des fonctions « zeta-*() » du fichier monitoring (lecture seule)."""
    resultat = []  # accumulateur
    try:
        with open(MONITORING_SH, encoding="utf-8") as f:  # fichier optionnel : absent = pas de monitoring
            for ligne in f:  # parcours ligne à ligne
                m = re.match(r"^(zeta-[A-Za-z0-9_-]+)\(\)\s*\{", ligne)  # « zeta-nom() { »
                if m:
                    resultat.append((m.group(1), m.group(1) + " (fonction bash, monitoring)"))
    except OSError:
        pass  # fichier absent : on n'ajoute rien
    return resultat


def lire_couleurs():
    """Retourne [(nom, commande)] des fonctions et alias zeta de ~/zeta_colors.sh (lecture seule)."""
    resultat = []  # accumulateur
    try:
        with open(COLORS_SH, encoding="utf-8") as f:  # fichier optionnel : absent = pas de couleurs
            for ligne in f:  # parcours ligne à ligne
                m = re.match(r"^(zeta[-_][A-Za-z0-9_-]+)\(\)\s*\{", ligne)  # « zeta-nom() { » ou « zeta_nom() { »
                if m:
                    resultat.append((m.group(1), m.group(1) + " (fonction bash, couleurs)"))
                    continue
                m = re.match(r"^alias\s+(zeta[-_][A-Za-z0-9_-]+)=", ligne)  # « alias zeta-reset=... »
                if m:
                    resultat.append((m.group(1), m.group(1) + " (alias, couleurs)"))
    except OSError:
        pass  # fichier absent : on n'ajoute rien
    return resultat


def afficher(alias):
    """Affiche le menu numéroté."""
    print("\n  N°  ALIAS                    LIBELLÉ")
    print("  " + "-" * 72)
    for i, (nom, _) in enumerate(alias, 1):  # numérotation à partir de 1
        marque = "⚠" if (nom in SENSIBLES or nom in FENETRES) else " "  # signale les alias sensibles
        lib = LIBELLES.get(nom, "(pas de libellé)")  # libellé ou valeur par défaut
        print(f"  {i:>2}{marque} {nom:<24} {lib}")
    print("\n  ⚠ = alias sensible (sudo, run lourd, écriture disque ou fenêtre graphique)")


def lancer(nom, cmd):
    """Montre la commande réelle, demande confirmation, puis lance l'alias."""
    print(f"\n  Alias    : {nom}\n  Commande : {cmd}")
    if nom in SENSIBLES:
        print("  ⚠ Alias sensible : relisez la commande avant de confirmer.")
    if nom in FENETRES:
        print("  ⚠ Ouvre une fenêtre graphique : ne PAS lancer pendant un run (pas de plein écran).")
    args = ""  # arguments facultatifs (fonctions monitoring seulement)
    if nom in AVEC_ARGS:
        args = input(f"  Arguments {AVEC_ARGS[nom]} (vide = aucun) : ").strip()
        shlex.split(args)  # lève ValueError si guillemets mal appariés, avant tout lancement
    rep = input("  Lancer ? [o/N] ").strip().lower()  # défaut = non
    if rep not in ("o", "oui"):
        print("  Annulé.")
        return
    # Shell interactif : charge ~/.bashrc, donc l'alias / la fonction est bien développé(e)
    subprocess.run(["bash", "-ic", f"{nom} {args}".strip()])


def main():
    alias = lire_alias()  # alias actuels du fichier
    noms = {n for n, _ in alias}  # évite un doublon si une fonction porte le nom d'un alias
    alias += [(n, c) for n, c in lire_fonctions_monitoring() if n not in noms]  # + fonctions monitoring
    noms = {n for n, _ in alias}  # mis à jour avant d'ajouter les couleurs
    alias += [(n, c) for n, c in lire_couleurs() if n not in noms]  # + couleurs de terminal
    if not alias:
        print("Aucun alias zeta trouvé dans ~/.bashrc")
        return 1
    afficher(alias)
    if "--liste" in sys.argv:  # mode liste seule : pas de menu
        return 0
    while True:  # boucle du menu
        choix = input("\n  Numéro (ou q pour quitter) : ").strip().lower()
        if choix in ("q", "quit", "exit", ""):
            return 0  # sortie propre
        if not choix.isdigit() or not 1 <= int(choix) <= len(alias):
            print("  Numéro invalide.")
            continue
        nom, cmd = alias[int(choix) - 1]  # alias choisi
        lancer(nom, cmd)


if __name__ == "__main__":
    sys.exit(main())

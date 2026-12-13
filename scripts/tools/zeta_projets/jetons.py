"""Comptage des jetons de Claude Code et rattachement des sessions aux projets.

Ne lit que : horodatage, modèle, identifiant du message, usage, et pour les outils d'écriture
le nom de l'outil et le chemin du fichier. Jamais le texte ni le contenu écrit. Les chemins restent ici.
"""
import json                                                   # une ligne = un objet JSON
import os                                                     # parcours et taille des fichiers
from datetime import date, datetime, timedelta                # jours locaux
from pathlib import Path                                      # chemins

CHAMPS = (("entree", "input_tokens"), ("sortie", "output_tokens"),            # nom affiché, nom dans le journal
          ("ecriture", "cache_creation_input_tokens"), ("lecture", "cache_read_input_tokens"))
NB_JOURS = 7
OUTILS_ECRITURE = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
IGNORES = "RAPPORT_SESSION_"                                  # imposés par un hook à toute session : aucun indice
SANS_PROJET = "non attribué"
GROUPES = {"MULTISUJETS"}                                     # choix manuel seulement, hors tableau des projets
CACHE = {}                                                    # chemin -> (mtime, taille, messages, écritures)


def lire_fichier(chemin):
    """(messages, écritures) d'un journal.

    messages : liste (identifiant, horodatage, modèle, 4 compteurs).
    écritures : {identifiant de l'appel d'outil: chemin écrit}, relevées sur TOUTES les lignes.
    """
    etat = os.stat(chemin)
    garde = CACHE.get(chemin)
    if garde and garde[:2] == (etat.st_mtime_ns, etat.st_size):   # fichier inchangé : pas de relecture
        return garde[2], garde[3]
    messages, ecritures = [], {}
    with open(chemin, encoding="utf-8", errors="replace") as flux:
        for ligne in flux:
            if '"usage"' not in ligne and '"tool_use"' not in ligne:   # tri rapide avant de décoder
                continue
            try:
                objet = json.loads(ligne)
                m = objet["message"]
                blocs = m.get("content")
            except (ValueError, KeyError, TypeError, AttributeError):   # ligne abîmée
                continue
            for bloc in blocs if isinstance(blocs, list) else []:
                if not (isinstance(bloc, dict) and bloc.get("type") == "tool_use"
                        and bloc.get("name") in OUTILS_ECRITURE and isinstance(bloc.get("input"), dict)):
                    continue
                cible = bloc["input"].get("file_path") or bloc["input"].get("notebook_path")
                if isinstance(cible, str):                    # seul le chemin est gardé
                    ecritures[bloc.get("id") or cible] = cible
            try:
                usage, ident, modele = m["usage"], m["id"], m["model"]
                valeurs = tuple(int(usage.get(cle) or 0) for _, cle in CHAMPS)
                quand = objet["timestamp"]
            except (ValueError, KeyError, TypeError, AttributeError):   # ligne sans usage
                continue
            if modele != "<synthetic>":                       # message fabriqué par l'outil, sans coût
                messages.append((ident, quand, modele, valeurs))
    CACHE[chemin] = (etat.st_mtime_ns, etat.st_size, messages, ecritures)
    return messages, ecritures


def projet_de_session(chemins, dossier_journal, racine, slug, noms, formes):
    """Nom du projet d'une session, d'après les fichiers qu'elle a écrits.

    formes : {nom ou alias en majuscules: nom du projet} pour reconnaître HANDOFF_<PROJET>_*.md.
    """
    handoffs, dossiers = set(), {}
    for chemin in map(Path, chemins):
        if chemin.name.startswith(IGNORES):
            continue
        if chemin.suffix == ".md":
            handoffs.update(p for f, p in formes.items() if chemin.name.startswith(f"HANDOFF_{f}_"))
        if racine and chemin.is_relative_to(racine):
            parties = chemin.relative_to(racine).parts
            if len(parties) > 2 and parties[0] in ("pdf", "md") and parties[1] in noms:
                dossiers[noms[parties[1]]] = dossiers.get(noms[parties[1]], 0) + 1
    if len(handoffs) == 1:                                    # règle 1 : un seul projet nommé
        return handoffs.pop()
    if dossiers:                                              # règle 2 : le dossier le plus écrit
        maximum = max(dossiers.values())
        premiers = [p for p, n in dossiers.items() if n == maximum]
        return premiers[0] if len(premiers) == 1 else SANS_PROJET
    lancement = {f"{slug}-pdf-{d}": p for d, p in noms.items()}   # règle 3 : session lancée depuis pdf/<dossier>/
    return lancement.get(dossier_journal, SANS_PROJET)        # règle 4


def _jour_local(horodatage):
    return datetime.fromisoformat(horodatage.replace("Z", "+00:00")).astimezone().date()


def _ajouter(cumul, valeurs):
    for (nom, _), v in zip(CHAMPS, valeurs):
        cumul[nom] = cumul.get(nom, 0) + v


def resumer(base, aujourdhui, slug, noms, racine=None, formes=None, choix=None):
    """Totaux des 7 derniers jours : par jour, par modèle, par session, par projet.

    base : dossier des journaux ; slug : nom du dossier de journaux de la racine du dépôt ;
    noms : {dossier sous pdf/ ou md/ : nom du projet} ; racine, formes : voir projet_de_session.
    choix : {identifiant de session: projet} validé à la main ; passe avant la règle.
    """
    base = Path(base)
    uniques = {}                                              # identifiant -> première apparition
    ecrits, lancements = {}, {}                               # par session, sous-agents compris
    for chemin in sorted(base.rglob("*.jsonl")):
        parties = chemin.relative_to(base).parts
        if len(parties) < 2:
            continue
        dossier, session = parties[0], parties[1].removesuffix(".jsonl")   # sous-agent -> session parente
        try:
            messages, ecritures = lire_fichier(str(chemin))
        except OSError:                                       # fichier disparu ou illisible
            continue
        ecrits.setdefault(session, {}).update(ecritures)      # avant tout dédoublonnage des jetons
        lancements.setdefault(session, dossier)
        for ident, quand, modele, valeurs in messages:
            if ident not in uniques or quand < uniques[ident][0]:
                uniques[ident] = (quand, modele, valeurs, dossier, session)
    choix = choix if isinstance(choix, dict) else {}          # réglage local mal formé : ignoré
    connus = set(noms.values()) | GROUPES
    jours = {(aujourdhui - timedelta(days=i)).isoformat(): {n: 0 for n, _ in CHAMPS} for i in range(NB_JOURS)}
    total, modeles, sessions = {n: 0 for n, _ in CHAMPS}, {}, {}
    for quand, modele, valeurs, _, session in uniques.values():
        try:
            jour = _jour_local(quand).isoformat()
        except ValueError:
            continue
        if jour not in jours:                                 # hors des 7 jours
            continue
        _ajouter(jours[jour], valeurs)
        _ajouter(total, valeurs)
        _ajouter(modeles.setdefault(modele, {}), valeurs)
        if session not in sessions:
            projet = choix.get(session)                       # le choix manuel d'abord
            if not isinstance(projet, str) or projet not in connus:   # projet inconnu : règle automatique
                projet = projet_de_session(ecrits[session].values(), lancements[session], racine, slug,
                                           noms, formes or {})
            sessions[session] = {"session": session, "projet": projet, "dernier": jour}
        s = sessions[session]
        s["dernier"] = max(s["dernier"], jour)
        _ajouter(s, valeurs)
    projets = {}
    for s in sessions.values():
        cumul = projets.setdefault(s["projet"], {})
        _ajouter(cumul, tuple(s[n] for n, _ in CHAMPS))
    par_projet = [{"projet": p, "total": sum(v.values()), **v} for p, v in projets.items()]
    par_projet.sort(key=lambda x: (x["projet"] == SANS_PROJET, -x["total"]))   # « non attribué » en dernier
    return {"total": total, "projets": par_projet,
            "jours": [{"jour": j, **v} for j, v in sorted(jours.items(), reverse=True)],
            "modeles": [{"modele": m, **v} for m, v in sorted(modeles.items(), key=lambda x: -x[1]["sortie"])],
            "sessions": sorted(sessions.values(), key=lambda s: (s["dernier"], s["sortie"]), reverse=True)}

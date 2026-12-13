"""Comptage des jetons de Claude Code. Ne lit que : horodatage, modèle, identifiant du message, usage."""
import json                                                   # une ligne = un objet JSON
import os                                                     # parcours et taille des fichiers
from datetime import date, datetime, timedelta                # jours locaux
from pathlib import Path                                      # chemins

CHAMPS = (("entree", "input_tokens"), ("sortie", "output_tokens"),            # nom affiché, nom dans le journal
          ("ecriture", "cache_creation_input_tokens"), ("lecture", "cache_read_input_tokens"))
NB_JOURS = 7
CACHE = {}                                                    # chemin -> (date de modification, taille, messages)


def lire_fichier(chemin):
    """Liste (identifiant, horodatage, modèle, 4 compteurs). Aucun autre champ n'est conservé."""
    etat = os.stat(chemin)
    garde = CACHE.get(chemin)
    if garde and garde[:2] == (etat.st_mtime_ns, etat.st_size):   # fichier inchangé : pas de relecture
        return garde[2]
    messages = []
    with open(chemin, encoding="utf-8", errors="replace") as flux:
        for ligne in flux:
            if '"usage"' not in ligne:                        # tri rapide avant de décoder
                continue
            try:
                objet = json.loads(ligne)
                m = objet["message"]
                usage, ident, modele = m["usage"], m["id"], m["model"]
                valeurs = tuple(int(usage.get(cle) or 0) for _, cle in CHAMPS)
                quand = objet["timestamp"]
            except (ValueError, KeyError, TypeError, AttributeError):   # ligne abîmée ou sans usage
                continue
            if modele != "<synthetic>":                       # message fabriqué par l'outil, sans coût
                messages.append((ident, quand, modele, valeurs))
    CACHE[chemin] = (etat.st_mtime_ns, etat.st_size, messages)
    return messages


def _jour_local(horodatage):
    return datetime.fromisoformat(horodatage.replace("Z", "+00:00")).astimezone().date()


def _ajouter(cumul, valeurs):
    for (nom, _), v in zip(CHAMPS, valeurs):
        cumul[nom] = cumul.get(nom, 0) + v


def resumer(base, aujourdhui, slug, noms):
    """Totaux des 7 derniers jours : par jour, par modèle, par session.

    base : dossier des journaux ; slug : nom du dossier de journaux de la racine du dépôt ;
    noms : {dossier sous pdf/ : nom du projet}, seul cas où une session est attribuée à un projet.
    """
    base = Path(base)
    uniques = {}                                              # identifiant -> première apparition
    for chemin in sorted(base.rglob("*.jsonl")):
        parties = chemin.relative_to(base).parts
        if len(parties) < 2:
            continue
        dossier, session = parties[0], parties[1].removesuffix(".jsonl")   # sous-agent -> session parente
        try:
            messages = lire_fichier(str(chemin))
        except OSError:                                       # fichier disparu ou illisible
            continue
        for ident, quand, modele, valeurs in messages:
            if ident not in uniques or quand < uniques[ident][0]:
                uniques[ident] = (quand, modele, valeurs, dossier, session)
    jours = {(aujourdhui - timedelta(days=i)).isoformat(): {n: 0 for n, _ in CHAMPS} for i in range(NB_JOURS)}
    total, modeles, sessions = {n: 0 for n, _ in CHAMPS}, {}, {}
    attribues = {f"{slug}-pdf-{dossier}": nom for dossier, nom in noms.items()}
    for quand, modele, valeurs, dossier, session in uniques.values():
        try:
            jour = _jour_local(quand).isoformat()
        except ValueError:
            continue
        if jour not in jours:                                 # hors des 7 jours
            continue
        _ajouter(jours[jour], valeurs)
        _ajouter(total, valeurs)
        _ajouter(modeles.setdefault(modele, {}), valeurs)
        s = sessions.setdefault(session, {"session": session, "projet": attribues.get(dossier, "non attribué"),
                                          "dernier": jour})
        s["dernier"] = max(s["dernier"], jour)
        _ajouter(s, valeurs)
    return {"total": total,
            "jours": [{"jour": j, **v} for j, v in sorted(jours.items(), reverse=True)],
            "modeles": [{"modele": m, **v} for m, v in sorted(modeles.items(), key=lambda x: -x[1]["sortie"])],
            "sessions": sorted(sessions.values(), key=lambda s: (s["dernier"], s["sortie"]), reverse=True)}

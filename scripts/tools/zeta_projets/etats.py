"""Lecture des fichiers d'état ZETA et calcul de la couleur de chaque projet. Lecture seule."""
import re                                                     # expressions régulières
import shlex                                                  # protège les chemins dans une commande
import sys                                                    # chemin d'import
import unicodedata                                            # retire les accents (RÉSEAU -> RESEAU)
from datetime import date                                     # dates des pieds de page
from pathlib import Path                                      # chemins

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # dossier scripts/
from zeta_diag_tableau import masquer                         # noqa: E402  une seule liste de masques

AGE_MAX = 14                                                  # jours avant qu'un état soit « à relire »
RX_TITRE = re.compile(r"^(#{1,6})\s+(.*)")                    # titre Markdown et son niveau
RX_PIED = re.compile(r"(?:Mis à jour le|\bMAJ)\s+(\d{4}-\d{2}-\d{2})")   # date du pied de page
RX_PUCE = re.compile(r"^(?:[-*+]|\d+\.)\s+")                  # début d'élément de liste (sans retrait)
RX_SEPARATEUR = re.compile(r"^\|[\s:|-]+\|?$")                # ligne |---|---| d'un tableau


def date_de_pied(texte):
    """Dernière date « Mis à jour le / MAJ » du fichier, ou None."""
    for brut in reversed(RX_PIED.findall(texte)):             # la dernière occurrence d'abord
        try:
            return date.fromisoformat(brut)
        except ValueError:                                    # date impossible : on essaie la précédente
            continue
    return None


def points_de_la_section(texte):
    """Liste des points de « Reste ouvert » (un par ligne de tableau, puce ou paragraphe) ; None si absente."""
    niveau, bloc = 0, None
    for ligne in texte.splitlines():
        titre = RX_TITRE.match(ligne)
        if bloc is None:                                      # on cherche encore la section
            if titre and "reste ouvert" in titre.group(2).lower():
                niveau, bloc = len(titre.group(1)), []
            continue
        if titre and len(titre.group(1)) <= niveau:           # titre suivant : fin de section
            break
        if ligne.strip() == "---" or ligne.startswith("<sub>"):   # pied de page : fin aussi
            break
        bloc.append(ligne)
    if bloc is None:
        return None
    points, suite = [], False                                 # suite = la ligne prolonge le point courant
    for i, ligne in enumerate(bloc):
        nue = ligne.strip()
        if not nue or RX_TITRE.match(nue):                    # ligne vide ou sous-titre
            suite = False
        elif nue.startswith("|"):                             # tableau
            entete = i + 1 < len(bloc) and RX_SEPARATEUR.match(bloc[i + 1].strip())
            if not entete and not RX_SEPARATEUR.match(nue):
                points.append(nue)
            suite = False
        elif RX_PUCE.match(ligne) or not suite:               # nouvelle puce ou nouveau paragraphe
            points.append(nue)
            suite = True
        else:                                                 # suite de la puce ou du paragraphe
            points[-1] += " " + nue
    return points


def ligne_est_ouverte(ligne):
    """Ce point de « Reste ouvert » reste-t-il à traiter ? True = ouvert, False = clos.

    Entrée : une ligne de tableau, une puce ou un paragraphe, tel qu'écrit dans l'état.
    Clos : « 🟢 fait », « 🟢 terminé », « clos », « Fermés le … », « Rien. », « Aucun. ».
    Mais un 🟡 ou un 🔴 sur la même ligne l'emporte : le point reste ouvert.
    """
    if "🟡" in ligne or "🔴" in ligne:                        # réserve ou urgence : toujours ouvert
        return True
    if re.fullmatch(r"(?:[-*+] )?(?:Rien|Aucun)\.?", ligne.strip()):   # « Rien. » seul, pas « Rien n'est testé »
        return False
    return not re.search(r"🟢 (?:fait|terminé)|\bclos\b|^(?:[-*+] )?Fermés le", ligne)


def couleur(points_ouverts, date_etat, raison_forcee, aujourdhui):
    """Code couleur : n (blanc), r (rouge), j (jaune), v (vert). L'ordre des règles compte."""
    if points_ouverts is None:                                # 1. pas de fichier ou pas de section
        return "n"
    if raison_forcee or any("🔴" in p for p in points_ouverts):   # 2. urgent
        return "r"
    if points_ouverts or date_etat is None or (aujourdhui - date_etat).days > AGE_MAX:   # 3. à voir
        return "j"
    return "v"                                                # 4. rien à faire


def fichier_etat(racine, projet):
    """Fichier d'état dont la date de pied est la plus récente (pdf/<dossier>/ et claude/)."""
    candidats = list(Path(racine, "pdf", projet["dossier"]).glob("ETAT_*.md"))     # les .bak ne finissent pas par .md
    candidats += Path(racine, "claude").glob(f"ETAT_{projet['dossier'].upper()}_*.md")
    if not candidats:
        return None
    return max(candidats, key=lambda c: (date_de_pied(c.read_text(encoding="utf-8", errors="replace")) or date.min,
                                         c.name))


def _sans_accents(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte) if not unicodedata.combining(c))


def citations(texte, nom_propre, projets):
    """Autres projets cités sous une forme complète : « X ZETA », « ZETA-X », « ETAT_X_ »."""
    plat, trouves = _sans_accents(texte), []
    for projet in projets:
        if projet["nom"] == nom_propre:
            continue
        formes = "|".join(re.escape(f) for f in [projet["nom"], *projet.get("alias", [])])
        if re.search(rf"\b(?:{formes})[ -]ZETA\b|\bZETA-(?:{formes})\b|\bETAT_(?:{formes})_", plat):
            trouves.append(projet["nom"])
    return trouves


def analyser(racine, projet, local, projets, aujourdhui):
    """Fiche complète d'un projet, prête pour l'écran (tout le texte d'état est masqué).

    « local » vient de ~/.config/zeta-projets/local.json ; « projets » : liste des fiches ou des noms.
    """
    projets = [p if isinstance(p, dict) else {"nom": p} for p in projets]
    nom = projet["nom"]
    chemin = fichier_etat(racine, projet)
    texte = chemin.read_text(encoding="utf-8", errors="replace") if chemin else ""
    points = points_de_la_section(texte) if chemin else None
    ouverts = None if points is None else [p for p in points if ligne_est_ouverte(p)]
    jour = date_de_pied(texte)
    raison = local.get("priorites", {}).get(nom)
    commandes, source = [], None
    if chemin:                                                # commande par défaut, construite par le code
        source = chemin.relative_to(racine).as_posix()
        commandes.append({"libelle": "Ouvrir l'état dans VS Code",
                          "commande": "code ~/projet_zeta/" + shlex.quote(source)})
    commandes += local.get("commandes", {}).get(nom, [])      # jamais tirées du fichier d'état
    motif = "aucun fichier d'état" if not chemin else "section « Reste ouvert » absente" if points is None else ""
    return {"nom": nom, "couleur": couleur(ouverts, jour, raison, aujourdhui),
            "date": jour.isoformat() if jour else None, "source": source, "motif": motif,
            "raison": masquer(raison) if raison else None, "commandes": commandes,
            "points": [masquer(p) for p in ouverts or []], "cites": citations(texte, nom, projets)}

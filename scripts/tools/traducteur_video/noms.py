#!/usr/bin/env python3
"""Nom de base commun des fichiers d'une vidéo : AAAAMMJJ_<idvidéo>[_<titre-court>].

Texte source EN, fiche FR, PDF, MP3 et téléchargements de la traduction partagent cette base :
  <base>_en.md · <base>_fr.md · <base>_fr.pdf · <base>_fr.mp3 · <base>_fr.srt
L'identifiant de la vidéo (11 caractères) est la CLÉ : tous les fichiers d'une vidéo se retrouvent par lui.
Aucun secret ici ; rien n'est écrit par ce module (il ne fait que fabriquer et chercher des noms).
"""
import datetime  # date du jour
import os  # listage des dossiers
import re  # validation et recherche
import unicodedata  # suppression des accents

ID_VIDEO = r"[A-Za-z0-9_-]{11}"  # un identifiant YouTube : toujours 11 caractères
_GREC = {"π": "pi", "ζ": "zeta", "θ": "theta", "φ": "phi", "α": "alpha", "β": "beta", "γ": "gamma", "λ": "lambda", "σ": "sigma"}


def slug(titre, max_car: int = 40) -> str:
    """Titre court sûr pour un nom de fichier : minuscules, sans accents, mots reliés par « - », ≤ max_car.

    Renvoie "" si rien d'exploitable (le nom de base n'a alors pas de titre). Aucun « / », « .. » ni espace possible.
    """
    t = str(titre or "").strip().lower()
    for lettre, nom in _GREC.items():
        t = t.replace(lettre, f" {nom} ")
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode("ascii")  # sans accents
    mots = re.findall(r"[a-z0-9]+", t)
    sortie = ""
    for m in mots:  # on coupe à la limite d'un mot, jamais au milieu
        suite = (sortie + "-" + m) if sortie else m
        if len(suite) > max_car:
            break
        sortie = suite
    if not sortie and mots:  # premier mot déjà trop long : on le tronque
        sortie = mots[0][:max_car]
    return sortie


def nom_base(video_id: str, titre=None, jour: datetime.date = None) -> str:
    """AAAAMMJJ_<id>[_<titre-court>] ; refuse tout identifiant qui n'a pas la forme d'un identifiant YouTube."""
    if not re.fullmatch(ID_VIDEO, str(video_id)):
        raise ValueError(f"Identifiant de vidéo invalide : {video_id!r}")
    jour = jour or datetime.date.today()
    s = slug(titre)
    return f"{jour:%Y%m%d}_{video_id}" + (f"_{s}" if s else "")


def _motif_base(suffixe: str):
    # AAAAMMJJ _ id(11) [ _ titre-court ] suffixe   (l'id a une longueur fixe : pas d'ambiguïté avec le titre)
    return re.compile(rf"^(\d{{8}})_({ID_VIDEO})((?:_[a-z0-9-]+)?){re.escape(suffixe)}$")


def base_existante(video_id: str, dossier_fiches: str):
    """Base de la fiche FR la plus récente de cette vidéo (date + titre court), ou None s'il n'y en a pas."""
    if not os.path.isdir(dossier_fiches):
        return None
    motif = _motif_base("_fr.md")
    trouvees = []
    for f in os.listdir(dossier_fiches):
        m = motif.match(f)
        if m and m.group(2) == video_id:
            trouvees.append((m.group(1), f[: -len("_fr.md")]))
    return max(trouvees)[1] if trouvees else None  # la plus récente (date AAAAMMJJ la plus grande)


def base_pour(video_id: str, dossier_fiches: str, jour: datetime.date = None) -> str:
    """Base à utiliser pour cette vidéo : celle de sa fiche si elle existe (mêmes date et titre), sinon la base sans titre."""
    return base_existante(video_id, dossier_fiches) or nom_base(video_id, None, jour)


def retrouver(video_id: str, dossiers: dict) -> dict:
    """Tous les fichiers d'une vidéo par son identifiant : {rôle: [noms]} ; dossiers = {rôle: chemin}.

    Rôles attendus : source_en (…_en.md), fiche_fr (…_fr.md), pdf (…_fr.pdf). Un rôle absent donne une liste vide.
    """
    suffixes = {"source_en": "_en.md", "fiche_fr": "_fr.md", "pdf": "_fr.pdf", "mp3": "_fr.mp3"}
    res = {}
    for role, dossier in dossiers.items():
        motif = _motif_base(suffixes[role])
        noms = sorted(f for f in (os.listdir(dossier) if os.path.isdir(dossier) else [])
                      if (m := motif.match(f)) and m.group(2) == video_id)
        res[role] = noms
    return res

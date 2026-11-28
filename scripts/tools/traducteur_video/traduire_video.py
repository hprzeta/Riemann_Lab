#!/usr/bin/env python3
"""Traduit les sous-titres anglais d'une vidéo YouTube en français.

Usage : python traduire_video.py "https://www.youtube.com/watch?v=XXXX" [--sortie dossier]
Sortie : <id>_fr.srt (sous-titres) et <id>_fr.md (texte lisible horodaté).
"""
import argparse  # lecture des arguments en ligne de commande
import datetime  # date d'extraction de la transcription
import os  # accès à la clé API et aux chemins
import re  # extraction de l'identifiant et parsing des réponses
import sys  # codes de sortie

import anthropic  # SDK Claude
from youtube_transcript_api import YouTubeTranscriptApi  # récupération des sous-titres
from youtube_transcript_api import _errors as yt_err  # classes d'erreur de la bibliothèque

MODELE = "claude-fable-5-2"  # modèle demandé : Fable 5
TAILLE_LOT = 60  # nombre de segments traduits par appel (garde le contexte cohérent)

CONSIGNE = (
    "Tu es un traducteur professionnel anglais -> français de sous-titres. "
    "Tu reçois des lignes numérotées au format '[n] texte'. "
    "Renvoie EXACTEMENT les mêmes numéros, au même format '[n] traduction', "
    "une ligne par segment, sans fusionner ni omettre de ligne, sans commentaire. "
    "Traduis de façon naturelle, conserve le ton et les termes techniques usuels."
)


def extraire_id(url: str) -> str:
    """Retourne l'identifiant de 11 caractères d'une URL YouTube (ou l'identifiant lui-même)."""
    m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([A-Za-z0-9_-]{11})", url)  # formats courants
    if m:
        return m.group(1)  # identifiant trouvé dans l'URL
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", url):
        return url  # l'utilisateur a donné directement l'identifiant
    raise ValueError(f"URL YouTube non reconnue : {url}")


def recuperer_segments(video_id: str):
    """Télécharge les sous-titres anglais (manuels ou automatiques) sous forme de liste."""
    api = YouTubeTranscriptApi()  # client sans authentification
    transcription = api.fetch(video_id, languages=["en", "en-US", "en-GB"])  # anglais uniquement
    return [(s.start, s.duration, s.text.replace("\n", " ").strip()) for s in transcription]


LANGUES_EN = ["en", "en-US", "en-GB"]  # sous-titres anglais acceptés (manuels d'abord, puis automatiques)


class SansSousTitres(Exception):
    """La vidéo n'a aucun sous-titre anglais utilisable (message lisible, code 404)."""


class TranscriptionImpossible(Exception):
    """YouTube ou le réseau empêche la récupération (message lisible, code 502)."""


def formater_duree(secondes: float) -> str:
    """Durée lisible : MM:SS, ou H:MM:SS au-delà d'une heure."""
    t = int(round(secondes))  # secondes entières
    h, reste = divmod(t, 3600)
    m, s = divmod(reste, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def recuperer_transcription(video_id: str) -> dict:
    """Sous-titres anglais + métadonnées. GRATUIT : n'appelle jamais l'API Anthropic.

    La bibliothèque prend les sous-titres manuels en premier, sinon les automatiques.
    Lève SansSousTitres ou TranscriptionImpossible avec un message en français.
    """
    try:
        brut = YouTubeTranscriptApi().fetch(video_id, languages=LANGUES_EN)  # réseau : YouTube seulement
    except (yt_err.NoTranscriptFound, yt_err.TranscriptsDisabled):
        raise SansSousTitres("Cette vidéo n'a aucun sous-titre anglais (ni manuel, ni automatique).")
    except (yt_err.VideoUnavailable, yt_err.InvalidVideoId, yt_err.VideoUnplayable):
        raise TranscriptionImpossible("Vidéo introuvable, privée ou indisponible.")
    except yt_err.AgeRestricted:
        raise TranscriptionImpossible("Vidéo soumise à une restriction d'âge : sous-titres inaccessibles sans connexion.")
    except (yt_err.IpBlocked, yt_err.RequestBlocked, yt_err.PoTokenRequired):
        raise TranscriptionImpossible("YouTube bloque la requête depuis cette machine (réessayer plus tard).")
    except yt_err.YouTubeTranscriptApiException as e:  # autre erreur de la bibliothèque
        raise TranscriptionImpossible(f"Échec de la récupération des sous-titres ({type(e).__name__}).")
    except OSError as e:  # réseau coupé, DNS...
        raise TranscriptionImpossible(f"Réseau indisponible ({type(e).__name__}).")
    segments = [(s.start, s.duration, s.text.replace("\n", " ").strip()) for s in brut]
    if not segments:
        raise SansSousTitres("Les sous-titres de cette vidéo sont vides.")
    fin = segments[-1][0] + segments[-1][1]  # fin du dernier segment
    return {
        "id": video_id,
        "segments": segments,  # [(début, durée, texte)]
        "automatique": bool(getattr(brut, "is_generated", False)),
        "langue": getattr(brut, "language_code", "en"),
        "duree": formater_duree(fin),
    }


def ecrire_transcription_md(info: dict, dossier: str, aujourdhui=None, base: str = None) -> str:
    """Écrit AAAAMMJJ_<id>_en.md (texte source anglais) ; renvoie le chemin. Pied de page calculé ICI."""
    jour = aujourdhui or datetime.date.today()
    import noms  # nom de base commun : AAAAMMJJ_<id>[_<titre-court>]
    nom = (base or noms.nom_base(info['id'], None, jour)) + "_en.md"  # même base que la fiche, le PDF et le MP3
    lignes = [
        "---",
        f"id: {info['id']}",
        f"source: https://www.youtube.com/watch?v={info['id']}",  # lien canonique, sans paramètres de suivi
        f"date_extraction: {jour:%Y-%m-%d}",
        f"duree: {info['duree']}",
        f"segments: {len(info['segments'])}",
        f"sous_titres: {'automatiques' if info['automatique'] else 'manuels'}",
        f"langue: {info['langue']}",
        "statut: transcription brute, non vérifiée",
        "---",
        "",
        f"# Transcription anglaise — vidéo {info['id']}",
        "",
    ]
    for debut, _duree, texte in info["segments"]:
        lignes.append(f"**[{formater_duree(debut)}]** {texte}")  # horodatage de la vidéo
        lignes.append("")
    n = len(lignes) + 2  # lignes du fichier final : corps + « --- » + pied de page
    lignes += ["---", f"*Mise à jour : {jour:%d/%m/%Y} — Fichier : `{nom}` — {n} lignes*"]
    os.makedirs(dossier, exist_ok=True)  # crée le dossier de sortie si besoin
    chemin = os.path.join(dossier, nom)
    with open(chemin, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")
    return chemin


def traduire_lot(client, lot, usage=None):
    """Traduit un lot de (index, texte) ; usage(modele, jetons_entree, jetons_sortie) alimente la jauge."""
    entree = "\n".join(f"[{i}] {texte}" for i, texte in lot)  # format numéroté
    reponse = client.messages.create(
        model=MODELE,  # Fable 5
        max_tokens=8000,  # large pour un lot de 60 lignes
        system=CONSIGNE,  # règles de traduction
        messages=[{"role": "user", "content": entree}],
    )
    u = getattr(reponse, "usage", None)  # jetons réellement consommés par cet appel
    if usage and u is not None:
        usage(MODELE, getattr(u, "input_tokens", 0), getattr(u, "output_tokens", 0))  # coût ajouté au cumul
    texte = "".join(b.text for b in reponse.content if b.type == "text")  # texte brut
    return {int(n): t.strip() for n, t in re.findall(r"^\[(\d+)\]\s*(.*)$", texte, re.M)}


def horodatage_srt(secondes: float) -> str:
    """Convertit des secondes en HH:MM:SS,mmm (format SRT)."""
    ms = int(round(secondes * 1000))  # millisecondes totales
    h, ms = divmod(ms, 3_600_000)  # heures
    m, ms = divmod(ms, 60_000)  # minutes
    s, ms = divmod(ms, 1000)  # secondes restantes
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def traduire_segments(client, segments, rappel=None, usage=None, avant_appel=None):
    """Traduit tous les segments par lots ; rappel(fait, total) = progression ; avant_appel() peut refuser un appel."""
    traductions = {}  # index -> texte français
    for debut in range(0, len(segments), TAILLE_LOT):
        fin = min(debut + TAILLE_LOT, len(segments))  # borne du lot
        lot = [(i, segments[i][2]) for i in range(debut, fin)]
        if avant_appel:
            avant_appel()  # ex. budget atteint : lève une exception AVANT de dépenser
        traductions.update(traduire_lot(client, lot, usage))  # traduit le lot
        if rappel:
            rappel(fin, len(segments))  # progression
    return traductions


def construire_sorties(video_id, segments, traductions):
    """Fabrique le SRT et le Markdown ; renvoie (srt, md, nb_manquants)."""
    srt, md = [], [f"# Traduction française — vidéo {video_id}\n"]
    manquants = 0  # segments sans traduction renvoyée
    for i, (debut, duree, original) in enumerate(segments):
        fr = traductions.get(i)  # traduction du segment
        if fr is None:
            fr, manquants = original, manquants + 1  # repli : texte anglais conservé
        srt.append(f"{i + 1}\n{horodatage_srt(debut)} --> {horodatage_srt(debut + duree)}\n{fr}\n")
        md.append(f"**[{int(debut) // 60:02d}:{int(debut) % 60:02d}]** {fr}\n")
    return "\n".join(srt), "\n".join(md), manquants


def main() -> int:
    p = argparse.ArgumentParser(description="Traduit une vidéo YouTube anglaise en français")
    p.add_argument("url", help="URL (ou identifiant) de la vidéo")
    p.add_argument("--sortie", default=".", help="dossier de sortie (défaut : courant)")
    args = p.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):  # la clé ne doit jamais être écrite dans le code
        print("Erreur : définir ANTHROPIC_API_KEY dans l'environnement.", file=sys.stderr)
        return 1

    video_id = extraire_id(args.url)  # identifiant de la vidéo
    segments = recuperer_segments(video_id)  # [(début, durée, texte)]
    print(f"{len(segments)} segments à traduire avec {MODELE}.")
    client = anthropic.Anthropic()  # lit ANTHROPIC_API_KEY
    import jauge  # jauge locale (estimation) : la ligne de commande dépense aussi
    jauge.verifier(False)  # refuse si le budget est déjà atteint
    trad = traduire_segments(client, segments, lambda f, t: print(f"  {f}/{t}"),
                             usage=jauge.enregistrer_usage, avant_appel=lambda: jauge.verifier(False))
    srt, md, manquants = construire_sorties(video_id, segments, trad)

    os.makedirs(args.sortie, exist_ok=True)  # crée le dossier si besoin
    base = os.path.join(args.sortie, f"{video_id}_fr")
    open(base + ".srt", "w", encoding="utf-8").write(srt)
    open(base + ".md", "w", encoding="utf-8").write(md)
    print(f"Terminé : {base}.srt et {base}.md ({manquants} segment(s) non traduit(s)).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

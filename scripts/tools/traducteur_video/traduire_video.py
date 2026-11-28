#!/usr/bin/env python3
"""Traduit les sous-titres anglais d'une vidéo YouTube en français.

Usage : python traduire_video.py "https://www.youtube.com/watch?v=XXXX" [--sortie dossier]
Sortie : <id>_fr.srt (sous-titres) et <id>_fr.md (texte lisible horodaté).
"""
import argparse  # lecture des arguments en ligne de commande
import os  # accès à la clé API et aux chemins
import re  # extraction de l'identifiant et parsing des réponses
import sys  # codes de sortie

import anthropic  # SDK Claude
from youtube_transcript_api import YouTubeTranscriptApi  # récupération des sous-titres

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


def traduire_lot(client, lot):
    """Traduit un lot de (index, texte) et renvoie un dict index -> traduction."""
    entree = "\n".join(f"[{i}] {texte}" for i, texte in lot)  # format numéroté
    reponse = client.messages.create(
        model=MODELE,  # Fable 5
        max_tokens=8000,  # large pour un lot de 60 lignes
        system=CONSIGNE,  # règles de traduction
        messages=[{"role": "user", "content": entree}],
    )
    texte = "".join(b.text for b in reponse.content if b.type == "text")  # texte brut
    return {int(n): t.strip() for n, t in re.findall(r"^\[(\d+)\]\s*(.*)$", texte, re.M)}


def horodatage_srt(secondes: float) -> str:
    """Convertit des secondes en HH:MM:SS,mmm (format SRT)."""
    ms = int(round(secondes * 1000))  # millisecondes totales
    h, ms = divmod(ms, 3_600_000)  # heures
    m, ms = divmod(ms, 60_000)  # minutes
    s, ms = divmod(ms, 1000)  # secondes restantes
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def traduire_segments(client, segments, rappel=None):
    """Traduit tous les segments par lots ; rappel(fait, total) signale la progression."""
    traductions = {}  # index -> texte français
    for debut in range(0, len(segments), TAILLE_LOT):
        fin = min(debut + TAILLE_LOT, len(segments))  # borne du lot
        lot = [(i, segments[i][2]) for i in range(debut, fin)]
        traductions.update(traduire_lot(client, lot))  # traduit le lot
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
    trad = traduire_segments(client, segments, lambda f, t: print(f"  {f}/{t}"))
    srt, md, manquants = construire_sorties(video_id, segments, trad)

    os.makedirs(args.sortie, exist_ok=True)  # crée le dossier si besoin
    base = os.path.join(args.sortie, f"{video_id}_fr")
    open(base + ".srt", "w", encoding="utf-8").write(srt)
    open(base + ".md", "w", encoding="utf-8").write(md)
    print(f"Terminé : {base}.srt et {base}.md ({manquants} segment(s) non traduit(s)).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

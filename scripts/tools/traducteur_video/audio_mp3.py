"""Synthèse vocale française locale (Piper) -> fichier MP3 (lameenc). Aucun envoi en ligne."""
import os  # chemins
import re  # découpage en phrases
import threading  # verrou : un seul chargement du modèle

import lameenc  # encodeur MP3 pur Python/wheel (pas de ffmpeg requis)
from piper import PiperVoice  # moteur de synthèse local

MODELE = os.path.join(os.path.dirname(__file__), "voix", "fr_FR-siwis-medium.onnx")  # voix téléchargée
_voix = None  # modèle chargé une seule fois
_verrou = threading.Lock()  # protège le chargement


def charger_voix():
    """Charge le modèle à la première utilisation."""
    global _voix
    with _verrou:
        if _voix is None:
            if not os.path.exists(MODELE):
                raise FileNotFoundError("Modèle de voix absent : voix/fr_FR-siwis-medium.onnx")
            _voix = PiperVoice.load(MODELE)
    return _voix


def morceaux(lignes, max_car=180):
    """Regroupe les lignes en phrases d'environ 180 caractères pour une voix fluide."""
    out, cur = [], ""
    for l in lignes:
        cur = (cur + " " + l).strip()  # accumule la ligne
        if re.search(r"[.?!…»]$", l) or len(cur) > max_car:
            out.append(cur)  # fin de phrase ou morceau assez long
            cur = ""
    if cur:
        out.append(cur)  # reste
    return out


def lignes_vers_mp3(lignes, rappel=None):
    """Transforme une liste de lignes françaises en MP3 (bytes). rappel(fait, total) = progression."""
    voix = charger_voix()
    ms = morceaux([l for l in lignes if l.strip()])  # phrases à lire
    if not ms:
        raise ValueError("Aucun texte à lire.")
    enc = lameenc.Encoder()  # encodeur MP3
    sr = voix.config.sample_rate  # fréquence du modèle (22050 Hz)
    enc.set_bit_rate(64)  # 64 kb/s suffisent pour la voix, fichier léger
    enc.set_in_sample_rate(sr)
    enc.set_channels(1)  # mono
    enc.set_quality(2)  # bonne qualité d'encodage
    silence = b"\x00\x00" * int(sr * 0.25)  # 0,25 s de silence entre phrases
    mp3 = bytearray()
    for i, texte in enumerate(ms, 1):
        pcm = b"".join(c.audio_int16_bytes for c in voix.synthesize(texte))  # audio brut 16 bits
        mp3 += enc.encode(pcm + silence)  # encode phrase + pause
        if rappel:
            rappel(i, len(ms))  # progression
    mp3 += enc.flush()  # termine le flux MP3
    return bytes(mp3)

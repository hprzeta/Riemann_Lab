#!/usr/bin/env python3
"""Tests de la transcription gratuite — SANS clé API, SANS appel Anthropic.

Lancement : env -u ANTHROPIC_API_KEY ./venv/bin/python test_transcription.py [--reseau]
  --reseau : ajoute 2 contrôles réels sur YouTube (sous-titres seulement, gratuit).
"""
import os  # variables d'environnement
import re  # extraction du nombre de lignes du pied de page
import sys  # arguments et chemin d'import
import tempfile  # dossier de sortie jetable

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # importe app.py du même dossier
os.environ.pop("ANTHROPIC_API_KEY", None)  # la transcription ne doit JAMAIS avoir besoin de clé
SORTIE = tempfile.mkdtemp(prefix="zeta_transcr_")  # dossier de sortie des tests
os.environ["ZETA_SORTIE_TRANSCRIPTIONS"] = SORTIE

import app  # noqa: E402
import traduire_video as tv  # noqa: E402
from youtube_transcript_api import _errors as ye  # noqa: E402


class Ligne:
    """Segment factice comme en renvoie la bibliothèque."""

    def __init__(self, start, duration, text):
        self.start, self.duration, self.text = start, duration, text


class FauxTranscript(list):
    """Liste de segments + métadonnées, comme FetchedTranscript."""

    def __init__(self, n, auto):
        super().__init__(Ligne(i * 4.0, 3.5, f"phrase {i}\nsuite") for i in range(n))
        self.is_generated, self.language_code = auto, "en"


def faux_api(resultat=None, erreur=None):
    """Remplace YouTubeTranscriptApi par un faux qui renvoie un résultat ou lève une erreur."""

    class Faux:
        def fetch(self, video_id, languages=None, **kw):
            if erreur is not None:
                raise erreur
            return resultat
    tv.YouTubeTranscriptApi = Faux


def post(c, corps):
    return c.post("/transcribe", json=corps)


def main(reseau):
    c = app.app.test_client()

    # 1) cas nominal : 333 segments, sous-titres manuels
    faux_api(FauxTranscript(333, auto=False))
    r = post(c, {"url": "https://www.youtube.com/watch?v=EK32jo7i5LQ&utm_source=x"})
    j = r.get_json()
    assert r.status_code == 200 and j["nb"] == 333 and j["sous_titres"] == "manuels", j
    assert j["duree"] == "22:19" or j["duree"].count(":") == 1, j["duree"]
    assert "\n" not in j["texte"], "les retours à la ligne internes doivent disparaître"
    print(f"OK  nominal : {j['nb']} segments, durée {j['duree']}, sous-titres {j['sous_titres']}")

    # 2) le fichier .md : nom, contenu, pied de page calculé par le code
    chemin = os.path.join(SORTIE, j["fichier"])
    assert re.fullmatch(r"\d{8}_EK32jo7i5LQ_en\.md", j["fichier"]), j["fichier"]
    texte = open(chemin, encoding="utf-8").read()
    for champ in ("source: https://www.youtube.com/watch?v=EK32jo7i5LQ\n", "segments: 333\n", "duree: ",
                  "date_extraction: ", "statut: transcription brute, non vérifiée"):
        assert champ in texte, champ
    assert "utm_source" not in texte, "le lien source doit être canonique"
    n_pied = int(re.search(r"— (\d+) lignes\*$", texte.strip()).group(1))
    assert n_pied == texte.count("\n"), (n_pied, texte.count("\n"))
    print(f"OK  fichier {j['fichier']} : champs présents, pied de page exact ({n_pied} lignes)")

    # 3) sous-titres automatiques signalés
    faux_api(FauxTranscript(5, auto=True))
    assert post(c, {"url": "EK32jo7i5LQ"}).get_json()["sous_titres"] == "automatiques"
    print("OK  sous-titres automatiques signalés")

    # 4) aucun sous-titre -> 404 avec message clair
    for exc in (ye.NoTranscriptFound.__new__(ye.NoTranscriptFound), ye.TranscriptsDisabled.__new__(ye.TranscriptsDisabled)):
        faux_api(erreur=exc)
        r = post(c, {"url": "EK32jo7i5LQ"})
        assert r.status_code == 404 and "sous-titre" in r.get_json()["erreur"], r.get_json()
    print("OK  sans sous-titres : 404 + message clair (2 types d'erreur)")

    # 5) vidéo indisponible / blocage / réseau -> 502 avec message clair
    for cls, mot in ((ye.VideoUnavailable, "indisponible"), (ye.IpBlocked, "bloque"), (ye.AgeRestricted, "âge")):
        faux_api(erreur=cls.__new__(cls))
        r = post(c, {"url": "EK32jo7i5LQ"})
        assert r.status_code == 502 and mot in r.get_json()["erreur"], (cls, r.get_json())
    faux_api(erreur=ConnectionError("coupé"))
    assert post(c, {"url": "EK32jo7i5LQ"}).status_code == 502
    print("OK  indisponible / bloqué / âge / réseau coupé : 502 + message clair")

    # 6) liens invalides -> 400
    for mauvais in ("pas une url", "", "https://exemple.org/video"):
        assert post(c, {"url": mauvais}).status_code == 400, mauvais
    assert c.post("/transcribe", data="x").status_code == 400
    print("OK  liens invalides : 400")

    # 7) dossier de sortie non inscriptible : le texte est quand même renvoyé
    faux_api(FauxTranscript(3, auto=False))
    os.environ["ZETA_SORTIE_TRANSCRIPTIONS"] = "/proc/interdit/zeta"
    j = post(c, {"url": "EK32jo7i5LQ"}).get_json()
    assert j["fichier"] is None and "avertissement" in j and j["nb"] == 3, j
    os.environ["ZETA_SORTIE_TRANSCRIPTIONS"] = SORTIE
    print("OK  écriture impossible : texte renvoyé + avertissement")

    # 8) page : bouton, marque-page, préremplissage ; jamais /mnt/vault_rag
    page = c.get("/").get_data(as_text=True)
    for motif in ("$('bkm').onclick=", "n'est pas une vidéo YouTube", 'e.preventDefault()', 'id="bt"', 'id="bkm"', "javascript:void(window.open('http://127.0.0.1:5000/?url='", "get('url')"):
        assert motif in page, motif
    assert "vault_rag" not in open(app.__file__, encoding="utf-8").read().replace("jamais /mnt/vault_rag", "")
    print("OK  page : bouton Transcrire, marque-page, préremplissage ?url=")

    # 9) aucune clé requise : la variable est absente pendant tout le test
    assert "ANTHROPIC_API_KEY" not in os.environ
    print("OK  aucune clé API dans l'environnement pendant ces tests")

    if reseau:
        import importlib
        importlib.reload(tv)  # remet le vrai client YouTube
        app.tv = tv
        r = post(c, {"url": "EK32jo7i5LQ"})
        j = r.get_json()
        assert r.status_code == 200 and j["nb"] == 333, j
        print(f"OK  RÉEL EK32jo7i5LQ : {j['nb']} segments, {j['duree']}, sous-titres {j['sous_titres']}, fichier {j['fichier']}")
        r = post(c, {"url": "AAAAAAAAAAA"})  # identifiant bien formé, vidéo inexistante
        assert r.status_code in (404, 502), r.status_code
        print(f"OK  RÉEL identifiant inexistant : {r.status_code} « {r.get_json()['erreur']} »")
    print("TOUS LES TESTS PASSENT (aucun appel à l'API Anthropic)")


if __name__ == "__main__":
    main("--reseau" in sys.argv)

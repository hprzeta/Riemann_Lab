#!/usr/bin/env python3
"""Tests de la limite de segments (essai bon marché) — SANS clé, SANS appel API : faux client.

Lancement : env -u ANTHROPIC_API_KEY ./venv/bin/python test_limite_segments.py
"""
import os  # variable d'environnement factice
import sys  # chemin d'import
import time  # attente du thread

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # importe app.py du même dossier
os.environ["ANTHROPIC_API_KEY"] = "FAUSSE-CLE-DE-TEST"  # valeur factice : jamais une vraie clé

import app  # noqa: E402  (application Flask du traducteur)


class FauxBloc:
    """Bloc de texte comme en renvoie l'API."""
    type = "text"

    def __init__(self, texte):
        self.text = texte


class FausseReponse:
    """Réponse factice : renvoie les mêmes numéros avec le préfixe FR."""

    def __init__(self, entree):
        lignes = [l for l in entree.split("\n") if l.startswith("[")]
        self.content = [FauxBloc("\n".join(l.replace("] ", "] FR ", 1) for l in lignes))]


class FauxClient:
    """Faux client Anthropic : compte les appels, n'envoie rien."""
    appels = 0

    def __init__(self):
        self.messages = self

    def create(self, **kw):
        FauxClient.appels += 1  # un appel = un lot
        return FausseReponse(kw["messages"][0]["content"])


# remplace le vrai client et la récupération des sous-titres par des faux (aucun réseau)
app.anthropic.Anthropic = FauxClient
app.tv.recuperer_segments = lambda vid: [(float(i), 1.0, f"phrase {i}") for i in range(333)]  # 333 segments


def attendre(tid):
    """Attend la fin du thread de traduction et renvoie l'état."""
    for _ in range(100):
        e = app.TACHES[tid]
        if e.get("fini") or e.get("erreur"):
            return e
        time.sleep(0.05)
    raise AssertionError("délai dépassé")


def lancer(client, corps):
    FauxClient.appels = 0
    r = client.post("/api/lancer", json=corps)
    return r, (attendre(r.get_json()["id"]) if r.status_code == 200 else None)


def main():
    c = app.app.test_client()
    # 1) limite 120 -> 2 appels, 120 segments
    r, e = lancer(c, {"url": "EK32jo7i5LQ", "max": "120"})
    assert r.status_code == 200 and e["total"] == 120 and FauxClient.appels == 2, (e, FauxClient.appels)
    print("OK  max=120 : 120 segments, 2 appels")
    # 2) pas de limite -> 333 segments, 6 appels
    r, e = lancer(c, {"url": "EK32jo7i5LQ"})
    assert e["total"] == 333 and FauxClient.appels == 6, (e, FauxClient.appels)
    print("OK  sans limite : 333 segments, 6 appels")
    # 3) champ vide envoyé par la page -> comme sans limite
    r, e = lancer(c, {"url": "EK32jo7i5LQ", "max": ""})
    assert e["total"] == 333 and FauxClient.appels == 6
    print("OK  max vide : traité comme sans limite")
    # 4) limite plus grande que la vidéo -> toute la vidéo
    r, e = lancer(c, {"url": "EK32jo7i5LQ", "max": "5000"})
    assert e["total"] == 333
    print("OK  max=5000 : plafonné à 333 segments")
    # 5) limite invalide -> 400, AUCUN appel
    for mauvais in ("0", "-3", "abc", "12.5"):
        FauxClient.appels = 0
        r = c.post("/api/lancer", json={"url": "EK32jo7i5LQ", "max": mauvais})
        assert r.status_code == 400 and FauxClient.appels == 0, (mauvais, r.status_code)
    print("OK  max invalide (0, -3, abc, 12.5) : erreur 400, 0 appel")
    # 6) URL invalide -> 400
    r = c.post("/api/lancer", json={"url": "pas une url", "max": "10"})
    assert r.status_code == 400
    print("OK  URL invalide : erreur 400")
    # 7) la page contient le champ de limite
    assert 'id="max"' in c.get("/").get_data(as_text=True) and "max:$('max').value" in c.get("/").get_data(as_text=True)
    print("OK  page : champ « Essai » présent et envoyé")
    print("TOUS LES TESTS PASSENT (aucun appel API réel)")


if __name__ == "__main__":
    main()

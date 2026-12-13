#!/usr/bin/env python3
"""Tableau de bord des projets ZETA (rouge / jaune / vert). Lecture seule, bibliothèque standard.

    python3 scripts/tools/zeta_projets/zeta_projets.py --ouvrir      # http://127.0.0.1:8766

Protections : écoute sur 127.0.0.1 seulement, contrôle de l'en-tête Host, GET uniquement,
aucun réseau sortant, aucune commande exécutée, aucun fichier écrit.
"""
import argparse                                               # options de la ligne de commande
import json                                                   # réponses et configuration
import re                                                     # nom du dossier des journaux
import sys                                                    # chemin d'import
import webbrowser                                             # ouverture facultative du navigateur
from datetime import date                                     # date du jour
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer   # serveur local
from pathlib import Path                                      # chemins

sys.dont_write_bytecode = True                                # pas de __pycache__ : l'outil n'écrit rien
ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI.parents[1]))                       # dossier scripts/
import etats                                                  # noqa: E402
import jetons                                                 # noqa: E402
from zeta_diag_tableau import CSS                             # noqa: E402  même style que zeta-diag

RACINE = ICI.parents[2]                                       # racine du dépôt
LOCAL = Path.home() / ".config" / "zeta-projets" / "local.json"   # hors Git, facultatif
JOURNAUX = Path.home() / ".claude" / "projects"


def configuration():
    return json.loads((ICI / "projets.json").read_text(encoding="utf-8"))


def reglages_locaux():
    """(contenu de local.json, message d'erreur). Fichier absent = aucun réglage."""
    try:
        contenu = json.loads(LOCAL.read_text(encoding="utf-8"))
        if not isinstance(contenu, dict):
            raise ValueError
        return contenu, ""
    except FileNotFoundError:
        return {}, ""
    except (OSError, ValueError):
        return {}, "local.json illisible : priorités et commandes locales ignorées"


def tableau():
    conf, (local, erreur) = configuration(), reglages_locaux()
    fiches = [etats.analyser(RACINE, p, local, conf["projets"], date.today()) for p in conf["projets"]]
    return {"projets": fiches, "chaines": conf["chaines"], "erreur": erreur}


def consommation():
    projets = configuration()["projets"]
    noms = {p["dossier"]: p["nom"] for p in projets}
    formes = {f.upper(): p["nom"] for p in projets for f in [p["nom"], p["dossier"], *p.get("alias", [])]}
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(RACINE))          # nom que Claude Code donne au dossier
    choix = reglages_locaux()[0].get("sessions")           # corrections validées à la main
    return jetons.resumer(JOURNAUX, date.today(), slug, noms, RACINE, formes, choix)


class Handler(BaseHTTPRequestHandler):
    port = 8766

    def _envoyer(self, code, contenu, type_="text/html; charset=utf-8"):
        donnees = contenu.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", type_)
        self.send_header("Content-Length", str(len(donnees)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'")
        self.end_headers()
        self.wfile.write(donnees)

    def do_GET(self):                                         # seule méthode : les autres reçoivent 501
        if self.headers.get("Host", "") not in (f"127.0.0.1:{self.port}", f"localhost:{self.port}"):
            return self._envoyer(403, "Hôte refusé")          # anti DNS-rebinding
        if self.path == "/":
            return self._envoyer(200, (ICI / "page.html").read_text(encoding="utf-8").replace("__CSS__", CSS))
        routes = {"/api/etat": tableau, "/api/jetons": consommation}
        if self.path in routes:
            return self._envoyer(200, json.dumps(routes[self.path](), ensure_ascii=False),
                                 "application/json; charset=utf-8")
        return self._envoyer(404, "Introuvable")

    def log_message(self, *args):                             # pas de journal d'accès bavard
        pass


def main():
    ap = argparse.ArgumentParser(description="Tableau de bord des projets ZETA (lecture seule)")
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--ouvrir", action="store_true", help="ouvre le navigateur par défaut")
    a = ap.parse_args()
    Handler.port = a.port
    url = f"http://127.0.0.1:{a.port}/"
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)   # liaison locale uniquement
    except OSError as e:                                      # port pris : en général l'outil tourne déjà
        if a.ouvrir:
            print(f"Port {a.port} occupé : ouverture de la page ({url})")
            webbrowser.open(url)
            return
        sys.exit(f"Port {a.port} indisponible : {e}")
    print(f"Projets ZETA : {url}   (Ctrl+C pour arrêter)")
    if a.ouvrir:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt.")


if __name__ == "__main__":
    main()

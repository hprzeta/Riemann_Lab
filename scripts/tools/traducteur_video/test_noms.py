#!/usr/bin/env python3
"""Tests de l'étape 4 (nom de base commun AAAAMMJJ_<id>_<titre-court>) — faux client, faux MP3, AUCUN appel réel.

Lancement : env -u ANTHROPIC_API_KEY ./venv/bin/python test_noms.py
"""
import datetime  # dates de test
import os  # chemins
import re  # contrôles
import shutil  # nettoyage
import sys  # chemin d'import
import tempfile  # dossiers jetables
import time  # attente des threads

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp(prefix="zeta_noms_")
os.environ.update({
    "ZETA_JAUGE_FICHIER": os.path.join(TMP, "jauge", "jauge.json"),
    "ZETA_SORTIE_TRANSCRIPTIONS": os.path.join(TMP, "transcr"),
    "ZETA_SORTIE_FICHES": os.path.join(TMP, "fiches"),
    "ZETA_SORTIE_FICHES_PDF": os.path.join(TMP, "pdf"),
    "ANTHROPIC_API_KEY": "FAUSSE-CLE-DE-TEST",  # valeur factice, jamais une vraie clé
})

import app  # noqa: E402
import noms  # noqa: E402
import traduire_video as tv  # noqa: E402

VID = "EK32jo7i5LQ"
DIRS = {"source_en": os.path.join(TMP, "transcr"), "fiche_fr": os.path.join(TMP, "fiches"), "pdf": os.path.join(TMP, "pdf")}
CORPS = ("\n\n## 0. Réponse directe\n1. a\n\n## 1. Rappels\nx\n\n## 2. Développement\ny\n\n## 3. Statuts\n| a | b | c |\n|---|---|---|\n| 1 | 2 | 3 |\n\n"
         "## 4. À retenir\n- z\n\n## 5. Exercices\n1. e\n")


class Ligne:
    def __init__(self, s, d, t):
        self.start, self.duration, self.text = s, d, t


class FauxTranscript(list):
    def __init__(self, n=130):
        super().__init__(Ligne(i * 4.0, 3.5, f"phrase {i}") for i in range(n))
        self.is_generated, self.language_code = False, "en"


class FauxYT:
    def fetch(self, video_id, languages=None, **kw):
        return FauxTranscript()


tv.YouTubeTranscriptApi = FauxYT


class U:
    input_tokens, output_tokens = 1000, 1000


class Bloc:
    type = "text"

    def __init__(self, t):
        self.text = t


class Rep:
    def __init__(self, texte):
        self.content, self.usage, self.stop_reason = [Bloc(texte)], U(), "end_turn"


class FauxClient:
    titre = "Spirales des nombres premiers et π"
    appels = 0

    def __init__(self, **kw):
        self.messages = self

    def create(self, **kw):
        FauxClient.appels += 1
        entree = kw["messages"][0]["content"]
        if "<transcription>" in entree:  # appel « fiche »
            t = f"TITRE: {FauxClient.titre}\n" if FauxClient.titre else ""
            return Rep(t + CORPS)
        ls = [l for l in entree.split("\n") if l.startswith("[")]  # appel « traduction »
        return Rep("\n".join(l.replace("] ", "] FR ", 1) for l in ls))


app.anthropic.Anthropic = FauxClient
app.am.lignes_vers_mp3 = lambda lignes, rappel=None: b"FAUX-MP3-OCTETS"  # pas de synthèse vocale dans les tests


def raz():
    for d in ("jauge", "transcr", "fiches", "pdf"):
        shutil.rmtree(os.path.join(TMP, d), ignore_errors=True)
    FauxClient.titre, FauxClient.appels = "Spirales des nombres premiers et π", 0
    app.TACHES.clear()
    app.FICHES_EN_COURS.clear()


def attendre(tid):
    for _ in range(400):
        e = app.TACHES[tid]
        if e.get("fini") or e.get("erreur"):
            return e
        time.sleep(0.05)
    raise AssertionError("délai dépassé")


def fiche(c, vid=VID):
    r = c.post("/fiche", json={"url": vid})
    assert r.status_code == 200, r.get_json()
    e = attendre(r.get_json()["id"])
    assert e.get("fini"), e
    return e


def ls(d):
    return sorted(os.listdir(DIRS[d])) if os.path.isdir(DIRS[d]) else []


def main():
    c = app.app.test_client()
    jour = datetime.date.today()
    j8 = f"{jour:%Y%m%d}"

    # 1) slug
    cas = {
        "Spirales des nombres premiers en coordonnées polaires, approximations de π et théorème de Dirichlet": "spirales-des-nombres-premiers-en",
        "Hypothèse de Riemann : ζ(s) & zéros": "hypothese-de-riemann-zeta-s-zeros",
        "Théorème de Dirichlet": "theoreme-de-dirichlet",
        "../../etc/passwd": "etc-passwd",
        "!!! ???": "",
        "": "",
        None: "",
        "Á" * 100: "a" * 40,
        "ÉCOLE\nnormale\tsupérieure": "ecole-normale-superieure",
    }
    for entree, attendu in cas.items():
        got = noms.slug(entree)
        assert got == attendu, (entree, got, attendu)
        assert re.fullmatch(r"[a-z0-9-]*", got) and len(got) <= 40
    print("OK  slug : accents, π/ζ, ponctuation, ../ neutralisé, vide, coupe à ≤ 40 sur un mot entier")

    # 2) nom_base : forme, refus des identifiants invalides
    assert noms.nom_base(VID, "Théorème de Dirichlet", jour) == f"{j8}_{VID}_theoreme-de-dirichlet"
    assert noms.nom_base(VID, None, jour) == f"{j8}_{VID}" and noms.nom_base(VID, "???", jour) == f"{j8}_{VID}"
    for mauvais in ("../../x", "court", "a" * 12, "EK32jo7i5L/", "", "EK32jo7i5L\n"):
        try:
            noms.nom_base(mauvais)
            raise AssertionError(f"accepté à tort : {mauvais!r}")
        except ValueError:
            pass
    print("OK  nom_base : AAAAMMJJ_<id>[_<titre>] ; identifiant invalide (../, longueur, /, retour ligne) refusé")

    # 3) fiche : texte EN, fiche FR et PDF partagent la même base ; l'ancien nom provisoire disparaît
    raz()
    e = fiche(c)
    base = f"{j8}_{VID}_spirales-des-nombres-premiers-et-pi"
    assert e["fichiers"] == {"source_en": base + "_en.md", "fiche_fr": base + "_fr.md", "pdf": base + "_fr.pdf"}, e["fichiers"]
    assert ls("source_en") == [base + "_en.md"], ls("source_en")  # pas de _en.md provisoire sans titre
    assert ls("fiche_fr") == [base + "_fr.md"] and ls("pdf") == [base + "_fr.pdf"]
    print(f"OK  fiche : _en.md, _fr.md, _fr.pdf tous nommés {base}…, fichier provisoire retiré")

    # 4) retrouvés par le même id ; id présent dans le frontmatter et le pied de page porte le bon nom
    r = noms.retrouver(VID, DIRS)
    assert all(len(v) == 1 for v in r.values()) and r["source_en"][0][:-6] == r["fiche_fr"][0][:-6] == r["pdf"][0][:-7], r
    for role, d in (("source_en", "transcr"), ("fiche_fr", "fiches")):
        txt = open(os.path.join(TMP, d, r[role][0]), encoding="utf-8").read()
        assert f"id: {VID}\n" in txt and f"Fichier : `{r[role][0]}`" in txt, role
        assert int(re.search(r"— (\d+) lignes\*$", txt.strip()).group(1)) == txt.count("\n"), role
    assert noms.retrouver("AAAAAAAAAAA", DIRS) == {"source_en": [], "fiche_fr": [], "pdf": []}
    print("OK  retrouver(id) : 1 fichier par rôle, même base, id dans le frontmatter, pied de page = nom réel et lignes exactes")

    # 5) transcription gratuite APRÈS la fiche : reprend la base de la fiche (aucun doublon)
    FauxClient.appels = 0
    j = c.post("/transcribe", json={"url": VID}).get_json()
    assert j["fichier"] == base + "_en.md" and ls("source_en") == [base + "_en.md"] and FauxClient.appels == 0, (j["fichier"], ls("source_en"))
    print("OK  /transcribe après une fiche : même base, aucun doublon, 0 appel")

    # 6) transcription SANS fiche : base sans titre
    raz()
    j = c.post("/transcribe", json={"url": VID}).get_json()
    assert j["fichier"] == f"{j8}_{VID}_en.md", j["fichier"]
    print("OK  /transcribe sans fiche : AAAAMMJJ_<id>_en.md")

    # 7) fiche SANS titre dans la réponse : base sans titre, rien de provisoire en trop
    raz()
    FauxClient.titre = None
    e = fiche(c)
    assert e["fichiers"]["fiche_fr"] == f"{j8}_{VID}_fr.md" and ls("source_en") == [f"{j8}_{VID}_en.md"], e["fichiers"]
    print("OK  fiche sans titre : AAAAMMJJ_<id>_fr.md / _en.md / _fr.pdf, aucun fichier en double")

    # 8) base_existante : prend la fiche la plus récente, y compris un ancien nom sans titre
    raz()
    os.makedirs(DIRS["fiche_fr"])
    for n in (f"20261128_{VID}_fr.md", f"20261129_{VID}_vieux-titre_fr.md", f"20261130_{VID}_nouveau-titre_fr.md", "20261201_AAAAAAAAAAA_autre_fr.md"):
        open(os.path.join(DIRS["fiche_fr"], n), "w").close()
    assert noms.base_existante(VID, DIRS["fiche_fr"]) == f"20261130_{VID}_nouveau-titre"
    assert noms.base_existante("BBBBBBBBBBB", DIRS["fiche_fr"]) is None
    print("OK  base_existante : fiche la plus récente de CETTE vidéo (anciens noms sans titre reconnus, autres vidéos ignorées)")

    # 9) traduction : l'état porte l'id et la base (même base que la fiche si elle existe)
    raz()
    r = c.post("/api/lancer", json={"url": VID, "max": "60"})
    e = attendre(r.get_json()["id"])
    assert e["video_id"] == VID and e["base"] == f"{j8}_{VID}", e
    fiche(c)
    r = c.post("/api/lancer", json={"url": VID, "max": "60"})
    e = attendre(r.get_json()["id"])
    assert e["base"] == f"{j8}_{VID}_spirales-des-nombres-premiers-et-pi", e["base"]
    print("OK  traduction : état avec video_id et base (celle de la fiche quand elle existe)")

    # 10) MP3 : nom de téléchargement = base + _fr.mp3 ; id invalide ou absent -> nom générique
    def mp3(corps):
        r = c.post("/api/mp3", json=corps)
        e = attendre(r.get_json()["id"])
        assert e.get("fini"), e
        d = c.get("/api/mp3/" + r.get_json()["id"])
        return d.headers.get("Content-Disposition", ""), d.data
    cd, octets = mp3({"lignes": ["bonjour"], "id": VID})
    assert octets == b"FAUX-MP3-OCTETS" and f'filename={j8}_{VID}_spirales-des-nombres-premiers-et-pi_fr.mp3' in cd, cd
    raz()
    cd, _ = mp3({"lignes": ["bonjour"], "id": VID})  # id valide mais aucune fiche
    assert f"filename={j8}_{VID}_fr.mp3" in cd, cd
    for mauvais in ("../../x", "court", 123, None, "EK32jo7i5L/"):
        cd, _ = mp3({"lignes": ["bonjour"], "id": mauvais})
        assert "filename=traduction_fr.mp3" in cd, (mauvais, cd)
    cd, _ = mp3({"lignes": ["bonjour"]})
    assert "filename=traduction_fr.mp3" in cd
    print("OK  MP3 : <base>_fr.mp3 (avec titre si fiche, sans sinon) ; id invalide/absent : traduction_fr.mp3 ; jamais de nom venu du client")

    # 11) page : id et base transmis, noms des téléchargements, remise à zéro au chargement d'un fichier
    p = c.get("/").get_data(as_text=True)
    for motif in ("let idVideo=null, baseNom=null", "body:JSON.stringify({lignes,id:idVideo})", "$('dsrt').download=baseNom+'_fr.srt'",
                  "$('dmd').download=baseNom+'_fr.md'", "idVideo=null; baseNom=null;"):
        assert motif in p, motif
    print("OK  page : id et base transmis au serveur, .srt/.md/.mp3 nommés par la base, remise à zéro au chargement d'un fichier")

    # 12) aucun préfixe de clé
    for f in ("noms.py", "test_noms.py"):
        assert ("sk-" + "ant-") not in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f), encoding="utf-8").read(), f
    print("OK  aucun préfixe de clé API dans les nouveaux fichiers")
    print("TOUS LES TESTS PASSENT (faux client, faux MP3, aucun appel réel)")


if __name__ == "__main__":
    try:
        main()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)

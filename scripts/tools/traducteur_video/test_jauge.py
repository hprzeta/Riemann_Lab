#!/usr/bin/env python3
"""Tests de la jauge de consommation — `usage` FICTIFS, faux client, AUCUN appel API réel, aucune vraie clé.

Lancement : env -u ANTHROPIC_API_KEY ./venv/bin/python test_jauge.py
Tarifs de test (jauge_tarifs.json) : Fable 8 $/M entrée, 40 $/M sortie ; budget 12 € ; taux 1,0.
  -> 150 000 jetons de sortie Fable = 6,00 € = 50 % du budget.
"""
import json  # lecture du fichier de cumul
import os  # variables d'environnement
import shutil  # nettoyage des dossiers temporaires
import stat  # lecture des droits de fichier
import sys  # chemin d'import
import tempfile  # dossiers jetables
import time  # attente des threads

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp(prefix="zeta_jauge_")
ETAT = os.path.join(TMP, "sous", "dossier", "jauge.json")  # sous-dossiers : teste la création en 700
os.environ["ZETA_JAUGE_FICHIER"] = ETAT
os.environ["ZETA_SORTIE_TRANSCRIPTIONS"] = os.path.join(TMP, "transcr")
os.environ["ANTHROPIC_API_KEY"] = "FAUSSE-CLE-DE-TEST"  # valeur factice, jamais une vraie clé

import app  # noqa: E402
import jauge  # noqa: E402

M = "claude-fable-5-2"


def remise_a_zero():
    shutil.rmtree(os.path.join(TMP, "sous"), ignore_errors=True)


def pct_apres(sortie):
    remise_a_zero()
    jauge.enregistrer_usage(M, 0, sortie)
    return jauge.etat()


def main():
    # 1) coût : 100 000 entrée + 50 000 sortie = 0,8 + 2,0 = 2,8 €
    c, connu = jauge.cout_eur(M, 100_000, 50_000)
    assert abs(c - 2.8) < 1e-9 and connu, c
    print("OK  coût : 100k entrée + 50k sortie Fable = 2,80 €")

    # 2) 50 % : exactement 50,0 % = vert ; un peu au-dessus = orange
    e = pct_apres(150_000)
    assert e["pct"] == 50.0 and e["couleur"] == "vert" and abs(e["depense_eur"] - 6.0) < 1e-9, e
    assert pct_apres(149_700)["couleur"] == "vert"
    assert pct_apres(150_300)["couleur"] == "orange"
    print("OK  50 % : 49,9 % vert · 50,0 % vert · 50,1 % orange")

    # 3) 80 % : orange jusqu'à 80, rouge ensuite
    assert pct_apres(239_700)["couleur"] == "orange"
    assert pct_apres(240_300)["couleur"] == "rouge"
    print("OK  80 % : 79,9 % orange · 80,1 % rouge")

    # 4) 100 % : la vérification lève BudgetAtteint sans confirmation, passe avec
    e = pct_apres(300_000)
    assert e["pct"] == 100.0 and e["couleur"] == "rouge"
    try:
        jauge.verifier(False)
        raise AssertionError("aurait dû refuser à 100 %")
    except jauge.BudgetAtteint as ex:
        assert "estimation locale" in str(ex)
    jauge.verifier(True)
    pct_apres(299_000)
    jauge.verifier(False)  # 99,7 % : pas de blocage
    print("OK  100 % : refus sans confirmation, accepté avec ; 99,7 % non bloqué")

    # 5) recalibrage : l'écart corrige le cumul (taux 1,0)
    pct_apres(150_000)  # 6,00 € estimés
    e = jauge.recalibrer(7.5)
    assert abs(e["depense_eur"] - 7.5) < 1e-9 and e["pct"] == 62.5, e
    e = jauge.recalibrer(3)  # correction vers le bas
    assert abs(e["depense_eur"] - 3.0) < 1e-9, e
    hist = json.load(open(ETAT))["recalibrages"]
    assert len(hist) == 2 and hist[0]["console_usd"] == 7.5 and abs(hist[0]["ecart_eur"] - 1.5) < 1e-9, hist
    for mauvais in (-1, float("nan"), float("inf"), "abc", None, True):
        try:
            jauge.recalibrer(mauvais)
            raise AssertionError(f"accepté à tort : {mauvais!r}")
        except ValueError:
            pass
    print("OK  recalibrage : 6 € -> 7,50 € -> 3,00 € ; historique gardé ; montants invalides refusés")

    # 6) taux USD->EUR réglable (fichier de tarifs de test à 0,9)
    t = json.load(open(jauge.chemin_tarifs()))
    t["taux_usd_eur"] = 0.9
    chemin_t = os.path.join(TMP, "tarifs09.json")
    json.dump(t, open(chemin_t, "w"))
    os.environ["ZETA_JAUGE_TARIFS"] = chemin_t
    remise_a_zero()
    assert abs(jauge.recalibrer(10)["depense_eur"] - 9.0) < 1e-9
    c, _ = jauge.cout_eur(M, 0, 1_000_000)
    assert abs(c - 36.0) < 1e-9, c  # 40 $ x 0,9
    del os.environ["ZETA_JAUGE_TARIFS"]
    print("OK  taux réglable : 10 US$ -> 9,00 € ; 1 M jetons de sortie = 36 €")

    # 7) modèle sans tarif : tarif le plus élevé appliqué + avertissement (jamais de sous-estimation)
    remise_a_zero()
    jauge.enregistrer_usage("modele-inconnu", 0, 1_000_000)
    e = jauge.etat()
    assert abs(e["depense_eur"] - 40.0) < 1e-9 and "modele-inconnu" in e["avertissement"], e
    print("OK  modèle sans tarif : tarif prudent (le plus cher) + avertissement")

    # 8) fichier de cumul : hors dépôt, hors ~/.config/zeta, droits 600 / 700, atomique
    remise_a_zero()
    jauge.enregistrer_usage(M, 10, 10)
    assert stat.S_IMODE(os.stat(ETAT).st_mode) == 0o600
    assert stat.S_IMODE(os.stat(os.path.dirname(ETAT)).st_mode) == 0o700
    assert not [f for f in os.listdir(os.path.dirname(ETAT)) if f.endswith(".tmp")]
    saved = os.environ.pop("ZETA_JAUGE_FICHIER")
    defaut = jauge.chemin_etat()
    os.environ["ZETA_JAUGE_FICHIER"] = saved
    assert ".local/share/zeta-traducteur" in defaut and "/.config/zeta" not in defaut, defaut
    assert not defaut.startswith(os.path.expanduser("~/projet_zeta")), defaut
    print("OK  cumul : fichier 600, dossier 700, aucun .tmp ; défaut hors dépôt et hors ~/.config/zeta")

    # 9) fichier illisible : mis de côté, jamais écrasé
    open(ETAT, "w").write("{pas du json")
    assert jauge.etat()["depense_eur"] == 0.0
    assert [f for f in os.listdir(os.path.dirname(ETAT)) if ".corrompu-" in f]
    print("OK  fichier corrompu : conservé (.corrompu-…) et état remis à zéro")

    # 10) intégration : faux client avec `usage`, 333 segments = 6 appels
    class U:
        def __init__(self, i, o):
            self.input_tokens, self.output_tokens = i, o

    class Bloc:
        type = "text"

        def __init__(self, t):
            self.text = t

    class Rep:
        def __init__(self, entree, usage):
            ls = [l for l in entree.split("\n") if l.startswith("[")]
            self.content = [Bloc("\n".join(l.replace("] ", "] FR ", 1) for l in ls))]
            self.usage = usage

    class Faux:
        appels, sortie = 0, 2000

        def __init__(self):
            self.messages = self

        def create(self, **kw):
            Faux.appels += 1
            return Rep(kw["messages"][0]["content"], U(1000, Faux.sortie))

    app.anthropic.Anthropic = Faux
    app.tv.recuperer_segments = lambda v: [(float(i), 1.0, f"phrase {i}") for i in range(333)]
    cl = app.app.test_client()

    def attendre(tid):
        for _ in range(200):
            e = app.TACHES[tid]
            if e.get("fini") or e.get("erreur"):
                return e
            time.sleep(0.05)
        raise AssertionError("délai")

    remise_a_zero()
    Faux.appels = 0
    r = cl.post("/api/lancer", json={"url": "EK32jo7i5LQ"})
    e = attendre(r.get_json()["id"])
    s = jauge.etat()
    attendu = 6 * (1000 * 8 + 2000 * 40) / 1e6
    assert Faux.appels == 6 and s["appels"] == 6 and abs(s["depense_eur"] - attendu) < 1e-9, (Faux.appels, s)
    assert e.get("fini"), e
    print(f"OK  intégration : 6 appels, usage lu à chaque appel, cumul {s['depense_eur']:.4f} € (attendu {attendu:.4f})")

    # 11) à 100 % : /api/lancer refuse (409) sans confirmation stricte ; accepte avec confirme=true
    remise_a_zero()
    jauge.recalibrer(12)
    Faux.appels = 0
    r = cl.post("/api/lancer", json={"url": "EK32jo7i5LQ"})
    assert r.status_code == 409 and r.get_json()["confirmation_requise"] is True and Faux.appels == 0
    for faux in ("true", 1, "oui"):
        r = cl.post("/api/lancer", json={"url": "EK32jo7i5LQ", "confirme": faux})
        assert r.status_code == 409 and Faux.appels == 0, faux  # seul le booléen vrai compte
    r = cl.post("/api/lancer", json={"url": "EK32jo7i5LQ", "confirme": True})
    assert r.status_code == 200
    attendre(r.get_json()["id"])
    assert Faux.appels == 6
    print("OK  100 % : 409 sans confirmation (0 appel), \"true\"/1/\"oui\" refusés, confirme=true accepté")

    # 12) en cours de route : le dépassement de 100 % stoppe AVANT l'appel suivant
    remise_a_zero()
    jauge.recalibrer(11.9)
    Faux.appels, Faux.sortie = 0, 10_000  # ~0,41 € par lot : le lot 1 fait passer au-dessus de 100 %
    r = cl.post("/api/lancer", json={"url": "EK32jo7i5LQ"})
    e = attendre(r.get_json()["id"])
    assert Faux.appels == 1 and "BudgetAtteint" in e.get("erreur", "") and not e.get("fini"), (Faux.appels, e)
    print("OK  en cours de traduction : arrêt avant le 2e appel (1 seul appel), message « BudgetAtteint »")
    Faux.sortie = 2000

    # 13) routes /api/jauge et /api/jauge/recalibrer
    j = cl.get("/api/jauge").get_json()
    assert j["libelle"] == "estimation locale" and "couleur" in j and "pct" in j
    assert cl.post("/api/jauge/recalibrer", json={"console_usd": 2}).status_code == 200
    for mauvais in ({"console_usd": -5}, {"console_usd": "x"}, {}, {"console_usd": True}):
        assert cl.post("/api/jauge/recalibrer", json=mauvais).status_code == 400, mauvais
    print("OK  routes : /api/jauge (« estimation locale ») ; recalibrage invalide -> 400")

    # 14) page : barre, bouton Recalibrer, confirmation à 100 %, libellé
    p = cl.get("/").get_data(as_text=True)
    for motif in ('id="jrempli"', 'id="jrec"', 'id="jok"', "Continuer quand même", "confirme:confirmeBudget", "Estimation locale"):
        assert motif in p, motif
    print("OK  page : barre, Recalibrer, « Continuer quand même », libellé « estimation locale »")

    # 15) aucun secret dans les fichiers de la jauge
    for f in ("jauge.py", "jauge_tarifs.json", "test_jauge.py"):
        txt = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f), encoding="utf-8").read()
        assert ("sk-" + "ant-") not in txt, f  # chaîne coupée : le test ne se contient pas lui-même
    print("OK  aucun préfixe de clé API dans les fichiers de la jauge")
    print("TOUS LES TESTS PASSENT (usage fictifs, aucun appel API réel)")


if __name__ == "__main__":
    try:
        main()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)  # nettoie les dossiers temporaires

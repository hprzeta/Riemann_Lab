#!/usr/bin/env python3
"""Jauge locale de consommation de l'API : une ESTIMATION, jamais la facture de la Console.

- Coût = jetons (lus dans `usage` de chaque réponse) x tarif du fichier jauge_tarifs.json.
- Cumul dans un petit JSON HORS du dépôt et HORS de ~/.config/zeta/ (copié chez Proton sans chiffrement) :
  par défaut ~/.local/share/zeta-traducteur/jauge.json (droits 600).
- Aucune clé API ici : ce module ne lit ni n'écrit jamais de secret.
"""
import datetime  # horodatage des recalibrages
import json  # lecture/écriture du cumul et des tarifs
import math  # contrôle des montants saisis
import os  # chemins et variables d'environnement
import tempfile  # écriture atomique du cumul
import threading  # verrou : plusieurs tâches peuvent enregistrer en même temps

DOSSIER = os.path.dirname(os.path.abspath(__file__))  # dossier de ce module
VERROU = threading.Lock()  # protège la lecture-modification-écriture du cumul
LIBELLE = "estimation locale"  # la jauge se présente toujours ainsi


class BudgetAtteint(Exception):
    """Le budget est atteint (100 %) : un nouvel appel API exige une confirmation explicite."""


def chemin_tarifs() -> str:
    """Fichier de tarifs (surchargeable par ZETA_JAUGE_TARIFS pour les tests)."""
    return os.environ.get("ZETA_JAUGE_TARIFS") or os.path.join(DOSSIER, "jauge_tarifs.json")


def chemin_etat() -> str:
    """Fichier du cumul (surchargeable par ZETA_JAUGE_FICHIER) : hors dépôt, hors ~/.config/zeta/."""
    return os.environ.get("ZETA_JAUGE_FICHIER") or os.path.expanduser("~/.local/share/zeta-traducteur/jauge.json")


def charger_tarifs() -> dict:
    """Lit la configuration (tarifs, taux, budget, seuils)."""
    with open(chemin_tarifs(), encoding="utf-8") as f:
        return json.load(f)


def _etat_initial() -> dict:
    return {
        "avant_jauge_eur": 0.0,  # dépensé avant la jauge + corrections de recalibrage (peut être négatif)
        "total_estime_eur": 0.0,  # cumul des coûts estimés depuis la jauge
        "appels": 0, "jetons_entree": 0, "jetons_sortie": 0,
        "recalibrages": [],  # historique des alignements sur la Console
        "modeles_sans_tarif": [],  # modèles vus sans tarif connu (coût prudent appliqué)
        "maj": None,
    }


def _lire() -> dict:
    """Lit le cumul ; fichier absent = état initial (sans rien créer) ; fichier illisible = mis de côté."""
    chemin = chemin_etat()
    base = _etat_initial()
    if not os.path.exists(chemin):
        return base
    try:
        with open(chemin, encoding="utf-8") as f:
            base.update(json.load(f))
        return base
    except (json.JSONDecodeError, OSError):
        os.replace(chemin, chemin + ".corrompu-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))  # gardé, jamais écrasé
        return _etat_initial()


def _ecrire(etat: dict) -> None:
    """Écriture atomique, droits 600, dossier 700."""
    chemin = chemin_etat()
    dossier = os.path.dirname(chemin)
    os.makedirs(dossier, mode=0o700, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=dossier, prefix=".jauge_", suffix=".tmp")
    try:
        os.fchmod(fd, 0o600)  # lisible par le propriétaire seul
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(etat, f, ensure_ascii=False, indent=2)
        os.replace(tmp, chemin)  # remplacement atomique
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def cout_eur(modele: str, entree: int, sortie: int, tarifs: dict = None):
    """Coût estimé en € d'un appel ; renvoie (coût, tarif_connu). Modèle inconnu : tarif le plus élevé (prudent)."""
    t = tarifs or charger_tarifs()
    m = t["modeles"].get(modele)
    connu = m is not None
    if not connu:  # on ne sous-estime jamais : le plus cher du fichier
        m = max(t["modeles"].values(), key=lambda x: x["entree_usd_par_million"] + x["sortie_usd_par_million"])
    usd = (entree * m["entree_usd_par_million"] + sortie * m["sortie_usd_par_million"]) / 1_000_000
    return usd * t["taux_usd_eur"], connu


def enregistrer_usage(modele: str, entree: int, sortie: int) -> float:
    """Ajoute le coût d'un appel au cumul ; renvoie ce coût en €."""
    entree, sortie = int(entree or 0), int(sortie or 0)
    with VERROU:
        t = charger_tarifs()
        cout, connu = cout_eur(modele, entree, sortie, t)
        e = _lire()
        e["total_estime_eur"] += cout
        e["appels"] += 1
        e["jetons_entree"] += entree
        e["jetons_sortie"] += sortie
        if not connu and modele not in e["modeles_sans_tarif"]:
            e["modeles_sans_tarif"].append(modele)
        e["maj"] = datetime.datetime.now().isoformat(timespec="seconds")
        _ecrire(e)
    return cout


def couleur(pct: float, t: dict) -> str:
    """Vert jusqu'à 50 %, orange jusqu'à 80 %, rouge ensuite (seuils du fichier de configuration)."""
    if pct <= t["seuils"]["orange_pct"]:
        return "vert"
    if pct <= t["seuils"]["rouge_pct"]:
        return "orange"
    return "rouge"


def etat() -> dict:
    """État affichable : dépensé, budget, pourcentage, couleur, libellé « estimation locale »."""
    t = charger_tarifs()
    e = _lire()
    depense = e["avant_jauge_eur"] + e["total_estime_eur"]
    pct = 100.0 * depense / t["budget_eur"]
    res = {
        "budget_eur": t["budget_eur"], "depense_eur": round(depense, 4), "pct": round(pct, 1),
        "couleur": couleur(pct, t), "libelle": LIBELLE, "taux_usd_eur": t["taux_usd_eur"],
        "avant_jauge_eur": round(e["avant_jauge_eur"], 4), "total_estime_eur": round(e["total_estime_eur"], 4),
        "appels": e["appels"], "tarifs_statut": t["statut"], "maj": e["maj"],
    }
    if e["modeles_sans_tarif"]:
        res["avertissement"] = "modèle sans tarif connu : " + ", ".join(e["modeles_sans_tarif"]) + " (tarif prudent appliqué)"
    return res


def recalibrer(console_usd: float) -> dict:
    """Aligne la jauge sur le montant lu dans la Console (en US$) : l'écart corrige le cumul."""
    if isinstance(console_usd, bool) or not isinstance(console_usd, (int, float)) or not math.isfinite(console_usd) or console_usd < 0:
        raise ValueError("Montant invalide : un nombre ≥ 0 est attendu.")
    with VERROU:
        t = charger_tarifs()
        e = _lire()
        cible = console_usd * t["taux_usd_eur"]  # montant Console converti en €
        ecart = cible - (e["avant_jauge_eur"] + e["total_estime_eur"])
        e["avant_jauge_eur"] += ecart  # après correction : dépense = montant Console
        e["recalibrages"].append({
            "date": datetime.datetime.now().isoformat(timespec="seconds"),
            "console_usd": console_usd, "taux": t["taux_usd_eur"], "ecart_eur": round(ecart, 4),
        })
        e["maj"] = e["recalibrages"][-1]["date"]
        _ecrire(e)
    return etat()


def verifier(confirme: bool = False) -> None:
    """À appeler avant tout appel API : lève BudgetAtteint à 100 % sans confirmation explicite."""
    s = etat()
    if s["pct"] >= 100 and not confirme:
        raise BudgetAtteint(
            f"Budget atteint ({s['depense_eur']:.2f} € sur {s['budget_eur']} €, {LIBELLE}). "
            "Confirme explicitement pour continuer."
        )

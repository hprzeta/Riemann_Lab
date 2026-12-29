"""Test isolé du détail workers (zeta_run_progress.py) : phase de scan, zéros comptés, PC2 inutilisé.

Lancer depuis la racine du dépôt :  python3 -I test_detail_scan.py chemin/vers/scripts/zeta_run_progress.py
Le module complet n'est pas importé (il lit un fichier d'adresses locales à l'import) :
seules les fonctions utiles sont extraites par ast et exécutées avec un faux écran curses.
"""
import ast
import re
import sys
import os
import curses

SRC = sys.argv[1] if len(sys.argv) > 1 else "scripts/zeta_run_progress.py"
tree = ast.parse(open(SRC, encoding="utf-8").read())

NOMS_FONCTIONS = {"tail_lines", "parse_scan_progress", "jetons_workers", "separer_rescans",
                  "jetons_scan", "envelopper", "dessiner_detail"}
NOMS_CONSTANTES = {"SCAN_RE", "LOG_RE", "RESCAN_BASE"}

ns = {"re": re, "os": os, "curses": None}
blocs = []
for noeud in tree.body:
    if isinstance(noeud, ast.FunctionDef) and noeud.name in NOMS_FONCTIONS:
        blocs.append(noeud)
    elif isinstance(noeud, ast.Assign) and any(getattr(t, "id", None) in NOMS_CONSTANTES for t in noeud.targets):
        blocs.append(noeud)
exec(compile(ast.Module(body=blocs, type_ignores=[]), SRC, "exec"), ns)

# faux module curses : couleurs et attributs sans effet
class _Curses:
    A_BOLD = 0
    def color_pair(self, n):
        return n
ns["curses"] = _Curses()
ns["PAIR"] = {"fg": 6, "pc1": 1, "pc2": 2}


class FauxEcran:
    def __init__(self):
        self.lignes = {}
    def addstr(self, y, x, texte, attr=0):
        self.lignes.setdefault(y, "")
        self.lignes[y] = self.lignes[y].ljust(x) + texte
    def texte(self):
        return [self.lignes[y] for y in sorted(self.lignes)]


def rendu(groupes, w=120):
    ecran = FauxEcran()
    fin = ns["dessiner_detail"](ecran, 0, 60, w, groupes)
    return ecran.texte(), fin


def log_temp(contenu, nom):
    chemin = os.path.join(os.environ.get("TMPDIR", "/tmp"), nom)
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(contenu)
    return chemin


ECHECS = []


def verifier(nom, condition, detail=""):
    print(("OK   " if condition else "ECHEC") + " " + nom + ("" if condition else " -> " + detail))
    if not condition:
        ECHECS.append(nom)


# 1. Phase de scan : 3 workers, aucune ligne « zéro »
log_scan = "\n".join([
    "  [Worker 0] scan 22% à t=522786.09 — 27919.0s",
    "  [Worker 1] scan 7% à t=2789722.01 — 34445.4s",
    "  [Worker 2] scan 5% à t=5074256.77 — 31893.6s",
    "  [Worker 2] scan 9% à t=5174256.77 — 32000.0s",   # le plus récent doit gagner
])
p = log_temp(log_scan, "scan_test.log")
scans = ns["parse_scan_progress"](p)
txt, _ = rendu([("PC1", {}, {}, 1, scans), ("PC2", {}, {}, 2, None)])
verifier("scan : pourcentages affichés", any("W0:scan 22%" in l for l in txt), str(txt))
verifier("scan : valeur la plus récente par worker", any("W2:scan 9%" in l for l in txt), str(txt))
verifier("scan : jamais « PC1: » vide", not any(l.strip() == "PC1:" for l in txt), str(txt))
verifier("PC2 inutilisé : message dédié", any("PC2: non utilisé pour ce run" in l for l in txt), str(txt))

# 2. Zéros déjà comptés : le rendu historique doit être inchangé
w1 = {0: (1000, 1000.0, 300.0), 1: (2000, 2000.0, 310.0)}
txt2, _ = rendu([("PC1", w1, {}, 1, {0: 99, 1: 99}), ("PC2", {}, {}, 2, None)])
verifier("zéros : jetons « W0:#1000 » conservés", any("W0:#1000" in l for l in txt2), str(txt2))
verifier("zéros : pas de libellé de scan", not any("scan" in l for l in txt2), str(txt2))

# 3. Log présent sans aucune ligne de scan
p3 = log_temp("rien d'utile\n", "vide_test.log")
txt3, _ = rendu([("PC1", {}, {}, 1, ns["parse_scan_progress"](p3))])
verifier("sans ligne de scan : message explicite", any("pas de % disponible" in l for l in txt3), str(txt3))

# 4. Retour à la ligne : aucun jeton coupé
jetons = ns["jetons_scan"]({i: 10 + i for i in range(12)})
lignes = ns["envelopper"]("PC1: ", jetons, 40)
verifier("envelopper : tous les jetons présents",
         all(j in " ".join(lignes) for j in jetons), str(lignes))
verifier("envelopper : lignes <= largeur (sauf préfixe court)", all(len(l) <= 48 for l in lignes), str(lignes))

print()
print("RÉSULTAT :", "tous les tests passent" if not ECHECS else f"{len(ECHECS)} échec(s) : {ECHECS}")
sys.exit(1 if ECHECS else 0)

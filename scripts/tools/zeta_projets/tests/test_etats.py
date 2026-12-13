"""Tests de la lecture des états et des couleurs (python3 -m unittest discover -s tests)."""
import sys, tempfile, unittest
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True                                  # aucun __pycache__ dans le dépôt
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))    # dossier de l'outil
import etats                                                    # noqa: E402

JOUR = date(2026, 12, 13)                                       # « aujourd'hui » figé pour les tests
TABLE = """## Reste ouvert
| N° | Point | Statut |
|---|---|---|
| R1 | Coller les instructions | 🟢 fait le 21/11 |
| R2 | Trancher D3 | à décider |
"""


class Lignes(unittest.TestCase):            # la fonction à écrire par hprzeta
    def test_ouvertes(self):
        for l in ("| R2 | Trancher D3 | à décider |", "- Corriger le point n°9.",
                  "| R4 | 🟢 docs copiés ; 🟡 valeurs à remplacer |"):
            self.assertTrue(etats.ligne_est_ouverte(l), l)

    def test_closes(self):
        for l in ("| R1 | Instructions | 🟢 fait le 21/11 |", "| R3 | Ménage : 🟢 terminé |",
                  "Fermés le 22/11 : R17, R22.", "- Rien.", "Aucun.", "| R9 | Jeton | clos |"):
            self.assertFalse(etats.ligne_est_ouverte(l), l)


class Section(unittest.TestCase):
    def test_section_absente(self):
        self.assertIsNone(etats.points_de_la_section("# ETAT\n## Autre chose\n- à faire\n"))

    def test_tableau_sans_entete(self):
        self.assertEqual(len(etats.points_de_la_section(TABLE)), 2)          # ni en-tête ni séparateur

    def test_tableau_vide(self):
        vide = "## Reste ouvert\n| N° | Point | Statut |\n|---|---|---|\n"
        self.assertEqual(etats.points_de_la_section(vide), [])

    def test_puces_paragraphe_et_pied(self):
        txt = ("## Reste ouvert (au 12/12)\n- un\n  suite du un\n- deux\n\nUn paragraphe.\n"
               "\n---\n*ETAT.md · MAJ 2026-12-12 · 9 lignes*\n## Après\n- hors section\n")
        self.assertEqual(etats.points_de_la_section(txt), ["- un suite du un", "- deux", "Un paragraphe."])

    def test_dates_de_pied(self):
        for pied, attendu in (("<sub>Mis à jour le 2026-12-12 · 41 lignes</sub>", date(2026, 12, 12)),
                              ("*x.md · MAJ 2026-11-21 · 60 lignes*", date(2026, 11, 21)),
                              ("Mis à jour le 2026-12-08 — hprzeta", date(2026, 12, 8)),
                              ("aucune date", None)):
            self.assertEqual(etats.date_de_pied("# T\n" + pied), attendu)


class Couleurs(unittest.TestCase):
    def test_blanc(self):
        self.assertEqual(etats.couleur(None, JOUR, None, JOUR), "n")            # section absente
        self.assertEqual(etats.couleur(None, JOUR, "urgent", JOUR), "n")        # règle 1 avant la 2

    def test_rouge(self):
        self.assertEqual(etats.couleur(["- 🔴 panne"], JOUR, None, JOUR), "r")
        self.assertEqual(etats.couleur([], JOUR, "forcé", JOUR), "r")

    def test_jaune(self):
        self.assertEqual(etats.couleur(["- x"], JOUR, None, JOUR), "j")
        self.assertEqual(etats.couleur([], date(2026, 11, 28), None, JOUR), "j")   # 15 jours
        self.assertEqual(etats.couleur([], None, None, JOUR), "j")                 # sans date : à relire

    def test_vert(self):
        self.assertEqual(etats.couleur([], date(2026, 11, 29), None, JOUR), "v")   # 14 jours pile


class Projet(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.racine = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def ecrire(self, rel, texte):
        chemin = self.racine / rel
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(texte, encoding="utf-8")

    def test_le_pied_le_plus_recent_gagne_et_les_bak_sont_ignores(self):
        self.ecrire("pdf/tools/ETAT_TOOLS_ZETA.md", "Mis à jour le 2026-11-01")
        self.ecrire("claude/ETAT_TOOLS_ZETA_20261128.md", "Mis à jour le 2026-11-28")
        self.ecrire("pdf/tools/ETAT_TOOLS_ZETA.md.bak-20261212", "Mis à jour le 2026-12-12")
        chemin = etats.fichier_etat(self.racine, {"nom": "TOOLS", "dossier": "tools"})
        self.assertEqual(chemin.name, "ETAT_TOOLS_ZETA_20261128.md")

    def test_valeurs_masquees(self):
        ip = ".".join(["192", "168", "1", "42"])                 # fabriquée : pas d'adresse dans le dépôt
        self.ecrire("pdf/hr/ETAT_HR_ZETA.md", f"## Reste ouvert\n- joindre {ip}\nMis à jour le 2026-12-12\n")
        p = etats.analyser(self.racine, {"nom": "HR", "dossier": "hr"}, {}, ["HR"], JOUR)
        self.assertNotIn(ip, str(p))

    def test_commandes_jamais_tirees_du_fichier_etat(self):
        self.ecrire("pdf/hr/ETAT_HR_ZETA.md", "## Reste ouvert\n- lancer `rm -rf /`\n")
        p = etats.analyser(self.racine, {"nom": "HR", "dossier": "hr"}, {}, ["HR"], JOUR)
        self.assertEqual([c["commande"] for c in p["commandes"]], ["code ~/projet_zeta/pdf/hr/ETAT_HR_ZETA.md"])

    def test_citations_seulement_formes_completes(self):
        noms = [{"nom": n} for n in ("SITE", "RESEAU", "IA", "DEBUG", "SKILLS")]
        txt = "Le site est en debug. Voir SITE ZETA, RÉSEAU ZETA et ETAT_SKILLS_ZETA.md ; ZETA-DEBUG."
        self.assertEqual(etats.citations(txt, "DEBUG", noms), ["SITE", "RESEAU", "SKILLS"])


if __name__ == "__main__":
    unittest.main()

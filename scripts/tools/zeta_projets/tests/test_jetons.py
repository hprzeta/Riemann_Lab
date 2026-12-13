"""Tests du comptage des jetons (aucune conversation réelle : journaux fabriqués)."""
import json, sys, tempfile, unittest
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import jetons                                                   # noqa: E402

JOUR = date(2026, 12, 13)


def ligne(ident, jour="2026-12-13", modele="modele-a", entree=1, sortie=2, ecr=3, lec=4):
    return json.dumps({"timestamp": f"{jour}T12:00:00.000Z", "message": {
        "id": ident, "model": modele, "content": "SECRET-DE-CONVERSATION", "usage": {
            "input_tokens": entree, "output_tokens": sortie,
            "cache_creation_input_tokens": ecr, "cache_read_input_tokens": lec}}})


class Base(unittest.TestCase):
    """Dossier de journaux temporaire."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def ecrire(self, rel, *lignes):
        chemin = self.base / rel
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")

class Jetons(Base):
    def resume(self):
        return jetons.resumer(self.base, JOUR, slug="-r-zeta", noms={"telandroid": "TELANDROID"})

    def test_un_identifiant_compte_une_fois_meme_entre_fichiers(self):
        self.ecrire("-r-zeta/s1.jsonl", ligne("m1"), ligne("m1"), "ligne illisible", '{"type":"user"}')
        self.ecrire("-r-zeta/s2.jsonl", ligne("m1"), ligne("m2"))
        total = self.resume()["total"]
        self.assertEqual((total["entree"], total["sortie"], total["ecriture"], total["lecture"]), (2, 4, 6, 8))

    def test_sept_jours_et_sous_agents(self):
        self.ecrire("-r-zeta/s1.jsonl", ligne("m1", "2026-12-07"), ligne("vieux", "2026-12-06"))
        self.ecrire("-r-zeta/s1/subagents/a.jsonl", ligne("m2"))
        r = self.resume()
        self.assertEqual(len(r["jours"]), 7)
        self.assertEqual(r["total"]["entree"], 2)               # « vieux » hors fenêtre
        self.assertEqual(len(r["sessions"]), 1)                 # le sous-agent rejoint sa session

    def test_projet_attribue_seulement_si_sur(self):
        self.ecrire("-r-zeta/s1.jsonl", ligne("m1"))
        self.ecrire("-r-zeta-pdf-telandroid/s2.jsonl", ligne("m2"))
        projets = {s["session"]: s["projet"] for s in self.resume()["sessions"]}
        self.assertEqual(projets, {"s1": "non attribué", "s2": "TELANDROID"})

    def test_jamais_de_contenu_et_modele_factice_ignore(self):
        self.ecrire("-r-zeta/s1.jsonl", ligne("m1"), ligne("m2", modele="<synthetic>"))
        r = self.resume()
        self.assertNotIn("SECRET-DE-CONVERSATION", json.dumps(r))
        self.assertEqual([m["modele"] for m in r["modeles"]], ["modele-a"])


def ecrit(ident, chemin, outil="Write", bloc=None, avec_usage=True):
    """Ligne de journal contenant un appel d'outil ; « ident » peut se répéter sur plusieurs lignes."""
    objet = json.loads(ligne(ident))
    objet["message"]["content"] = [{"type": "tool_use", "id": bloc or f"t-{chemin}", "name": outil,
                                    "input": {"file_path": chemin, "content": "SECRET-DE-CONVERSATION"}}]
    if not avec_usage:
        del objet["message"]["usage"]
    return json.dumps(objet)


class Rattachement(Base):
    FORMES = {"SITE": "SITE", "TOOLS": "TOOLS", "BACKUP": "BACKUP", "MONITO": "MONITO & UPDATE"}
    DOSSIERS = {"site": "SITE", "tools": "TOOLS", "backup": "BACKUP", "telandroid": "TELANDROID"}

    def projet(self, *lignes, dossier="-r-zeta"):
        self.ecrire(f"{dossier}/s.jsonl", *lignes)
        r = jetons.resumer(self.base, JOUR, "-r-zeta", self.DOSSIERS, racine="/r/zeta", formes=self.FORMES)
        return r["sessions"][0]["projet"]

    def test_regle1_handoff_gagne_sur_le_nombre(self):
        self.assertEqual(self.projet(ecrit("a", "/r/zeta/pdf/site/x.md"), ecrit("b", "/r/zeta/pdf/site/y.md"),
                                     ecrit("c", "/ailleurs/HANDOFF_TOOLS_20261213.md")), "TOOLS")

    def test_regle1_alias_et_deux_handoffs(self):
        self.assertEqual(self.projet(ecrit("a", "/x/HANDOFF_MONITO_20261213.md")), "MONITO & UPDATE")
        self.assertEqual(self.projet(ecrit("a", "/x/HANDOFF_SITE_1.md"), ecrit("b", "/x/HANDOFF_TOOLS_1.md"),
                                     ecrit("c", "/r/zeta/md/backup/n.md")), "BACKUP")

    def test_regle2_dossier_le_plus_ecrit(self):
        self.assertEqual(self.projet(ecrit("a", "/r/zeta/md/backup/1.md", "Edit"),
                                     ecrit("b", "/r/zeta/pdf/backup/2.md"),
                                     ecrit("c", "/r/zeta/pdf/site/3.md")), "BACKUP")

    def test_regle3_dossier_de_lancement(self):
        self.assertEqual(self.projet(ligne("a"), dossier="-r-zeta-pdf-telandroid"), "TELANDROID")

    def test_regle4_egalite_ou_rien(self):
        self.assertEqual(self.projet(ecrit("a", "/r/zeta/pdf/site/1.md"), ecrit("b", "/r/zeta/pdf/tools/2.md")),
                         "non attribué")

    def test_identifiant_sur_plusieurs_lignes(self):
        self.assertEqual(self.projet(ligne("a"), ecrit("a", "/r/zeta/pdf/site/1.md", avec_usage=False),
                                     ecrit("a", "/r/zeta/pdf/tools/2.md"), ecrit("a", "/r/zeta/pdf/tools/3.md")),
                         "TOOLS")

    def test_sous_agent(self):
        self.ecrire("-r-zeta/s/subagents/a.jsonl", ecrit("z", "/r/zeta/pdf/backup/1.md"))
        self.assertEqual(self.projet(ligne("a")), "BACKUP")

    def test_rapport_de_session_ignore(self):
        self.assertEqual(self.projet(ecrit("a", "/r/zeta/pdf/site/maj/RAPPORT_SESSION_20261213_1200.md")),
                         "non attribué")

    def test_aucun_chemin_dans_la_reponse(self):
        self.ecrire("-r-zeta/s.jsonl", ecrit("a", "/r/zeta/pdf/site/CHEMIN-PRIVE.md"))
        r = jetons.resumer(self.base, JOUR, "-r-zeta", self.DOSSIERS, racine="/r/zeta", formes=self.FORMES)
        for interdit in ("CHEMIN-PRIVE", "/r/zeta", "SECRET-DE-CONVERSATION"):
            self.assertNotIn(interdit, json.dumps(r))

    def test_totaux_par_projet_non_attribue_en_dernier(self):
        self.ecrire("-r-zeta/s1.jsonl", ligne("m1", lec=1000))
        self.ecrire("-r-zeta/s2.jsonl", ecrit("m2", "/r/zeta/pdf/site/1.md"))
        r = jetons.resumer(self.base, JOUR, "-r-zeta", self.DOSSIERS, racine="/r/zeta", formes=self.FORMES)
        self.assertEqual([(p["projet"], p["total"]) for p in r["projets"]], [("SITE", 10), ("non attribué", 1006)])


class ChoixManuel(Base):
    DOSSIERS = {"site": "SITE", "tools": "TOOLS"}

    def projets(self, choix):
        self.ecrire("-r-zeta/s.jsonl", ecrit("a", "/r/zeta/pdf/site/1.md"))
        r = jetons.resumer(self.base, JOUR, "-r-zeta", self.DOSSIERS, racine="/r/zeta", choix=choix)
        return r["sessions"][0]["projet"]

    def test_le_choix_passe_avant_la_regle(self):
        self.assertEqual(self.projets({"s": "TOOLS"}), "TOOLS")

    def test_nom_inconnu_ignore(self):
        for choix in ({"s": "INCONNU"}, {"s": ["TOOLS"]}, {"autre": "TOOLS"}, ["s"], None):
            self.assertEqual(self.projets(choix), "SITE", choix)


    def test_groupe_multisujets_dans_les_jetons_seulement(self):
        self.ecrire("-r-zeta/t.jsonl", ligne("b"))                 # session sans aucun choix
        self.assertEqual(self.projets({"s": "MULTISUJETS"}), "MULTISUJETS")
        r = jetons.resumer(self.base, JOUR, "-r-zeta", self.DOSSIERS, racine="/r/zeta", choix={"s": "MULTISUJETS"})
        self.assertEqual({p["projet"] for p in r["projets"]}, {"MULTISUJETS", "non attribué"})
        import zeta_projets                                        # le tableau des projets ne change pas
        self.assertNotIn("MULTISUJETS", [p["nom"] for p in zeta_projets.configuration()["projets"]])

if __name__ == "__main__":
    unittest.main()

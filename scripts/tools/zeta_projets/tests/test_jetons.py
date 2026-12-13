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


class Jetons(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def ecrire(self, rel, *lignes):
        chemin = self.base / rel
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")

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


if __name__ == "__main__":
    unittest.main()

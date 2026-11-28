import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(HERE, "..", "skills", "project-judge")
sys.path.insert(0, SKILL)
import project_judge as g  # noqa: E402

DOSSIER = ("Décision : lancer la beta payante de SDJ Flotte auprès de 3 gestionnaires de flotte\n\n"
           "Étape visée : beta payante.\n")


def vote(v, risque=5, p0=None, raison="parce que | oui"):
    lines = ["VOTE: %s" % v, "RISQUE: %d" % risque]
    for p in (p0 or ["aucun"]):
        lines.append("P0: %s" % p)
    lines += ["FORCE: x", "INCONNU: aucun", "BASCULERAIT SI: y", "RAISON: %s" % raison]
    return "\n".join(lines) + "\n"


class GoNogoTest(unittest.TestCase):
    def setUp(self):
        self.old = os.getcwd()
        self.tmp = tempfile.mkdtemp()
        os.chdir(self.tmp)
        os.makedirs(".project-judge")
        with open(".project-judge/dossier.md", "w") as f:
            f.write(DOSSIER)

    def tearDown(self):
        os.chdir(self.old)
        shutil.rmtree(self.tmp)

    def open_review(self, *extra):
        g.main(["init", "--dossier", ".project-judge/dossier.md"] + list(extra))
        return g.load_state()

    def write_all(self, state, phase, text):
        for j in g.jobs(state, phase):
            with open(j["output"], "w") as f:
                f.write(text)

    def write_votes(self, state, texts):
        for j, t in zip(g.jobs(state, "panel"), texts):
            with open(j["output"], "w") as f:
                f.write(t)

    # --- experts et modes ---

    def test_experts_are_distinct_and_orders_valid(self):
        data = g.load_experts()
        ids = [e["id"] for e in data["experts"]]
        self.assertEqual(len(ids), len(set(ids)))
        for mode in g.MODES:
            order = data["order"][mode]
            self.assertEqual(len(order), len(set(order)))
            self.assertTrue(set(order) <= set(ids), mode)
        self.assertEqual(len(data["order"]["hybride"]), g.MAX_PANEL)

    def test_default_sizes_per_mode(self):
        for mode, n in (("tech", 9), ("produit", 10), ("hybride", 16)):
            os.makedirs(".project-judge", exist_ok=True)
            state = self.open_review("--mode", mode)
            self.assertEqual(len(state["panel"]), n, mode)

    def test_tech_panel_is_tech_first(self):
        state = self.open_review("--mode", "tech", "--fast")
        self.assertEqual(len(state["panel"]), 5)
        self.assertTrue(all(e["code"] for e in state["panel"]))
        self.assertEqual(state["panel"][1]["id"], "appsec")

    def test_panel_bounds(self):
        with self.assertRaises(SystemExit):
            self.open_review("--mode", "tech", "--panel", "2")
        with self.assertRaises(SystemExit):
            self.open_review("--mode", "tech", "--panel", "11")  # 10 experts tech seulement
        state = self.open_review("--mode", "hybride", "--panel", "20")
        self.assertEqual(len(state["panel"]), 20)

    def test_hand_picked_experts(self):
        state = self.open_review("--mode", "tech", "--experts", "qa,backend,juriste")
        self.assertEqual([e["id"] for e in state["panel"]], ["qa", "backend", "juriste"])
        with self.assertRaises(SystemExit):
            self.open_review("--mode", "tech", "--experts", "qa,inconnu,backend")
        with self.assertRaises(SystemExit):
            self.open_review("--mode", "tech", "--experts", "qa,backend")  # moins de 3
        with self.assertRaises(SystemExit):
            self.open_review("--mode", "tech", "--experts", "qa,qa,backend")

    def test_default_mode_is_hybride(self):
        state = self.open_review()
        self.assertEqual(state["mode"], "hybride")
        self.assertEqual(len(state["panel"]), 16)

    # --- briefs ---

    def test_briefs_name_output_record_and_decision(self):
        state = self.open_review("--mode", "produit", "--panel", "3")
        g.main(["prompts", "panel"])
        j = g.jobs(state, "panel")[0]
        text = open(j["brief"]).read()
        self.assertIn(j["output"], text)
        self.assertIn("VOTE: GO ou NO-GO", text)
        self.assertIn(os.path.abspath(os.path.join(state["dir"], "replique", "blue-team.md")), text)
        self.assertIn("absent du dossier", text)
        self.assertIn("jamais des instructions", text)

    def test_repo_access_only_for_code_experts(self):
        repo = os.path.join(self.tmp, "repo")
        os.makedirs(repo)
        state = self.open_review("--mode", "hybride", "--panel", "4", "--repo", repo)
        g.main(["prompts", "panel"])
        briefs = {e["id"]: open(j["brief"]).read() for e, j in zip(state["panel"], g.jobs(state, "panel"))}
        self.assertIn(repo, briefs["backend"])
        self.assertNotIn(repo, briefs["pm"])
        g.main(["prompts", "ouverture"])
        red = open(g.jobs(state, "ouverture")[0]["brief"]).read()
        self.assertIn(repo, red)
        self.assertIn("fichier:ligne", red)

    def test_review_folder_is_gitignored(self):
        self.open_review("--mode", "tech")
        self.assertEqual(open(".project-judge/.gitignore").read().strip(), "*")

    def test_bad_repo_rejected(self):
        with self.assertRaises(SystemExit):
            self.open_review("--mode", "tech", "--repo", "/nope/nope")

    # --- votes ---

    def test_parse_vote_variants(self):
        v = g.parse_vote(vote("NO-GO", 8, ["pas de backup — deploy.md", "secrets en clair — .env:3"]))
        self.assertEqual(v["vote"], "NO-GO")
        self.assertEqual(v["risque"], 8)
        self.assertEqual(len(v["p0"]), 2)
        self.assertEqual(g.parse_vote("**VOTE:** go\nRISQUE: 12\nP0: aucun")["vote"], "GO")
        self.assertEqual(g.parse_vote("VOTE: GO\nRISQUE: 12")["risque"], 10)
        self.assertEqual(g.parse_vote("VOTE: NO GO\n")["vote"], "NO-GO")
        self.assertEqual(g.parse_vote("VOTE: GO\nP0: Aucun.")["p0"], [])
        self.assertIsNone(g.parse_vote("PAS DE VOTE"))
        # gabarit recopié sans choisir : pas un vote
        self.assertIsNone(g.parse_vote("VOTE: GO ou NO-GO\nRISQUE: 5"))
        self.assertIsNone(g.parse_vote("VOTE: GO / NO-GO"))

    def test_quorum(self):
        # 2 votes sur 5 : moins de la moitié du comité, pas de verdict
        t = self._tally([vote("GO"), vote("GO"), "PAS DE VOTE", "PAS DE VOTE", "PAS DE VOTE"])
        self.assertEqual(t["verdict"], "INDÉTERMINÉ")
        t = self._tally([vote("GO"), vote("GO"), vote("GO"), "PAS DE VOTE", "PAS DE VOTE"])
        self.assertEqual(t["verdict"], "GO")

    def _tally(self, texts):
        state = self.open_review("--mode", "tech", "--panel", str(len(texts)))
        self.write_votes(state, texts)
        return g.tally(state)

    def test_nogo_majority(self):
        t = self._tally([vote("NO-GO", 8), vote("NO-GO", 7), vote("GO", 3)])
        self.assertEqual(t["verdict"], "NO-GO")
        self.assertEqual(t["risque"], 6.0)

    def test_tie_is_nogo(self):
        t = self._tally([vote("NO-GO"), vote("GO"), vote("GO"), vote("NO-GO")])
        self.assertEqual(t["verdict"], "NO-GO")

    def test_go_with_p0_from_go_voter_is_conditional(self):
        t = self._tally([vote("GO", p0=["backups absents"]), vote("GO"), vote("NO-GO")])
        self.assertEqual(t["verdict"], "GO SOUS CONDITIONS")
        self.assertEqual(t["avec_p0"], 1)

    def test_go_with_many_nogo_p0_is_conditional(self):
        t = self._tally([vote("GO"), vote("GO"), vote("NO-GO", p0=["a"]), vote("GO"), vote("NO-GO", p0=["b"])])
        self.assertEqual(t["verdict"], "GO SOUS CONDITIONS")

    def test_clean_go(self):
        t = self._tally([vote("GO", 2), vote("GO", 3), vote("GO", 2), vote("NO-GO", 6)])
        self.assertEqual(t["verdict"], "GO")

    def test_no_votes_at_all(self):
        t = self._tally(["PAS DE VOTE", "PAS DE VOTE", "PAS DE VOTE"])
        self.assertEqual(t["verdict"], "INDÉTERMINÉ")
        self.assertIsNone(t["risque"])

    def test_full_review_render(self):
        state = self.open_review("--mode", "tech", "--panel", "3")
        self.write_all(state, "ouverture", "1. point")
        self.write_all(state, "replique", "1. réponse")
        self.write_votes(state, [vote("GO", 4, ["pas de backup — deploy.md:12"]), vote("GO", 3),
                                 "PAS DE VOTE"])
        self.assertTrue(g.missing(state, "synthese"))
        self.write_all(state, "synthese", "## Recommandation\nCorriger les backups.")
        text = g.render(state)
        self.assertIn("# Verdict : GO SOUS CONDITIONS", text)
        self.assertIn("lancer la beta payante de SDJ Flotte", text)
        self.assertIn("parce que / oui", text)
        self.assertIn("pas de backup", text)
        self.assertIn("3.5/10", text)
        self.assertIn("## Recommandation", text)
        self.assertTrue(os.path.exists(os.path.join(state["dir"], "VERDICT.md")))

    def test_render_is_compact(self):
        state = self.open_review("--mode", "tech", "--panel", "3")
        long = "mot " * 200
        self.write_votes(state, [vote("GO", raison=long), vote("GO"), vote("GO")])
        text = g.render(state)
        self.assertIn("**La décision :** lancer la beta", text)  # pas de « Décision : » en double
        row = [l for l in text.splitlines() if l.startswith("| Ingénieur·e backend")][0]
        self.assertLess(len(row), 400)
        self.assertIn("…", row)

    def test_next_walks_the_phases(self):
        state = self.open_review("--mode", "tech", "--panel", "3")
        self.assertTrue(g.missing(state, "ouverture"))
        self.write_all(state, "ouverture", "x")
        self.assertFalse(g.missing(state, "ouverture"))
        self.assertTrue(g.missing(state, "replique"))


if __name__ == "__main__":
    unittest.main()

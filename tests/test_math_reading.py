"""Test observable source locations, inconclusive reads and routing boundaries."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"
LOCATOR = SKILLS / "explain-proofs/scripts/locate.py"
ROUTER = SKILLS / "engineering-mode/scripts/route.py"


class ProofReading(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)
        (self.root / "Part").mkdir()
        (self.root / "Part/A.lean").write_text(
            "/- /- theorem bridge -/ \nimport Fake -/\n@[simp] private lemma P.bridge : True := trivial\n")
        (self.root / "Main.lean").write_text(
            'public import Via\nimport Unused Part.A -- import Fake\n'
            'def t := "say \\"bridge\\""\n-- bridge\ntheorem final : True := P.bridge\n')
        (self.root / "Via.lean").write_text("import Part.A\nimport Mathlib\n")
        (self.root / "Unused.lean").write_text("def spare := 1\n")
        (self.root / "Other.lean").write_text("theorem bridge : True := trivial\n")

    def invoke(self, *args, error=False):
        result = subprocess.run([sys.executable, "-IB", *args], cwd=self.root,
                                text=True, capture_output=True, timeout=10)
        if error:
            self.assertEqual(result.returncode, 2)
            self.assertFalse(result.stdout)
            self.assertNotIn("Traceback", result.stderr)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_locations_do_not_conflate_mentions_imports_and_proofs(self):
        def run():
            return self.invoke(LOCATOR, ".", "--entry", "Main", "--find", "bridge",
                               "--find", "spare", "--find", "absent", "--inventory")

        originals = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        data = run()
        self.assertEqual((data["modules"], data["reachable"], data["outside"]), (5, 4, ["Other"]))
        self.assertEqual(data["missing_or_external"], ["Mathlib"])
        self.assertEqual(data["matches"]["bridge"]["mentions"], [["Main", 5]])
        self.assertEqual(data["matches"]["spare"]["mentions"], [])
        self.assertEqual(data["matches"]["absent"]["declarations"], [])
        outside, inside = data["matches"]["bridge"]["declarations"]
        self.assertIsNone(outside["import_path"])
        self.assertEqual(inside["import_path"], ["Main", "Part.A"])
        self.assertEqual((inside["line"], inside["path"]), (3, "Part/A.lean"))
        self.assertEqual(inside["sha256"], sha256(originals[self.root / inside["path"]]).hexdigest())
        self.assertEqual(originals, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})
        self.assertEqual(run(), data)
        (self.root / "Other.lean").write_text("-- different source\n")
        self.assertNotEqual(run()["manifest_sha256"], data["manifest_sha256"])

    def test_bad_inputs_are_not_empty_successes(self):
        def failure(entry="Main"):
            return self.invoke(LOCATOR, ".", "--entry", entry, error=True)

        self.assertIn("entry not found", failure("Deleted"))
        other = self.root / "Other.lean"
        other.write_text("import «a b»\n")
        self.assertIn("Other.lean:1", failure())
        other.write_text("/- foo")
        self.assertIn("unfinished comment", failure())
        other.unlink()
        other.symlink_to("Main.lean")
        self.assertIn("link encountered", failure())

    def test_selection_and_neighbors(self):
        def first(query):
            return self.invoke(ROUTER, "plan", "--query", query, "--json")["inspect"][0]["skill"]

        for q in ["Explain this proof.", "Explore the proof code. What insights emerge?"]:
            self.assertEqual(first(q), "explain-proofs")
        self.assertEqual(first("Find a proof of a fixed declaration."), "search-formal-proofs")
        self.assertEqual(first("Replay the Lean proof."), "formalize-mathematics")
        self.assertEqual(first("Which proof strategy has alternative reductions?"), "plan-proof-reductions")
        self.assertEqual(self.invoke(ROUTER, "plan", "--query", "Translate the theorem into French.",
                                     "--json")["state"], "ordinary")
        mixed = self.invoke(ROUTER, "plan", "--fact", "proof-explanation", "--fact", "proof-reduction", "--json")
        self.assertCountEqual(mixed["required"], ["plan-proof-reductions", "explain-proofs"])


if __name__ == "__main__":
    unittest.main()

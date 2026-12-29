"""Check discovery links, catalog membership and offline examples from a checkout."""

from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import shlex
from string import Template
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path("skills/engineering-mode")
REF = ENGINE / "references"
OVERVIEW = Path("docs/foundations.md")
SEARCH = REF / "science-foundations.md"
LIBRARY = REF / "foundations.md"
README = Path("README.md")
MATH = Path("skills/formalize-mathematics/SKILL.md")
ANALYSIS = Path("skills/justify-analytic-transforms/SKILL.md")
QUESTION = re.compile(r"\b[MPCB]\d{2,3}\b")


def read(page):
    return (ROOT / page).read_text(encoding="utf-8")


def prose(page):
    fence = None
    for number, line in enumerate(read(page).splitlines(), 1):
        if match := re.match(r"^\s*(`{3,}|~{3,})", line):
            if not fence:
                fence = match[1]
            elif line.strip() == fence:
                fence = None
        elif not fence:
            yield number, line


@lru_cache(maxsize=None)
def anchors(page):
    result = set()
    for _, line in prose(page):
        result.update(re.findall(r"""<a\s+(?:id|name)=["']([^"']+)""", line))
        if match := re.match(r"^#{1,6}\s+(.+)", line):
            result.add(re.sub(r"[^\w -]", "", match[1].lower().strip()).replace(" ", "-"))
    return result


def examples(page):
    """Expand documented path aliases only. Never execute Markdown."""
    aliases = {}
    for line in read(page).replace("\\\n", " ").splitlines():
        if match := re.fullmatch(r'(\w+)=["\']?(skills/[\w./-]+)["\']?', line.strip()):
            aliases[match[1]] = match[2]
        for sample in re.findall(r"(?:^\s*|`)(python3 -IB [^`]+)", line):
            yield [Template(arg).safe_substitute(aliases) for arg in shlex.split(sample)]


class FoundationDocs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads(read(REF / "research-questions.json"))

    def test_relative_links(self):
        pages = [
            README, Path("AGENTS.md"), Path("ROADMAP.md"), OVERVIEW, SEARCH, LIBRARY,
            Path("docs/capabilities.md"), Path("docs/discovery-landscape.md"),
            Path("docs/lean-environment.md"), ENGINE / "SKILL.md", MATH, ANALYSIS,
            REF / "engine-methods.md", REF / "engine-study.md",
            *(file.relative_to(ROOT) for file in (ROOT / REF).glob("advanced-*.md")),
        ]
        for page in pages:
            for line, text in prose(page):
                text = re.sub(r"`[^`]+`", "", text)
                for raw in re.findall(r"(?:\]\(|^\s*\[[^\]]+\]:\s+)([^\s)]+)", text):
                    url = urlsplit(raw.strip("<>"))
                    if url.scheme or url.netloc:
                        continue
                    dest = page.parent / unquote(url.path) if url.path else page
                    with self.subTest(page=str(page), line=line, link=raw):
                        path = (ROOT / dest).resolve()
                        self.assertTrue(path.is_relative_to(ROOT) and path.exists(),
                                        f"Restore {raw} or correct the relative link")
                        fragment = unquote(url.fragment)
                        if span := re.fullmatch(r"L(\d+)(?:-L(\d+))?", fragment):
                            start, end = int(span[1]), int(span[2] or span[1])
                            self.assertTrue(1 <= start <= end <= len(read(path).splitlines()),
                                            f"Fix the source line range in {raw}")
                        elif fragment:
                            self.assertIn(fragment, anchors(path),
                                          f"Link to an existing heading or explicit id in {dest}")

    def test_anchor_families_and_guides(self):
        def key(topic):
            return re.sub(r"\W", "", topic.casefold())

        questions = self.catalog["questions"]
        expected = {key(row["topic"]): row["anchors"] for row in self.catalog["families"].values()}
        seen = []
        for line, text in prose(OVERVIEW):
            cells = text.strip().strip("|").split("|")
            if len(cells) >= 2 and QUESTION.search(cells[1]):
                topic = key(cells[0])
                seen.append(topic)
                with self.subTest(page=str(OVERVIEW), line=line, family=cells[0]):
                    self.assertIn(topic, expected, "Use the family topic from research-questions.json")
                    self.assertCountEqual(QUESTION.findall(cells[1]), expected[topic],
                                          "Restore the catalog anchors under their own family")
        self.assertCountEqual(seen, expected.keys(), "List each catalog family once")
        for page in [OVERVIEW, SEARCH, MATH, ANALYSIS]:
            for line, text in prose(page):
                for ref in QUESTION.findall(text):
                    self.assertIn(ref, questions, f"{page}:{line} use a catalog question ID")
        for family, row in self.catalog["families"].items():
            for ref in row["anchors"]:
                self.assertEqual(questions[ref]["family"], family, ref)
            for skill in row["skills"]:
                self.check_guide(family, skill)
        for ref, question in questions.items():
            self.check_guide(ref, question["guide"])

    def check_guide(self, ref, skill):
        self.assertRegex(skill, r"^[a-z0-9-]+$", ref)
        self.assertTrue((ROOT / "skills" / skill / "SKILL.md").is_file(),
                        f"research-questions.json {ref} refers to missing guide {skill}")

    def example(self, page, script, args="", local=False):
        # Only run explicitly selected read-only examples. Replay requires separate pins.
        path = script if local else str(ENGINE / "scripts" / script)
        argv = ["python3", "-IB", path, *shlex.split(args)]
        self.assertTrue(argv in examples(page), f"{page} restore or update example {argv}")
        with TemporaryDirectory() as home:
            result = subprocess.run(
                [sys.executable, *argv[1:]], cwd=ROOT / page.parent if local else ROOT,
                env={"HOME": home, "TMPDIR": home, "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
                stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60,
            )
        self.assertEqual(result.returncode, 0, f"{page} {argv} {result.stderr or result.stdout[:500]}")
        return json.loads(result.stdout) if result.stdout else None

    def explore(self, page, selector):
        result = self.example(page, "proof_library.py", "explore " + selector)
        self.assertEqual(result["state"], "inventory")
        detail = result["discovery"]
        self.assertEqual(detail["source"], self.catalog["source"])
        if selector != "--overview":
            self.assertEqual(detail["status"], "open")
        return detail

    def test_discovery(self):
        result = self.example(SEARCH, "route.py",
                              'plan --query "Prove type preservation under beta reduction" --proofs --json')
        self.assertIn("typed-substitution", result["proofs"]["laws"])
        self.assertTrue({"M07", "C19"} <= result["proofs"]["questions"].keys())
        self.assertEqual(result["proofs"]["status"], "open")
        families = self.explore(SEARCH, "--overview")["families"]
        for group, row in self.catalog["families"].items():
            self.assertCountEqual(families[group]["anchors"], row["anchors"])
        questions = self.catalog["questions"]
        for page in [README, SEARCH]:
            detail = self.explore(page, "--question M30")
            self.assertEqual(detail["questions"]["M30"]["question"], questions["M30"]["question"])
            self.assertIn("arbitrary-meets", detail["laws"])
        detail = self.explore(SEARCH, "--structure invariant --anchors-only")
        selected = {ref for row in families.values() for ref in row["anchors"]}
        self.assertTrue(detail["questions"])
        for ref in detail["questions"]:
            self.assertIn(ref, selected)
            self.assertIn("invariant", questions[ref]["structures"])
        detail = self.explore(SEARCH, "--guide verify-computational-models")
        self.assertIn("C22", detail["questions"])
        for ref in detail["questions"]:
            self.assertEqual(questions[ref]["guide"], "verify-computational-models")
        detail = self.explore(SEARCH, "--law invariant-transfer")
        self.assertTrue({"B21", "C22"} <= detail["questions"].keys())
        detail = self.explore(SEARCH, "--theorem NyeStack.UniversalMaps.least")
        self.assertIn("arbitrary-meets", detail["laws"])
        detail = self.explore(SEARCH, "--uses NyeStack.TentEnergy.exactEnergy")
        self.assertIn("NyeStack.AffineTent.critical", detail["clients"])

    def test_lookup_and_source_bytes(self):
        for page, args, target in [
            (README, 'find --query "forward error"', "linear-error"),
            (LIBRARY, 'find --query "forward error" --have common-scale', "linear-error"),
            (LIBRARY, "find --guide design-verified-core --direction construct", "synthesis"),
        ]:
            with self.subTest(page=str(page), args=args):
                data = self.example(page, "proof_library.py", args)
                self.assertEqual(data["state"], "inventory")
                match = data["matches"][target]
                if "--have" in args:
                    self.assertIn("common-scale", match["requires"])
                    self.assertNotIn("common-scale", match["missing"])
                if "--guide" in args:
                    self.assertIn("design-verified-core", match["guides"])
                    self.assertEqual(match["direction"], "construct")
        for page, args in [
            (README, "show semantics compilation synthesis"),
            (LIBRARY, "show --sources semantics compilation synthesis ordered-ports"),
            (SEARCH, "show --sources arbitrary-meets invariant-transfer"),
        ]:
            with self.subTest(page=str(page), args=args):
                data = self.example(page, "proof_library.py", args)
                self.assertEqual(data["state"], "inventory")
                self.assertCountEqual(data["entries"], args.replace("--sources", "").split()[1:])
                if "--sources" in args:
                    self.assertTrue(data["modules"])
                    for name, digest in data["modules"].items():
                        path = (ROOT / name).resolve()
                        self.assertTrue(path.is_relative_to(ROOT), name)
                        source = path.read_bytes()
                        self.assertEqual(sha256(source).hexdigest(), digest, name)
                        self.assertEqual(data["sources"][Path(name).name].encode(), source, name)
        self.example(LIBRARY, "proof_pack.py", "--check")

    def test_readers(self):
        optional = self.example(SEARCH, "proof_optional.py", "describe")
        self.assertEqual(optional["state"], "inventory")
        self.assertEqual(optional["clients"].keys(),
                         json.loads(read(REF / "advanced-clients.json"))["modules"].keys())
        lock = self.example(Path("docs/lean-environment.md"), "lean_environment.py", "describe")
        self.assertEqual(lock["lock"], sha256((ROOT / REF / "lean-environment.json").read_bytes()).hexdigest())
        for page, tool in [(REF / "engine-methods.md", "engine_methods.py"), (README, "engine_read.py")]:
            result = self.example(page, tool, "describe")
            self.assertTrue(result["read_only"])
            self.assertEqual(result["state"], "available")

    def test_guide_examples(self):
        page = Path("docs/capabilities.md")
        self.assertEqual(self.example(page, "route.py", "show verify-contracts")["skill"], "verify-contracts")
        info = self.example(page, "capabilities.py", "inspect solve-constraints")
        self.assertEqual(info["missing"] + info["changed"], [])
        plan = self.example(page, "route.py", "plan --require compose-guarantees --json")
        self.assertIn("compose-guarantees", plan["required"])
        draft = self.example(page, "capabilities.py",
                             'new-skill compare-sets --owner "Set reviewers" --profile review')
        self.assertEqual(draft["skill"], "compare-sets")
        self.assertIsNone(draft["controls"]["accept"])
        result = self.example(MATH, "../engineering-mode/scripts/science.py",
                              "formalize-mathematics examples/problem.json examples/evidence.json", local=True)
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["skill"], "formalize-mathematics")
        samples = self.example(ANALYSIS, "scripts/example.py", local=True)
        self.assertTrue(samples["undamped"])
        for row in samples["undamped"]:
            self.assertEqual((row["square"], row["wider"]), ("1", "0"))


if __name__ == "__main__":
    unittest.main()

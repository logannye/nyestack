"""Exercise the private Atlas and manuscript CLIs without reading any research project."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

SKILLS = Path(__file__).resolve().parents[1] / "skills"
TOOLS = SKILLS / "select-atlas-results" / "scripts"
NOTE = SKILLS / "write-lean-notes"
ROUTE = SKILLS / "engineering-mode" / "scripts" / "route.py"
CUTOFF = "2026-04-20"
TEX = r"""\pdfoutput=1
\documentclass[11pt]{article}
\usepackage{amsthm}
\newtheorem{theorem}{Theorem}
\title{A typesetting fixture}\date{}\author{}
\begin{document}
\maketitle
\begin{abstract}We illustrate a restricted statement.\end{abstract}
\section{Introduction}
The earlier statement covered only the first case.
\begin{theorem}Both cases are included in the example.\end{theorem}
\begin{proof}The example lists both cases by construction.\end{proof}
The second case is therefore available for comparison.
\end{document}
"""


def sha(data):
    return sha256(data).hexdigest()


def encode(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()


def record(name, **changes):
    return dict({"id": name, "group": "g", "kind": "Proof record", "src": name}, **changes)


def catalog(path, items, **changes):
    pins = {r["src"]: r.get("entry", sha(r["src"].encode())) for r in items}
    data = dict(version=1, items=items, issues=[], groups={"g": {}}, pins=pins)
    data.update(changes)
    data["snapshot"] = sha(encode(data))
    raw = encode(data)
    path.write_bytes(gzip.compress(raw) if path.suffix == ".gz" else raw)
    return data["snapshot"]


def invoke(*args, code=0, error=None):
    run = subprocess.run([sys.executable, "-IB", *args], capture_output=True, text=True, timeout=20)
    if run.returncode != code or (error and (error not in run.stderr or run.stdout)):
        raise AssertionError((args, run.returncode, run.stderr, run.stdout[:256]))
    return json.loads(run.stdout) if not code else None


class Atlas(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.catalog = self.root / "catalog.json"

    def scan(self, *args, **kwargs):
        return invoke(TOOLS / "scan.py", self.catalog, *args, **kwargs)

    def test_complete_comparison_by_id_not_row_number(self):
        old = self.root / "previous.json.gz"
        catalog(old, [record("x", links=[1]), record("y"), record("z"), record("w")])
        catalog(self.catalog, [record("y"), record("w"), record("x", links=[0]), record("ñ")])
        result = self.scan("--since", old)
        self.assertEqual((result["previous_count"], result["current_count"], result["unchanged_count"]), (4, 4, 3))
        self.assertEqual({r["id"]: r["change"] for r in result["records"]}, {"z": "removed", "ñ": "added"})
        self.assertEqual(self.scan()["changes"], {"inventory": 4})
        self.assertEqual(self.scan("--since", self.catalog)["records"], [])

    def test_pin_change_reopens_citing_records_across_a_cycle(self):
        old = self.root / "old.json"
        rows = [record("x", links=[1]), record("y", links=[0]), record("z", links=[0])]
        catalog(old, rows)
        pins = {name: sha(name.encode()) for name in "xyz"}
        pins["y"] = sha(b"revised")
        catalog(self.catalog, rows, pins=pins)
        result = self.scan("--since", old)
        self.assertEqual(result["changed_pins"], ["y"])
        self.assertEqual({r["id"]: r["change"] for r in result["records"]},
                         {"x": "linked", "y": "changed", "z": "linked"})

    def test_duplicate_substitution_bad_reference_unknown_version_and_tamper(self):
        for rows, fault in (([record("x"), record("x")], "duplicate"),
                            ([record("x", links=[-1])], "links"), ([record("x", links=[True])], "links")):
            catalog(self.catalog, rows)
            self.scan(code=2, error=fault)
        catalog(self.catalog, [], version=2)
        self.scan(code=2, error="version")
        catalog(self.catalog, [], issues=["unresolved"])
        self.scan(code=2, error="issues")
        catalog(self.catalog, [record("x")])
        self.catalog.write_bytes(self.catalog.read_bytes().replace(b'"x"', b'"y"'))
        self.scan(code=2, error="digest mismatch")

    def test_effective_status_wins_over_reported_status(self):
        def contribution(name, prior, status):
            key = sha(name.encode())
            fields = dict(project="p", name="one", id=key, status=status, reported_status="locally-checked",
                          supersedes=prior, integrity="Pinned files match")
            return record(name, kind="Contribution", fields=fields, entry=key)

        old = contribution("old", "", "locally-checked")
        new = contribution("new", old["entry"], "locally-checked")
        catalog(self.catalog, [old, new])
        self.scan(code=2, error="superseded")
        old["fields"]["status"] = "superseded"
        for status, archived in (("locally-checked", False), ("locally-checked", True), ("revoked", False),
                                 ("open", False), ("refuted", False), ("stale", False), ("provisional", False)):
            new["fields"]["status"] = status
            new["archived"] = archived
            catalog(self.catalog, [new, old])
            active = [r["id"] for r in self.scan()["records"] if r["review"] == "inspect"]
            self.assertEqual(active, ["new"] if not archived and status == "locally-checked" else [])


class Manuscript(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.catalog = self.root / "catalog.json"
        self.source = self.root / "main.tex"
        self.source.write_text(TEX)
        self.dest = self.root / "note.zip"
        item = record("sample")
        snapshot = catalog(self.catalog, [item])
        revision = sha(encode([dict(item, links=[]), sha(b"sample"), sha(encode([{}, []]))]))
        self.put("claim", dict(snapshot=snapshot, id="sample", revision=revision, proposer="team",
                               declaration="Example.T", statement="Synthetic statement", limits="trees",
                               origin="fixture", established="2026-04-19"))
        for role, outcome, fields in (
            ("proof", "replayed-exact", dict(toolchain="v1", axioms="audited", replay="log",
                                             typed_application="example", separating_case="boundary")),
            ("priority", "new-mathematics", dict(cutoff=CUTOFF, search_log="queries", nearest_source="p.2",
                                                 reduction_attempt="test", residual="gap", provenance="record")),
            ("impact", "broad-consequence", dict(external_problem="family", source="p.3", before="open",
                                                 after="resolved", bridge="transfer", removal_test="fails")),
        ):
            data = ("private observations for " + role).encode()
            (self.root / (role + ".evidence")).write_bytes(data)
            self.put(role, dict(reviewer=role, finding=outcome, objection="stronger case", resolution="witness",
                                open=[], claim_sha256=sha((self.root / "claim.json").read_bytes()),
                                support_sha256=sha(data), **fields))

    def put(self, role, fields):
        (self.root / (role + ".json")).write_bytes(encode(fields))

    def screen(self, *args, **kwargs):
        return invoke(TOOLS / "screen.py", self.catalog, self.root, "--as-of", CUTOFF, *args, **kwargs)

    def claim_map(self, review):
        excerpts = dict(title="typesetting", abstract="restricted statement", theorem="Both cases",
                        proof="by construction", comparison="earlier statement", consequence="second case")
        claims = {name: {"excerpt": phrase, "support": "fixture"} for name, phrase in excerpts.items()}
        record = dict(review_sha256=review, source_sha256=sha(self.source.read_bytes()), claims=claims)
        self.put("manuscript", record)
        return sha(encode(record))

    def bundle(self, digest, pinned=None, **kwargs):
        return invoke(NOTE / "scripts/bundle.py", self.catalog, self.root, self.source, self.dest,
                      "--as-of", CUTOFF, "--map-sha256", pinned or self.claim_map(digest), **kwargs)

    def test_no_tradeoffs_or_self_approval(self):
        self.assertEqual(self.screen()["result"], "complete for editorial review")
        for role, changes, reason in (
            ("proof", {"finding": "conditional gap"}, "finding"),
            ("priority", {"finding": "formalization only"}, "finding"),
            ("impact", {"finding": "potential use"}, "finding"),
            ("impact", {"after": "open"}, "identical"),
            ("priority", {"open": ["unread competitor"]}, "unresolved"),
            ("priority", {"cutoff": "2026-04-18"}, "cutoff"),
            ("proof", {"reviewer": "Team"}, "separate"),
            ("impact", {"reviewer": "proof"}, "separate"),
            ("impact", {"claim_sha256": "a" * 64}, "another claim"),
            ("claim", {"established": "20260419"}, "YYYY-MM-DD"),
            ("claim", {"established": "2026-04-21"}, "YYYY-MM-DD"),
            ("claim", {"snapshot": "b" * 64}, "stale"),
        ):
            with self.subTest(role=role, reason=reason):
                initial = json.loads((self.root / (role + ".json")).read_bytes())
                self.put(role, dict(initial, **changes))
                self.screen(code=2, error=reason)
                self.put(role, initial)

    def test_reopen_on_actual_evidence_or_review_change(self):
        review = self.screen()["review_sha256"]
        self.screen("--expect", review)
        (self.root / "priority.evidence").write_bytes(b"later comparison")
        self.bundle(review, code=2, error="priority.evidence")
        self.assertFalse(self.dest.exists())
        (self.root / "priority.evidence").write_bytes(b"private observations for priority")
        with (self.root / "impact.json").open("ab") as out:
            out.write(b" ")
        self.bundle(review, code=2, error="changed review")
        self.assertFalse(self.dest.exists())

    def test_only_exact_source_enters_archive(self):
        review = self.screen()["review_sha256"]
        run = self.bundle(review)
        first = self.dest.read_bytes()
        self.assertEqual(run["archive_sha256"], sha(first))
        with ZipFile(self.dest) as archive:
            self.assertEqual(archive.namelist(), ["main.tex"])
            self.assertEqual(archive.read("main.tex"), TEX.encode())
        self.bundle(review, code=2, error="NOTE001")
        self.assertEqual(first, self.dest.read_bytes())
        self.dest = self.root / "second.zip"
        (self.root / ".private").write_text("not for publication")
        self.bundle(review)
        self.assertEqual(first, self.dest.read_bytes())
        self.dest = self.root / "third.zip"
        self.source.write_text(TEX.replace("fixture", "control"))
        self.bundle(review)
        self.assertNotEqual(first, self.dest.read_bytes())

    def test_template_leaks_external_inputs_and_source_drift_are_held(self):
        review = self.screen()["review_sha256"]
        for text in ((NOTE / "assets/main.tex.txt").read_text(), "% /Users/example/private\n" + TEX,
                     TEX + "old notes", TEX.replace("fixture", r"\input{draft}")):
            self.source.write_text(text)
            reason = "trailing material" if text.endswith("old notes") else "private paths or external inputs"
            self.bundle(review, code=2, error=reason)
            self.assertFalse(self.dest.exists())
        self.source.write_text(TEX)
        pin = self.claim_map(review)
        self.source.write_text(TEX.replace("fixture", "new"))
        self.bundle(review, pinned=pin, code=2, error="reviewed bytes")
        self.claim_map(review)
        self.bundle(review, pinned=pin, code=2, error="reviewed claim map")
        self.source.write_text(TEX.replace("typesetting", "different"))
        self.bundle(review, code=2, error="absent from source")
        self.assertFalse(self.dest.exists())

    @unittest.skipUnless(shutil.which("pdflatex"), "local pdfLaTeX unavailable")
    def test_standalone_template_builds_twice(self):
        self.build("template", (NOTE / "assets/main.tex.txt").read_bytes())
        self.bundle(self.screen()["review_sha256"])
        with ZipFile(self.dest) as archive:
            self.build("bundle", archive.read("main.tex"))

    def build(self, name, raw):
        render = self.root / name
        render.mkdir()
        (render / "main.tex").write_bytes(raw)
        for _ in range(2):
            subprocess.run(["pdflatex", "-no-shell-escape", "-halt-on-error", "-interaction=batchmode", "main.tex"],
                           cwd=render, check=True, capture_output=True, timeout=45)
        self.assertTrue((render / "main.pdf").read_bytes().startswith(b"%PDF"))
        self.assertNotRegex((render / "main.log").read_text(), r"undefined|Missing character|Overfull")


class PublicationRoutes(unittest.TestCase):
    def test_select_then_write_and_keep_unrelated_tasks_separate(self):
        selection, note = "select-atlas-results", "write-lean-notes"
        for task, expected in [
            ("Which recent Lean results in the Research Atlas are worth publishing?", selection),
            ("Write a short arXiv note in Overleaf LaTeX for this Lean theorem.", note),
            ("Has this conjecture already been proved?", "map-prior-art"),
        ]:
            result = invoke(ROUTE, "plan", "--query", task, "--json")
            self.assertEqual(result["inspect"][0]["skill"], expected)
        mixed = invoke(ROUTE, "plan", "--fact", "atlas-nomination", "--fact", "lean-note", "--json")["required"]
        for earlier in ("audit-proof-dependencies", "formalize-mathematics", "verify-theorem-correspondence",
                        "challenge-research", "resolve-problem-status", "map-prior-art"):
            self.assertLess(mixed.index(earlier), mixed.index(selection))
        self.assertLess(mixed.index(selection), mixed.index(note))
        self.assertLess(mixed.index(note), mixed.index("audit-paper-claims"))
        typo = invoke(ROUTE, "plan", "--query", "Fix the spelling of 'Lean arXiv note' in a title.", "--json")
        self.assertFalse(typo["required"] or typo["inspect"])


if __name__ == "__main__":
    unittest.main()

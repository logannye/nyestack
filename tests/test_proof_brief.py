"""Public proof discovery stays bounded and never becomes a proof receipt."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import unittest


TOOL = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts/proof_library.py"
BRIEF = ("--view", "brief")
P05 = ("--question", "P05")


def call(*args, reject=None):
    run = subprocess.run([sys.executable, "-IB", TOOL, "explore", *args], capture_output=True, timeout=45)
    if reject:
        if run.returncode == 0 or run.stdout or reject.encode() not in run.stderr:
            raise AssertionError(f"Expected refusal at {reject}. Got {run.returncode} {run.stderr[:400]!r}")
        return
    if run.returncode or run.stderr:
        raise AssertionError(f"Search failed with {run.returncode} {run.stderr[:400]!r}")
    if BRIEF[1] in args:
        cap = int(args[args.index("--max-bytes") + 1]) if "--max-bytes" in args else (
            1024 * 1024 if "--expand" in args else 4096)
        if len(run.stdout) > cap:
            raise AssertionError(f"Response used {len(run.stdout)} bytes with a cap of {cap}")
    return json.loads(run.stdout)


class BriefDiscovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.full = call(*P05, "--limit", "32")
        cls.detail = cls.full["discovery"]
        cls.first = call(*BRIEF, *P05)
        cls.page = cls.first["discovery"]

    def test_default_mode_is_preserved_and_brief_has_no_authority(self):
        self.assertEqual(self.full, call(*P05, "--limit", "32", "--view", "full"))
        self.assertEqual(self.first["schema"], "nyestack.proof-brief/1")
        self.assertEqual(self.first["provider"], self.full["provider"])
        self.assertEqual(self.first["state"], "inventory")
        self.assertIn("permission", self.first["scope"])
        self.assertEqual(self.page["status"], "open")
        self.assertEqual(self.page["questions"], self.detail["questions"])
        self.assertEqual(self.page["questions"]["P05"]["review"]["status"], "restricted_case")
        self.assertNotIn("signature", json.dumps(self.first))
        self.assertNotIn("receipt", self.first)

    def test_every_page_recovers_the_ranked_population_without_repeating_siblings(self):
        self.assertEqual(self.detail["client_count"], 7)
        self.assertEqual(self.detail["law_count"], 3)
        self.assertTrue(self.page["incomplete"])
        for kind, fields in [("law", {"direction", "goal", "guides", "requires", "status", "limit"}),
                             ("client", {"role", "scope", "status", "requires", "excludes"})]:
            page = self.page
            seen = []
            while True:
                self.assertEqual(page["snapshot"], self.page["snapshot"])
                self.assertEqual(page[kind + "_count"], self.detail[kind + "_count"])
                ids = page[kind + "_order"]
                self.assertTrue(ids)
                self.assertCountEqual(ids, page[kind + "s"].keys())
                for name in ids:
                    expected = self.detail[kind + "s"][name]
                    self.assertEqual(page[kind + "s"][name], {f: expected[f] for f in fields})
                seen += ids
                self.assertLessEqual(len(seen), self.detail[kind + "_count"])
                if kind not in page["next"]:
                    break
                page = call(*BRIEF, *P05, "--cursor", page["next"][kind], "--limit", "3")["discovery"]
                self.assertNotIn("questions", page)
                self.assertEqual(page["incomplete"], bool(page["next"]))
                self.assertLessEqual(page["next"].keys(), {kind})
            self.assertEqual(seen, self.detail[kind + "_order"])

    def test_expand_requires_this_query_and_preserves_exact_record(self):
        for kind in ("question", "law", "client"):
            name = self.detail[kind + "_order"][-1]
            requested = ("--expand", kind + ":" + name, "--pin", self.page["snapshot"])
            data = call(*BRIEF, *P05, *requested)
            self.assertEqual(data["state"], "inventory")
            result = data["discovery"]
            expected = self.detail[kind + "s"][name]
            self.assertEqual(result["record"], expected)
            raw = json.dumps(expected, sort_keys=True, separators=(",", ":")).encode()
            self.assertEqual(result["sha256"], sha256(raw).hexdigest())
        call(*BRIEF, *P05, "--expand", "law:mesh-balance", reject="--pin:")
        call(*BRIEF, *P05, "--expand", "law:mesh-balance", "--pin", "0" * 64, reject="--pin:")
        call(*BRIEF, *P05, "--expand", "law:invariant-transfer", "--pin", self.page["snapshot"],
             reject="--expand:")
        call(*BRIEF, *P05, "--family", "08", "--expand", "law:mesh-balance",
             "--pin", self.page["snapshot"], reject="--pin:")

    def test_singleton_controls_cannot_replace_an_earlier_request(self):
        for flag, old, new in (
            ("--view", "brief", "full"), ("--question", "P05", "M38"),
            ("--cursor", "old", self.page["next"]["client"]),
            ("--pin", "0" * 64, self.page["snapshot"]), ("--max-bytes", "1", "4096"),
            ("--expand", "law:mesh-balance", "question:P05"), ("--limit", "1", "2"),
        ):
            with self.subTest(option=flag):
                call(flag, old, flag, new, reject="NYE-INPUT-001")
        data = call(*BRIEF, *P05, "--have", "species-index", "--have", "boundary-ports")
        self.assertEqual(set(data["discovery"]["reported"]), {"species-index", "boundary-ports"})

    def test_cursors_bind_filters_provider_stream_and_position(self):
        cursor = self.page["next"]["client"]
        for replacement in (cursor.replace("client:", "law:"), "client:0:" + cursor.split(":")[-1], "broken"):
            call(*BRIEF, *P05, "--cursor", replacement, reject="--cursor:")
        call(*BRIEF, "--question", "M38", "--cursor", cursor, reject="--cursor:")
        call(*P05, "--cursor", cursor, reject="--cursor:")
        call(*BRIEF, *P05, "--offset", "1", reject="--view:")
        call(*BRIEF, "--overview", reject="--view:")

    def test_cap_is_hard_and_retry_does_not_drop_the_selected_record(self):
        call(*BRIEF, *P05, "--max-bytes", "100", reject="--max-bytes:")
        cursor = self.page["next"]["client"]
        call(*BRIEF, *P05, "--cursor", cursor, "--max-bytes", "10", reject="--max-bytes:")
        page = call(*BRIEF, *P05, "--cursor", cursor, "--max-bytes", "8192")["discovery"]
        self.assertEqual(page["client_order"][0], self.detail["client_order"][len(self.page["client_order"])])
        request = ("--expand", "client:" + self.detail["client_order"][0], "--pin", self.page["snapshot"])
        call(*BRIEF, *P05, *request, "--max-bytes", "4096", reject="--max-bytes:")
        full = call(*BRIEF, *P05, *request)
        self.assertIn("signature", full["discovery"]["record"])
        size = len(json.dumps(full, sort_keys=True, separators=(",", ":")).encode()) + 1
        self.assertEqual(full, call(*BRIEF, *P05, *request, "--max-bytes", str(size)))
        call(*BRIEF, *P05, *request, "--max-bytes", str(size - 1), reject="--max-bytes:")

    def test_matching_an_exact_counterexample_preserves_its_role(self):
        name = "NyeStack.Transfer.extra"
        hit = call(*BRIEF, "--theorem", name)["discovery"]["laws"]["invariant-transfer"]
        self.assertEqual(hit["matched"], {"name": name, "role": "challenge"})
        self.assertNotIn("signature", hit)
        label = hit["requires"][0]
        shown = call(*BRIEF, "--law", "invariant-transfer", "--have", label)["discovery"]
        self.assertEqual(shown["reported"], [label])
        self.assertEqual(shown["laws"]["invariant-transfer"]["unreported"], hit["requires"][1:])
        self.assertEqual(shown["laws"]["invariant-transfer"]["status"], "requires-replay-and-application")

    def test_structure_queries_account_for_every_question_and_linked_method(self):
        refs = TOOL.parent.parent / "references"
        source = json.loads((refs / "research-questions.json").read_bytes())["questions"]
        ids = {k for k, q in source.items() if "invariant" in q["structures"]}
        laws = {law for i in ids for law in source[i]["links"]}
        modules = json.loads((refs / "advanced-clients.json").read_bytes())["modules"]
        active = {r["theorem"] for module in modules.values() for r in module["cases"]
                  if r["role"] != "support" and ids.intersection(r["questions"])}
        query = (*BRIEF, "--structure", "invariant", "--limit", "32", "--max-bytes", "1048576")
        first = call(*query)["discovery"]
        for kind, expected in [("question", ids), ("law", laws), ("client", active)]:
            page = first
            seen = []
            while True:
                seen.extend(page[kind + "_order"])
                self.assertLessEqual(len(seen), len(expected))
                if kind not in page["next"]:
                    break
                page = call(*query, "--cursor", page["next"][kind])["discovery"]
            self.assertCountEqual(seen, expected)

    def test_question_stream_and_scope_do_not_depend_on_demand(self):
        query = ("--law", "invariant-transfer")
        order = call(*query)["discovery"]["question_order"]
        page = call(*BRIEF, *query, "--limit", "1")["discovery"]
        self.assertEqual(page["question_count"], len(order))
        self.assertEqual(page["question_order"], order[:1])
        self.assertEqual(page["law_order"], ["invariant-transfer"])
        more = call(*BRIEF, *query, "--cursor", page["next"]["question"],
                    "--max-bytes", "16384", "--limit", "32")["discovery"]
        self.assertEqual(more["question_order"], order[1:])
        self.assertEqual(page["snapshot"], more["snapshot"])
        self.assertFalse(more["incomplete"])
        self.assertNotIn("laws", more)
        search = call(*BRIEF, "--query", "Continuum mechanics")["discovery"]
        self.assertIn("P05", search["questions"])
        self.assertNotEqual(search["snapshot"], self.page["snapshot"])
        miss = call(*BRIEF, "--query", "zzxnmttq")["discovery"]
        self.assertEqual((miss["question_count"], miss["client_count"], miss["law_count"]), (0, 0, 0))
        self.assertFalse(miss["incomplete"])
        self.assertEqual(miss["status"], "open")


if __name__ == "__main__":
    unittest.main()

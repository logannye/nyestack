"""Check the public roadmap and trace against raw source inventories."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/engineering-mode"
sys.path.insert(0, str(SKILL / "scripts"))

import navigate


def read(name):
    return json.loads((SKILL / "references" / name).read_bytes())


def call(*args, reject=False):
    proc = subprocess.run([sys.executable, "-IB", SKILL / "scripts/navigate.py", *args],
                          cwd=ROOT, capture_output=True, timeout=40)
    if reject:
        if proc.returncode != 2 or proc.stdout or b"NYE-NAV-01" not in proc.stderr:
            raise AssertionError((args, proc.returncode, proc.stderr))
        return
    if proc.returncode or proc.stderr:
        raise AssertionError((args, proc.returncode, proc.stderr))
    data = json.loads(proc.stdout)
    if data["authority"] != "none":
        raise AssertionError("A dependency map must never authorize an action")
    return data


class Navigation(unittest.TestCase):
    def test_controls_and_executable_links(self):
        items = read("roadmap.json")["items"]
        self.assertEqual(call("check")["count"], len(items))
        self.assertEqual({i["id"] for i in call("list")["items"]}, items.keys())
        self.assertEqual({row["track"] for row in items.values() if row["status"] == "implemented"},
                         {"S1", "S2", "S3", "S4", "S5"})
        self.assertEqual({i["id"] for i in call("next")["items"]}, {"handoff", "swarm", "structural-search"})
        self.assertEqual(call("show", "federation")["status"], "held")
        self.assertEqual(call("show", "improvement")["blocked_by"], ["abstraction", "scheduling"])
        self.assertEqual({row["id"] for row in call("affected", "handoff")["reconsider"]},
                         {"abstraction", "scheduling", "method-chain", "improvement"})
        for item in items.values():
            for name in item["checks"]:
                self.assertTrue((ROOT / name).is_file(), name)
            if item["inspect"]:
                name, *args = item["inspect"].split()
                subprocess.run([sys.executable, "-IB", SKILL / "scripts" / name, *args],
                               cwd=ROOT, stdout=subprocess.DEVNULL, check=True, timeout=40)
        call("show", "not-known", reject=True)

    def test_dependency_errors_and_controls(self):
        class Source:
            resources = read("capability-index.json")["resources"]

            def table(self, name):
                return read(name) if name == "capabilities.json" else self.contents

        lib = Source()
        original = read("roadmap.json")
        for name, field, value in (("handoff", "requires", ["missing"]), ("swarm", "requires", ["swarm"]),
                                   ("composition", "requires", ["discovery-loop"]),
                                   ("recovery", "requires", ["handoff"]), ("swarm", "tools", ["missing.py"]),
                                   ("swarm", "tools", ["frontier_batch.py", "proof_brief.py"]),
                                   ("federation", "inspect", "route.py show"), ("handoff", "accept", "")):
            lib.contents = deepcopy(original)
            lib.contents["items"][name][field] = value
            with self.subTest(name=name, field=field), self.assertRaisesRegex(ValueError, "NYE-NAV-01"):
                navigate.roadmap(lib)
        lib.contents = dict(original, items=dict(reversed(list(original["items"].items()))))
        self.assertEqual(navigate.roadmap(lib), original["items"])

    def test_dependency_inventory_and_pinned_continuation(self):
        source = "NyeStack.InvariantTransfer.transport"
        raw = read("proof-shapes.json")["dependencies"]
        closure = {source}
        while True:
            prior = len(closure)
            closure.update(k for k, parents in raw.items() if closure.intersection(parents))
            if prior == len(closure):
                break
        page = call("impact", "invariant-transfer", "--limit", "2")
        self.assertEqual(page["root"], source)
        self.assertEqual(set(page["items"][0]["linked_questions"]), {"M30", "C22", "C68", "B21"})
        snapshot = page["snapshot"]
        items = page["items"][:]
        self.assertEqual(page["next_offset"], 2)
        while page["next_offset"] is not None:
            page = call("impact", "invariant-transfer", "--offset", str(page["next_offset"]),
                        "--snapshot", snapshot)
            items += page["items"]
        self.assertEqual(len(items), len({r["name"] for r in items}))
        self.assertEqual({r["name"] for r in items if r["profile"] == "core"}, closure)
        for item in items[1:]:
            if item["profile"] == "core":
                self.assertEqual(item["edge"], "core-reference")
                self.assertIn(item["via"], raw[item["name"]])
        self.assertIn(source, {r["name"] for r in
                              call("impact", "NyeStack.Transfer.interval", "--upstream")["items"]})
        call("impact", source, "--offset", "2", reject=True)
        call("impact", source, "--upstream", "--snapshot", snapshot, reject=True)
        call("impact", "unknown", reject=True)

    def test_branches_do_not_duplicate_a_shared_descendant(self):
        edges = {"source": ["c", "b"], "b": ["d"], "c": ["d"], "d": ["source"]}
        self.assertEqual(list(navigate.walk(edges, "source")), [("b", "source"), ("c", "source"), ("d", "b")])


if __name__ == "__main__":
    unittest.main()

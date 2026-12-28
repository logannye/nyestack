"""Compatibility and structural retrieval checks for the bounded discovery handoff."""

from copy import deepcopy
from itertools import permutations, product
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS))

import frontier
import frontier_plan as plan
import frontier_store as store
import frontier_work as work
from engine_io import Refusal, encode, key, sha


def structural_tools(test):
    """Supply missing discovery names only for synthetic searches. Any execution fails the test."""
    missing = [name for name in ("lean", "leanchecker") if not shutil.which(name)]
    if not missing:
        return
    folder = tempfile.TemporaryDirectory()
    test.addCleanup(folder.cleanup)
    root = Path(folder.name).resolve()
    for name in missing:
        tool = root / name
        tool.write_text('#!/bin/sh\n: > "$0.invoked"\nexit 99\n', encoding="utf-8")
        tool.chmod(0o700)
    test.addCleanup(lambda: test.assertEqual(list(root.glob("*.invoked")), []))
    search = patch.dict(os.environ, PATH=os.pathsep.join((str(root), os.environ["PATH"])))
    search.start()
    test.addCleanup(search.stop)


def submit(path, data, parent=None):
    raw = encode(data)
    return store.load(path, raw, sha(raw), data["view"]["provider"], parent)


def update(data):
    after = deepcopy(data)
    snap = after["view"]["current"]
    snap["epoch"] += 1
    snap.update(head=key(["v", snap["epoch"]]), acquisition=key(["a", snap["epoch"]]))
    return after


def challenge(data, i):
    return frontier.request(key(data), key([data["view"]["current"]["epoch"], i]), data["view"]["provider"])


def exhaust(path, data, n=64):
    for i in range(n):
        worker = f"w{i % len(data['dispatch']['workers'])}"
        p = store.exchange(path, worker, challenge(data, i), data["view"]["provider"])
        if p["state"] != "assigned":
            return p["state"]
        res = store.exchange(path, worker, work.solve(p), data["view"]["provider"])
        if res["state"] != "recorded" or res["authority"] != "none":
            raise AssertionError("unreconciled proposal")
    raise AssertionError("queue did not terminate")


def bases(sig, fixed, source, goal):
    """Small exhaustive oracle. Try all typed permutations and all ground subtrees for the variable."""
    def instantiate(expr, symbols, value):
        if isinstance(expr, dict):
            return value
        return [symbols[expr[0]], *(instantiate(c, symbols, value) for c in expr[1:])]

    def parts(term):
        yield term
        for child in term[1:]:
            yield from parts(child)

    change = [i for i, op in enumerate(sig) if i not in fixed and op["args"]]
    for perm in permutations(change):
        replace = dict(enumerate(range(len(sig))))
        replace.update(zip(change, perm))
        if all(sig[i] == sig[replace[i]] for i in change):
            if any(instantiate(source, replace, value) == goal for value in parts(goal)):
                return True
    return False


class StructuralTests(unittest.TestCase):
    def test_permutation_oracle(self):
        sig = frontier.example(key("demo"))["view"]["signature"]
        x = dict(variable=0, sort=0)
        left = [[0], [1], [2, x], [3, [3, x]], [3, [2, x]], [6, x], [4, x, x], [5, [3, x], x]]
        right = [[i] for i in (0, 1)] + [[i, [j]] for i, j in product((2, 3, 6), range(2))]
        right += [[i, a, b] for i, a, b in product((4, 5), right[:4], right[:2])]
        right += [[i, [j, [k, [0]]]] for i, j, k in product((2, 3, 6), repeat=3)]
        for fixed, goal in product(([6], [2, 3, 6]), right):
            fragment = dict(signature=sig, fixed=fixed, goal=goal, patterns=left)
            hits = work.search(fragment)
            expected = [i for i, source in enumerate(left) if bases(sig, fixed, source, goal)]
            self.assertEqual([h["position"] for h in hits], expected, fragment)
            self.assertEqual(work.check_hits(fragment, hits), key(hits))

    def test_independent_checker_rejects_forged_substitutions(self):
        sig = frontier.example(key("demo"))["view"]["signature"]
        x = dict(variable=0, sort=0)
        f = dict(signature=sig, fixed=[6], goal=[4, [2, [0]], [2, [0]]],
                 patterns=[[5, [3, x], [3, x]], [4, [3, x], [2, x]]])
        hit = dict(position=0, arguments=[[0, [0]]], renames=[[3, 2], [5, 4]])
        self.assertEqual(work.search(f), [hit])
        for edit in (dict(position=True), dict(position=-1), dict(arguments=[[0, [1]]]),
                     dict(renames=[[3, 6]]), dict(renames=[[3, 2], [5, 4], [2, 3]]),
                     dict(position=1, renames=[[3, 2]]), dict(renames=[[5, 4], [3, 2]]),
                     dict(renames=[[0, 1]]), dict(renames=[[3, 2], [3, 2]])):
            with self.subTest(edit=edit), self.assertRaises(Refusal):
                work.check_hits(f, [dict(hit, **edit)])
        with self.assertRaises(Refusal):
            work.check_hits(f, [hit, hit])
        with self.assertRaises(Refusal):
            work.search(dict(f, patterns=f["patterns"] * 17))

    def test_sorts_polarity_and_occurrences(self):
        sig = [dict(args=args, result=result) for args, result in
               [([], 0), ([], 1), ([0], 1), ([1], 1), ([1], 1), ([0, 1], 1), ([1, 0], 1)]]
        x = dict(variable=2, sort=1)
        fragment = dict(signature=sig, fixed=[4], goal=[3, [1]], patterns=[[4, x], [2, [0]], [3, x]])
        self.assertEqual([i["position"] for i in work.search(fragment)], [2])
        self.assertEqual(work.search(dict(fragment, goal=[5, [0], [1]], patterns=[[6, x, [0]]])), [])
        with self.assertRaises(Refusal):
            work.search(dict(fragment, goal=[3, [0]]))


class HandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.provider = frontier.installed()

    def setUp(self):
        structural_tools(self)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name).resolve() / "frontier.db"
        self.data = frontier.example(self.provider)
        self.active = self.data["view"]["current"]

    def test_missing_proof_tools_refuse_the_view_before_writing(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("python3", "ssh-keygen"):
                (Path(folder) / name).symlink_to(shutil.which(name))
            with patch.dict(os.environ, PATH=folder):
                with self.assertRaisesRegex(Refusal, r"guide\..*Restore the approved guide closure and tools"):
                    submit(self.db, self.data)
                self.assertFalse(self.db.exists())
        self.assertEqual(submit(self.db, self.data)["jobs"], 8)

    def test_three_views_and_both_query_directions(self):
        begin = submit(self.db, self.data)
        self.assertEqual(begin["jobs"], 8)
        self.assertEqual(exhaust(self.db, self.data), "empty")
        result = store.inspect(self.db, key(self.data), audit=True)
        self.assertEqual(result["states"], {"returned": 8})
        self.assertEqual(result["authority"], "none")
        self.assertEqual(result["charged"], 8)
        self.assertEqual(result["plan"]["questions"], self.data["questions"])
        self.assertTrue(all(r["audit"] == "matched" for r in result["rows"]))
        self.assertEqual(set(result["sources"]), {key(v) for v in ("exact", "general", "other", "fixed")})
        self.assertEqual(len(result["plan"]["groups"]), 3)
        first = store.inspect(self.db, key(self.data), limit=3)
        tail = store.inspect(self.db, key(self.data), start=first["next"], revision=first["revision"])
        self.assertEqual([r["number"] for r in first["rows"] + tail["rows"]], list(range(8)))
        for v in result["sources"]:
            reverse = store.inspect(self.db, key(self.data), supplier=v, audit=True)
            group = [row["target"] for row in reverse["rows"] if row["leads"]]
            forward = [row["target"] for row in result["rows"] if any(h["version"] == v for h in row["leads"])]
            self.assertEqual(group, forward)
            self.assertEqual(len(group), 1)
            self.assertEqual({u["external"] for u in result["plan"]["groups"][group[0]]["uses"]},
                             set(self.data["questions"]))
        self.assertEqual(result["sources"][key("general")]["premises"], [[2, dict(variable=0, sort=0)]])
        self.assertTrue({"compose-guarantees", "formalize-mathematics", "verify-contracts"} <=
                        set(result["plan"]["projection"]["required"]))
        with store.transaction(self.db) as db:
            self.assertEqual(store.original(db, begin["cut"])["view"], self.data["view"])

    def test_sharding_preserves_occurrences_under_reordering(self):
        expected = None
        for n in (1, 2, 32):
            data = deepcopy(self.data)
            data["dispatch"]["chunk"] = n
            if n == 2:
                data["library"].reverse()
            db = self.db.with_name(f"shard{n}")
            submit(db, data)
            self.assertEqual(exhaust(db, data), "empty")
            out = store.inspect(db, key(data), audit=True)
            actual = sorted((row["target"], encode(h)) for row in out["rows"] for h in row["leads"])
            if expected is None:
                expected = actual
            self.assertEqual(actual, expected)
            self.assertEqual(sum(len(g["uses"]) for g in out["plan"]["groups"].values()), 6)

    def test_distinct_answer_types_deadlines_and_direct_routes(self):
        for change in ("context", "answer_type", "acceptance"):
            data = deepcopy(self.data)
            data["questions"][key("words")][change] = key("different")
            info, _, _ = plan.prepare(data, self.provider)
            self.assertEqual(len(info["groups"]), 6)
        self.active["methods"].clear()
        self.active["clients"][0]["budget"] = 0
        self.active["clients"][1]["deadline"] = self.active["at"]
        result = submit(self.db, self.data)
        self.assertEqual(result["jobs"], 0)
        out = store.inspect(self.db, key(self.data))
        self.assertEqual(len(out["plan"]["groups"]), 1)
        self.assertTrue(all(u["method"] is None and not u["schedulable"]
                            for row in out["plan"]["groups"].values() for u in row["uses"]))

    def test_withdraw_both_and_restore_under_fresh_identity(self):
        self.data["library"][0]["requires"] = [key("first")]
        submit(self.db, self.data)
        older = key(self.data)
        first = update(self.data)
        first["view"]["current"]["evidence"][0]["body"]["state"] = "withdrawn"
        submit(self.db, first, older)
        restored = None
        for i, item in enumerate((first, update(first))):
            if i:
                item["view"]["current"]["evidence"][1]["body"]["state"] = "withdrawn"
                submit(self.db, item, key(first))
                restored = update(item)
            report = store.inspect(self.db, key(item))
            self.assertEqual(len(report["wake"]), 2)
            self.assertEqual(report["plan"]["eligible"], 4)
            group = next(g for g in report["plan"]["groups"].values() if g["goal"] == [2, [0]])
            self.assertEqual([u["position"] for u in group["uses"]], [0, 1, 0, 1])
            for client in report["plan"]["projection"]["clients"].values():
                self.assertEqual(len(client["offers"]), 2)
                port = next(o for o in client["offers"] if o["method"] == key("left"))["ports"][0]
                self.assertEqual(port["state"], "reopen")
                self.assertFalse(port["live"])
                self.assertEqual(port["alternatives"], [] if i else [key("spare")])
        fresh = restored["view"]["current"]
        new = deepcopy(fresh["evidence"][0])
        new["body"].update(version=key("restored"), state="usable")
        fresh["evidence"].append(new)
        for client in fresh["clients"]:
            client["choices"][0]["pins"] = [key("restored")] * 2
        submit(self.db, restored, key(item))
        status = store.inspect(self.db, key(restored))
        for client in status["plan"]["projection"]["clients"].values():
            self.assertEqual(client["offers"][0]["reason"], "replay-required")
        self.assertEqual(status["authority"], "none")
        with store.transaction(self.db) as db:
            self.assertEqual(store.original(db, older), self.data)
        with self.assertRaises(Refusal):
            store.inspect(self.db, older)


    def test_profile_mismatch_dependency_state_and_untrusted_rows(self):
        for field, different in [("direction", "reverse"), ("observable", key("residue")), ("units", key("new")),
                                 ("assumptions", key("postulate")), ("domain", key("domain"))]:
            data = deepcopy(self.data)
            for source in data["library"]:
                source["profile"] = dict(source["profile"], **{field: different})
            _, _, (_, _, jobs) = plan.prepare(data, self.provider)
            self.assertFalse(jobs)
        first, spare = self.active["evidence"]
        spare["body"]["earlier"] = [first["body"]["version"]]
        first["body"]["state"] = "opposed"
        for row in self.data["library"]:
            row["requires"] = [spare["body"]["version"]]
        self.assertEqual(plan.prepare(self.data, self.provider)[0]["eligible"], 0)
        for path in ("library", "methods", "evidence"):
            data = deepcopy(self.data)
            (data if path == "library" else data["view"]["current"])[path][0]["reader"] = key("private")
            with self.assertRaises(Refusal):
                submit(self.db, data)
        self.assertFalse(self.db.exists())
        self.data["library"][0]["premises"] = [[2, dict(variable=7, sort=0)]]
        with self.assertRaises(Refusal):
            submit(self.db, self.data)

    def test_replacement_must_preserve_versions_scope_costs_and_question(self):
        self.active["clients"][0]["attempts"].append(dict(id=key("paid"), cost=1, outcome="failed"))
        submit(self.db, self.data)
        original = key(self.data)
        for path, value in (
            (["view", "consumer"], key("foreign")),
            (["view", "theory"], key("other-theory")),
            (["view", "current", "gate", "scope"], key("scope-change")),
            (["view", "current", "clients", 0, "attempts"], []),
            (["view", "current", "clients", 0, "goal"], [4, [1], [1]]),
            (["view", "current", "epoch"], 1),
            (["questions", key("words"), "acceptance"], key("easier")),
            (["library", 0, "origin"], key("different")),
            (["fixed"], []),
        ):
            replacement = update(self.data)
            field = replacement
            for step in path[:-1]:
                field = field[step]
            field[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(Refusal):
                submit(self.db, replacement, original)
            self.assertEqual(store.inspect(self.db, original)["epoch"], 1)
        retired = update(self.data)
        retired["library"].pop()
        retired["library"][0]["state"] = "withdrawn"
        submit(self.db, retired, original)
        reinstated = update(retired)
        reinstated["library"].append(self.data["library"][-1])
        with self.assertRaises(Refusal):
            submit(self.db, reinstated, key(retired))
        reinstated["library"].pop()
        reinstated["library"][0]["state"] = "usable"
        with self.assertRaises(Refusal):
            submit(self.db, reinstated, key(retired))

    def test_file_boundary_limits_and_recovery(self):
        for path, value in (("capacity", 0), ("credits", True), ("lease_seconds", -5), ("chunk", 33),
                            ("workers", {"foo": dict(host="host/private", slots=1)})):
            data = deepcopy(self.data)
            data["dispatch"][path] = value
            with self.subTest(path=path), self.assertRaises(Refusal):
                submit(self.db, data)
        for raw in (b'{"schema":"a","schema":"b"}', b'{"x":1.2}', b"[]", b'"\xff"'):
            with self.assertRaises(Refusal):
                store.load(self.db, raw, sha(raw), self.provider)
        with self.assertRaises(Refusal):
            store.load(self.db, encode(self.data), key("tampered"), self.provider)
        with self.assertRaises(Refusal):
            store.load(self.db, encode(self.data), key(self.data), key("untrusted"))
        self.assertFalse(self.db.exists())
        submit(self.db, self.data)
        link = self.db.with_suffix(".link")
        link.symlink_to(self.db)
        with self.assertRaises(Refusal):
            store.inspect(link, key(self.data))
        self.db.chmod(0o644)
        with self.assertRaises(Refusal):
            store.inspect(self.db, key(self.data))
        self.db.chmod(0o600)
        self.assertEqual(submit(self.db, self.data)["revision"], 1)

    def test_new_supplier_wakes_waiting_contexts_without_changing_the_claim(self):
        data = update(self.data)
        self.data["library"] = []
        self.assertEqual(submit(self.db, self.data)["jobs"], 0)
        self.assertEqual(submit(self.db, data, key(self.data))["jobs"], 8)
        self.assertEqual(exhaust(self.db, data), "empty")
        one = store.inspect(self.db, key(data), supplier=key("other"))
        self.assertEqual(len(one["wake"]), 2)
        self.assertEqual(len(one["sources"]), 1)
        self.assertEqual(one["plan"]["questions"], self.data["questions"])
        self.assertEqual(one["authority"], "none")


if __name__ == "__main__":
    unittest.main()

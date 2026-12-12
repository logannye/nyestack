"""Exercise the public predicates on isolated, synthetic recipient observations."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
AUTH = run_path(str(SKILLS / "enforce-authority/scripts/check.py"))
FLOW = run_path(str(SKILLS / "protect-data-flow/scripts/check.py"))


def queue_fixture():
    """All seven requests end at one synthetic worker with a separate committed ledger."""
    grant = dict(principal="p", tenant="t", resource="r", action="send")
    others = dict(principal="x", tenant="u", resource="s", action="view")
    policy = dict(grant=grant, others=others, queued_at=0, effect_at=1, expires_at=2)
    requests = {"granted": grant, "revoked": grant, "expired": grant, "other_tenant": dict(grant, tenant="u"),
                "other_principal": dict(grant, principal="x"), "other_action": dict(grant, action="view"),
                "other_resource": dict(grant, resource="s")}
    observations = {}
    for name, request in requests.items():
        at = 2 if name == "expired" else 1
        cutoff = 1 if name == "revoked" else 2
        ledger = []
        if at < cutoff and request == grant:
            ledger.append({"scope": request.copy(), "at": at})
        observations[name] = dict(request=request.copy(), queued_at=0, effect_at=at,
                                  revoked_at=1 if name == "revoked" else None,
                                  decision="allow" if ledger else "deny", effects=ledger)
    return policy, {"cases": observations}


class AuthorityTests(unittest.TestCase):
    def test_separate_commit_and_deny_checks(self):
        policy, facts = queue_fixture()
        self.assertEqual(AUTH["check"](policy, facts), {"allowed": 1, "denied": 6, "committed": 1})
        for name, row in facts["cases"].items():
            with self.subTest(case=name):
                decision = deepcopy(facts)
                decision["cases"][name]["decision"] = "deny" if name == "granted" else "allow"
                with self.assertRaisesRegex(ValueError, name + r"\.decision"):
                    AUTH["check"](policy, decision)
                sink = deepcopy(facts)
                effects = sink["cases"][name]["effects"]
                if name == "granted":
                    effects.clear()
                else:
                    effects.append(dict(scope=row["request"], at=row["effect_at"]))
                with self.assertRaisesRegex(ValueError, name + r"\.effects"):
                    AUTH["check"](policy, sink)

    def test_granted_request_cannot_commit_twice_or_elsewhere(self):
        policy, facts = queue_fixture()
        events = facts["cases"]["granted"]["effects"]
        events.append(events[0].copy())
        with self.assertRaisesRegex(ValueError, "granted.effects"):
            AUTH["check"](policy, facts)
        events.pop()
        events[0]["scope"]["tenant"] = "u"
        with self.assertRaisesRegex(ValueError, "wrong effect"):
            AUTH["check"](policy, facts)
        events[0]["scope"]["tenant"] = "t"
        events[0]["at"] = True
        with self.assertRaisesRegex(ValueError, "tick"):
            AUTH["check"](policy, facts)

    def test_time_and_case_identity(self):
        policy, facts = queue_fixture()
        for key, value in (("queued_at", False), ("effect_at", 1.0), ("expires_at", 1), ("queued_at", -1)):
            with self.assertRaises(ValueError):
                AUTH["validate"]({**policy, key: value})
        for field, value in (("revoked_at", True), ("revoked_at", None), ("effect_at", 2)):
            trace = deepcopy(facts)
            trace["cases"]["revoked"][field] = value
            with self.assertRaisesRegex(ValueError, "revoked"):
                AUTH["check"](policy, trace)
        facts["cases"]["other_action"] = facts["cases"]["other_resource"]
        with self.assertRaisesRegex(ValueError, "other_action"):
            AUTH["check"](policy, facts)
        with self.assertRaisesRegex(ValueError, "control repeats"):
            AUTH["validate"]({**policy, "others": policy["grant"]})


def digest(text):
    return sha256(text.encode("ascii")).hexdigest()


class FlowTests(unittest.TestCase):
    def setUp(self):
        # The public status can change. A public audit count remains one in every run.
        self.policy = {"contexts": [digest("0"), digest("1")], "variants": [digest("x"), digest("y")],
                       "public": {"status": [digest("off"), digest("on")], "count": [digest("1")] * 2},
                       "released": {"viewer": [digest("x"), digest("y"), digest("x")]}}
        self.facts = {}
        for run, flag, note in (("base", 0, "x"), ("public_change", 1, "x"), ("private_change", 0, "y")):
            outputs = dict(viewer=digest(note), count=digest("1"), status=digest("on" if flag else "off"))
            self.facts[run] = dict(context=digest(str(flag)), variant=digest(note), channels=outputs)

    def test_private_variation_and_legitimate_release(self):
        self.assertEqual(FLOW["check"](self.policy, self.facts), {"runs": 3, "public": 2, "released": 1})
        for name in ("status", "count", "viewer"):
            trace = deepcopy(self.facts)
            leaked = digest("synthetic disclosure")
            trace["private_change"]["channels"][name] = leaked
            with self.assertRaisesRegex(ValueError, "private_change.channels." + name) as error:
                FLOW["check"](self.policy, trace)
            self.assertNotIn(leaked, str(error.exception))

    def test_quiet_output_or_missing_capture_is_not_evidence(self):
        for key in ("private_change", "public_change"):
            quiet = deepcopy(self.facts)
            quiet[key]["channels"] = quiet["base"]["channels"]
            with self.assertRaisesRegex(ValueError, key):
                FLOW["check"](self.policy, quiet)
        for value in ("status", "count", "viewer"):
            missing = deepcopy(self.facts)
            del missing["base"]["channels"][value]
            with self.assertRaisesRegex(ValueError, "base.channels"):
                FLOW["check"](self.policy, missing)
        self.facts["base"]["channels"]["new_sink"] = digest("unknown")
        with self.assertRaisesRegex(ValueError, "base.channels"):
            FLOW["check"](self.policy, self.facts)

    def test_fixed_context_and_distinct_controls(self):
        for key in ("contexts", "variants"):
            with self.assertRaisesRegex(ValueError, "repeats"):
                FLOW["validate"]({**self.policy, key: [digest("same")] * 2})
        for group, count in (("public", 2), ("released", 3)):
            with self.assertRaisesRegex(ValueError, "inert"):
                FLOW["validate"]({**self.policy, group: {"sink": [digest("same")] * count}})
        with self.assertRaisesRegex(ValueError, "ambiguous release"):
            FLOW["validate"]({**self.policy, "public": {"viewer": self.policy["contexts"]}})
        self.facts["private_change"]["context"] = digest("different")
        with self.assertRaisesRegex(ValueError, "incomparable"):
            FLOW["check"](self.policy, self.facts)


class SecurityBoundaryTests(unittest.TestCase):
    def test_registered_examples_are_independent_and_sensitive(self):
        for module in (AUTH, FLOW):
            policy, good, bad = module["example"]()
            self.assertTrue(module["check"](policy, good))
            with self.assertRaisesRegex(ValueError, "revoked.effects|private_change.channels.trace"):
                module["check"](policy, bad)
            self.assertEqual(module["example"](), (policy, good, bad))
            for value in (None, 0, True, "skipped", [], {}, {**policy, "omit": True}):
                with self.assertRaises(ValueError):
                    module["check"](value, good)
                with self.assertRaises(ValueError):
                    module["check"](policy, value)
            with self.assertRaises(ValueError):
                module["check"](policy, {**good, "unused": []})

    def test_missing_required_probe(self):
        policy, facts, _ = AUTH["example"]()
        del facts["cases"]["revoked"]
        with self.assertRaisesRegex(ValueError, "facts.cases"):
            AUTH["check"](policy, facts)
        policy, facts, _ = FLOW["example"]()
        del facts["public_change"]
        with self.assertRaisesRegex(ValueError, "facts"):
            FLOW["check"](policy, facts)

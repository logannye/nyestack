"""Check the serial assignment decisions inside a controller transaction.

Two skills, one dependency, seven events. Each prefix gets a fresh ID for the
next grant, both reopen choices and both possible reports for every issued ID.
Rejections terminate that branch. Histories include no-op reopens and repeated
reports. Storage races and the provenance of evidence are separate checks.
"""

from pathlib import Path
from runpy import run_path
import unittest


SCRIPT = Path(__file__).resolve().parents[2] / "skills/engineering-mode/scripts/session.py"
TRANSITION = run_path(str(SCRIPT))["transition"]
SOURCE, DERIVED = "reconcile-data", "verify-incremental-computation"
EDGES = [{"first": SOURCE, "then": DERIVED}]


def grant(key, *skills):
    return {"kind": "assign", "assignment": key, "skills": list(skills)}


def report(key, verdict="pass"):
    return {"kind": "record", "assignment": key, "verdict": verdict}


def reopen(skill):
    return {"kind": "reopen", "skill": skill}


def snapshot(history):
    """Read the lifetime of each grant directly from subsequent events.

    In this two-node graph only a source-only grant can survive a reopen,
    and then only when the reopened decision was the derived result.
    """
    active = {SOURCE: None, DERIVED: None}
    for i, event in enumerate(history):
        if event["kind"] != "assign":
            continue
        suffix = history[i + 1:]
        if any(e["kind"] == "reopen" and (e["skill"] == SOURCE or DERIVED in event["skills"]) for e in suffix):
            continue
        key = event["assignment"]
        status = next((e["verdict"] for e in suffix if e["kind"] == "record" and e["assignment"] == key), "assigned")
        for skill in event["skills"]:
            active[skill] = {"assignment": key, "status": status}
    return active


def choices(history, active):
    """Enumerate requests and whether the controller may commit them."""
    key = f"attempt-{len(history)}"
    first, second = active[SOURCE], active[DERIVED]
    yield grant(key, SOURCE), first is None
    yield grant(key, DERIVED), second is None and first is not None and first["status"] == "pass"
    yield grant(key, SOURCE, DERIVED), False
    yield reopen(SOURCE), True
    yield reopen(DERIVED), True
    for event in history:
        if event["kind"] == "assign":
            key = event["assignment"]
            current = {"assignment": key, "status": "assigned"} in active.values()
            for verdict in ("pass", "fail"):
                yield report(key, verdict), current


def explore(step):
    frontier = [()]
    checked = accepted = 0
    for _ in range(7):
        following = []
        for history in frontier:
            expected = snapshot(history)
            for event, legal in choices(history, expected):
                trace = history + (event,)
                checked += 1
                state = snapshot(history)
                try:
                    actual = step(state, EDGES, event)
                except ValueError as error:
                    if legal:
                        raise AssertionError(f"rejected legal trace {trace}") from error
                else:
                    if not legal:
                        raise AssertionError(f"accepted invalid trace {trace}")
                    if actual != snapshot(trace):
                        raise AssertionError(f"wrong state {actual} after {trace}")
                    following.append(trace)
                    accepted += 1
                if state != expected:
                    raise AssertionError(f"mutated input on {trace}")
        frontier = following
    return checked, accepted


class SessionProtocol(unittest.TestCase):
    def test_every_bounded_history(self):
        def reverse_storage_order(state, edges, event):
            return dict(reversed(TRANSITION(state, edges, event).items()))

        self.assertEqual(explore(TRANSITION), (11219, 4543))
        self.assertEqual(explore(reverse_storage_order), (11219, 4543))

    def test_replaced_worker_cannot_report_for_its_successor(self):
        def confuse_attempts(state, edges, event):
            current = state[SOURCE]
            if event["kind"] == "record" and current and current["status"] == "assigned":
                event = dict(event, assignment=current["assignment"])
            return TRANSITION(state, edges, event)

        with self.assertRaisesRegex(AssertionError, "accepted invalid trace"):
            explore(confuse_attempts)

    def test_peer_and_transitive_reopen_preserves_independent_review(self):
        peer, consumer, other = "verify-numerics", "measure-performance", "design-interface"
        edges = EDGES + [{"first": DERIVED, "then": consumer}]
        state = dict.fromkeys([SOURCE, DERIVED, peer, consumer, other])
        for event in (grant("a", SOURCE), report("a"), grant("b", DERIVED, peer),
                      report("b"), grant("c", consumer), grant("d", other), report("d")):
            state = TRANSITION(state, edges, event)
        for trigger, cleared in ((SOURCE, {SOURCE, DERIVED, peer, consumer}), (peer, {DERIVED, peer, consumer})):
            with self.subTest(trigger=trigger):
                changed = TRANSITION(state, edges, reopen(trigger))
                self.assertEqual(changed, {k: None if k in cleared else v for k, v in state.items()})
                with self.assertRaises(ValueError):
                    TRANSITION(changed, edges, report("c"))


if __name__ == "__main__":
    unittest.main()

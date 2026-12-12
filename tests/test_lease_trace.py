"""Distinguish the documented TLC witness from a tool failure or an unrelated trace."""

import contextlib
import io
import unittest

from check_formal_examples import check_lease_trace


def trace(states):
    return "Error: Invariant FreshAtCommit is violated.\n" + "".join(
        f"State {step}: <{action}>\n/\\ write = [token |-> {token}, grantAtCommit |-> {grant}]\n"
        f"/\\ current = {current}\n\n"
        for step, (action, current, token, grant) in enumerate(states, 1)
    )


class LeaseWitnessTests(unittest.TestCase):
    """Exercise the output reader without needing Java for local unit tests."""

    def test_requires_grant_change_before_stale_commit(self):
        start = ("Initial predicate", 1, 0, 0)
        grant = ("Reassign", 2, 0, 0)
        stale = ("Commit", 2, 1, 2)
        valid = trace([start, grant, stale])
        with contextlib.redirect_stdout(io.StringIO()):
            check_lease_trace(valid)
        for bad in ("Parse error", valid.replace("FreshAtCommit", "Other"),
                    trace([start, stale]), trace([start, stale, grant]),
                    trace([start, grant, ("Commit", 2, 2, 2)])):
            with self.subTest(output=bad), self.assertRaises(RuntimeError):
                check_lease_trace(bad)

"""Measure cold planning on generated single-repository call chains; no network, CI or distributed claims."""

import json
import platform
from pathlib import Path
import statistics
import sys
import time

from plan import plan

POLICY = json.loads(Path(__file__).with_name("policy.json").read_text())


def suffix(n):
    chars = []
    while True:
        n, digit = divmod(n, 26)
        chars.append(chr(97 + digit))
        if not n:
            return "".join(chars)
        n -= 1


def fixture(size):
    base = {"src/store.py": "def publish(): return 1"}
    name, function = "store", "publish"
    for i in range(size):
        caller = "link_" + suffix(i)
        base["src/" + caller + ".py"] = f"from {name} import {function} as next_step\ndef step(): return next_step()"
        name, function = caller, "step"
    base["src/entry_api.py"] = f"from {name} import step\ndef run(): return step()"
    candidate = dict(base)
    candidate["src/store.py"] = "def publish(): return 2"
    return {**POLICY, "approved_direct_callers": ["link_a.step"]}, base, candidate


def main():
    measurements = []
    for n in (1000, 10000, 25000):
        policy, base, candidate = fixture(n)
        seconds = []
        for _ in range(3):
            start = time.perf_counter()
            decision = plan(policy, base, candidate)
            seconds.append(time.perf_counter() - start)
            assert decision["status"] == "planned" and "bounded-protocol" in decision["integration"]
        measurements.append({"modules_per_tree": len(base), "edges_per_tree": n + 1,
                             "seconds": [round(s, 4) for s in seconds],
                             "median_seconds": round(statistics.median(seconds), 4)})
    print(json.dumps({"python": sys.version.split()[0], "platform": platform.platform(),
                      "method": "Two complete static parses per plan; in-memory synthetic Python subset. Fixture generation excluded. Three serial repetitions on one host.",
                      "measurements": measurements}, indent=2))


if __name__ == "__main__":
    main()

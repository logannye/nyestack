"""Check the public scalar reflection CLI against minors and direct witness evaluation."""

from fractions import Fraction as F
import hashlib
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/check-field-reconstruction"


def case(a, b, d):
    return dict(times=[1, 2], correlator={"2": a, "3": b, "4": d})


class ReflectionTests(unittest.TestCase):
    def invoke(self, data, *, path="-", error=None):
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        run = subprocess.run([sys.executable, "-IB", "scripts/reflection.py", path], cwd=SKILL,
                             input=raw if path == "-" else b"", timeout=15, capture_output=True)
        if error:
            self.assertEqual(run.returncode, 2, run)
            self.assertEqual(run.stdout, b"")
            self.assertIn(error, run.stderr.decode())
            self.assertIn(b"rerun", run.stderr)
            self.assertNotIn(b"Traceback", run.stderr)
            return
        self.assertEqual(run.returncode, 0, run)
        self.assertEqual(run.stderr, b"")
        self.assertLess(len(run.stdout), 65536)
        report = json.loads(run.stdout)
        self.assertEqual(report["input_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(report["scope"], "finite_scalar_reflection_form")
        return report

    def verify(self, data, rank):
        report = self.invoke(data)
        times, samples = data["times"], data["correlator"]
        self.assertEqual(report["times"], times)
        if rank is not None:
            self.assertEqual(report["result"], "positive_semidefinite")
            self.assertEqual(report["rank"], rank)
            self.assertEqual(report["nullity"], len(times) - rank)
            self.assertNotIn("witness", report)
            return
        self.assertEqual(report["result"], "violated")
        v = list(map(F, report["witness"]))
        self.assertEqual(len(v), len(times))
        value = sum(v[i]**2 * F(samples[str(2*t)]) for i, t in enumerate(times))
        for i, t in enumerate(times):
            for j in range(i):
                value += 2 * v[i] * v[j] * F(samples[str(t + times[j])])
        self.assertLess(value, 0)
        self.assertEqual(str(value), report["quadratic_form"])

    def test_example_and_singular_neighbor(self):
        raw = (SKILL / "examples/example.json").read_bytes()
        report = self.invoke(raw, path="examples/example.json")
        self.assertEqual(report, self.invoke(raw))
        self.assertEqual(report["result"], "violated")
        self.assertEqual(report["witness"], ["-3/4", "1"])
        self.assertEqual(report["quadratic_form"], "-1/16")
        self.verify(case(1, "3/4", "9/16"), rank=1)

    def test_one_time_and_all_small_two_by_two_forms(self):
        for a in (-1, 0, 1):
            self.verify(dict(times=[1_000_000], correlator={"2000000": a}), a if a >= 0 else None)
        for a, b, d in product((-1, 0, 1), repeat=3):
            with self.subTest(a=a, b=b, d=d):
                determinant = a*d - b*b
                rank = None
                if min(a, d, determinant) >= 0:
                    rank = 2 if determinant else int(bool(a or d))
                self.verify(case(a, b, d), rank)

    def test_sparse_times_and_null_directions(self):
        for a, b, c, d, e, f in [
                (0, 0, 0, 1, 2, 1),     # All leading minors vanish despite a negative direction.
                (1, 1, 1, 1, 2, 4),     # Zero pivot with coupling after one elimination.
                (1, 1, 1, 1, 1, 2),
                (1, 1, 1, 1, 1, 1),
                (4, -3, -3, 4, -3, 4),  # Every proper principal submatrix is positive definite.
                (4, 1, -1, 4, 1, 4)]:
            singles = [a, d, f]
            pairs = [a*d-b*b, a*f-c*c, d*f-e*e]
            det = a*d*f + 2*b*c*e - a*e*e - d*c*c - f*b*b
            rank = None
            if min(singles + pairs + [det]) >= 0:
                rank = int(any(singles)) + int(any(pairs)) + int(bool(det))
            data = dict(times=[1, 2, 4], correlator={"2": a, "3": b, "5": c, "4": d, "6": e, "8": f})
            with self.subTest(data=data):
                self.verify(data, rank)

    def test_cancellation_and_shared_time_sums(self):
        scale = 10**17
        for delta, rank in [(-1, None), (0, 1), (1, 2)]:
            self.verify(case(1, 1, f"{scale + delta}/{scale}"), rank)
        # C(s) = 1/s integrates products of independent monomials against dx/x on (0,1).
        data = dict(times=list(range(1, 9)), correlator={str(s): f"1/{s}" for s in range(2, 17)})
        self.verify(data, rank=8)
        data["correlator"]["16"] = 0
        self.verify(data, rank=None)

    def test_full_size_with_distinct_large_denominators(self):
        times = [2**i for i in range(8)]
        samples = {str(a+b): f"1/{10**18 - a - b}" for a in times for b in times}
        samples.update({str(2*a): 10**18 - 1 for a in times})
        self.verify(dict(times=times, correlator=samples), rank=8)  # Strict diagonal dominance.
        samples["256"] = 0
        self.verify(dict(times=times, correlator=samples), rank=None)

    def test_recoverable_format_errors(self):
        valid = dict(times=[1], correlator={"2": 1})
        for value in [True, 1.0, None, "1/0", "-1/-3", "3.5", "1/02", 10**18, "1/" + "9"*19]:
            with self.subTest(value=value):
                self.invoke(case(1, value, 1), error="correlator['3']")
        for token in ("NaN", "Infinity", "-Infinity", "1e3", "1"*5000):
            self.invoke(('{"times":[1],"correlator":{"2":' + token + '}}').encode(), error="correlator['2']")
        for times in ([], [True], ["1"], [0], [-1], [1_000_001], [1, 1], [2, 1], list(range(1, 10))):
            self.invoke(dict(valid, times=times), error="times")
        self.invoke(dict(valid, extra=1), error="unknown field")
        self.invoke({}, error="correlator")
        self.invoke(dict(valid, correlator=[]), error="correlator")
        self.invoke(dict(valid, times=[1, 2]), error="Supply C(3)")
        self.invoke(dict(valid, correlator={"2": 1, "02": 0}), error="unused")
        self.invoke(b'{"times":[1],"correlator":{"2":0,"2":1}}', error="duplicate")
        self.invoke(b'{"times":[1],"times":[2],"correlator":{"4":1}}', error="duplicate")
        self.invoke(b'\xff', error="UTF-8")
        self.invoke(b'{', error="line 1")
        self.invoke(b'['*4000 + b']'*4000, error="UTF-8 JSON")
        self.invoke(b'', path="absent-input.json", error="absent-input.json")
        padded = json.dumps(valid).encode().ljust(65536)
        self.invoke(padded)
        self.invoke(padded + b" ", error="65536")

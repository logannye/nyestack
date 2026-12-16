"""Recompute bounded specialist reports. Successful replay preserves negative and unresolved outcomes."""

from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
S = run_path(str(HERE / "knowledge_store.py"))
need, fields, sha, parse = S["need"], S["fields"], S["sha"], S["parse"]

# Only pure, local readers with fixed arguments are enrolled. An archive cannot request arbitrary tools.
SPECIALISTS = {
    "analyze-quantum-spectra": "spectrum.py",
    "audit-fermion-algebra": "fermions.py",
    "calibrate-lattice-models": "match.py",
    "check-field-reconstruction": "reflection.py",
    "control-renormalization-flows": "flow.py",
    "establish-continuum-limits": "limit.py",
    "identify-quantum-subsystems": "subsystems.py",
    "prove-uniform-bounds": "bounds.py",
    "test-emergent-geometry": "geometry.py",
    "develop-mathematical-theory": "normalization.py",
    "prove-complexity-bounds": "reduction_chains.py",
    "evaluate-reasoning-agents": "replay.py",
    "discover-conjectures": "discover.py",
    "search-formal-proofs": "search.py",
}


def source(skill):
    need(skill in SPECIALISTS, skill, "require a signed, scoped review or enroll the specialist's pure checker")
    return HERE.parents[1] / skill / "scripts" / SPECIALISTS[skill]


def compute(skill, data):
    path = source(skill)
    code = S["read"](path)
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        main = root / path.name
        main.write_bytes(code)
        problem = root / "input.json"
        problem.write_bytes(data)
        args = [problem]
        if skill in ("develop-mathematical-theory", "prove-complexity-bounds"):
            values = parse(data)
            need(len(data) <= 32768, skill, "limit the bounded example to 32 KiB")
            api = run_path(str(main))
            if skill == "develop-mathematical-theory":
                need(type(values) is dict and 0 < len(values) <= 256 and all(
                    type(v) is list and all(type(i) is str for i in v) for v in values.values()),
                    skill, "give a finite closed graph with up to 256 labeled states")
                return api["classify"](values), sha(code)
            fields(values, "mapped_yes mapped_no required_yes required_no", skill)
            need(all(type(v) is int and abs(v) <= 10**9 for v in values.values()), skill,
                 "use four bounded integer thresholds")
            return {"preserves_gap": api["preserves_gap"](**values)}, sha(code)
        if skill in ("evaluate-reasoning-agents", "discover-conjectures"):
            values = parse(data)
            fields(values, "first second", skill)
            second = root / "second.json"
            # Both readers reference the original exact byte hashes of their independently frozen inputs.
            for dest, label in ((problem, "first"), (second, "second")):
                need(type(values[label]) is str, label, "preserve the original document text")
                dest.write_bytes(values[label].encode("utf-8"))
            args = [problem, second]
            if skill == "discover-conjectures":
                args.insert(0, "challenge")
        if skill == "search-formal-proofs":
            args.extend(["--depth", "12"])
        with tempfile.TemporaryFile() as out:
            proc = subprocess.run([sys.executable, "-IB", main, *args], cwd=folder, stdout=out, stderr=subprocess.PIPE,
                                  env={"LANG": "C.UTF-8"}, timeout=30)
            out.seek(0)
            raw = out.read(S["LIMIT"] + 1)
        need(proc.returncode == 0 and 0 < len(raw) <= S["LIMIT"], skill,
             f"no complete bounded report. Check the original problem and retry. {proc.stderr[:300]!r}")
        result = parse(raw)
        need(type(result) is dict and result and result.get("input_sha256", sha(data)) == sha(data), skill,
             "recover a complete report for the pinned input")
        return result, sha(code)


def verify(skill, files):
    fields(files, "problem report", skill)
    actual, source_hash = compute(skill, files["problem"])
    need(S["encode"](actual) == S["encode"](parse(files["report"])), skill,
         "report differs from independent replay. Keep failed and unresolved findings in the exact output")
    return {"skill": skill, "source_sha256": source_hash, "strength": "reproduced tool output",
            "outcome": actual, "limits": ["only the recorded tool output", "no promotion of its truth or authority"]}

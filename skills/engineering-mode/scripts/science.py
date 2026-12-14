"""Replay a scientific certificate against a controller-owned problem, or check a whole bundle."""

import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import sys
from types import ModuleType


ROOT = Path(__file__).resolve().parents[2]
LIMIT = 2 * 1024 * 1024
CYBERNETICS = {
    "identify-system-dynamics": "noiseless plant identification and structural ranks",
    "verify-regulation": "regulation with restricted observations and actions",
    "design-feedback-control": "static output feedback and nominal stability",
    "verify-robust-control": "robust box invariance and command bounds",
}
KINDS = {
    **CYBERNETICS,
    "formalize-mathematics": "propositional derivation",
    "solve-constraints": "Boolean satisfiability",
    "certify-optimization": "linear program",
    "certify-numerical-computation": "rational range",
    "perform-symbolic-computation": "polynomial identity",
    "control-statistical-error": "family rejection rule",
    "verify-exhaustive-search": "finite Boolean search",
    "analyze-dynamical-systems": "quadratic stability",
    "verify-differential-equations": "Dirichlet error bound",
    "verify-computational-models": "finite horizon reachability",
}


def fields(obj, path, *keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError(f"{path}: supply exactly these fields: {', '.join(keys) or '(none)'}")
    return obj


def integer(x, path, lo, hi):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError(f"{path}: supply an integer from {lo} through {hi}")
    return x


def array(x, path, lo, hi):
    if not isinstance(x, list) or not lo <= len(x) <= hi:
        raise ValueError(f"{path}: supply a list with {lo} to {hi} items")
    return x


def rational(x, path):
    if type(x) is int and abs(x) < 10**32:
        return Fraction(x)
    if isinstance(x, str) and re.fullmatch(r"-?[0-9]{1,32}(/[1-9][0-9]{0,31})?", x):
        return Fraction(x)
    raise ValueError(f"{path}: use an integer or signed fraction like \"-2/3\" "
                     "(positive denominator, at most 32 digits per part)")


def unique(pairs):
    obj = {}
    for name, value in pairs:
        if name in obj:
            raise ValueError(f"remove duplicate key {ascii(name)[:80]}")
        obj[name] = value
    return obj


def reject_float(_):
    raise ValueError('replace decimals and nonfinite values with exact integers or fractions like "1/2"')


def read(path):
    with path.open("rb") as f:
        data = f.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError(f"{path}: reduce this file to at most {LIMIT} bytes")
    try:
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                         parse_float=reject_float, parse_constant=reject_float)
        if not isinstance(obj, dict):
            raise ValueError("supply a JSON object")
        # Escaped lone surrogates can decode successfully but cannot identify UTF-8 text.
        json.dumps(obj, ensure_ascii=False).encode("utf-8")
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{path}: {exc}") from exc
    return obj, hashlib.sha256(data).hexdigest()


def system_digest(system):
    data = json.dumps(system, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def load_model():
    path = Path(__file__).resolve().with_name("cybernetics.py")
    source = path.read_bytes()
    model = ModuleType("cybernetics")
    exec(compile(source, str(path), "exec"), model.__dict__)
    sys.modules["cybernetics"] = model
    return hashlib.sha256(source).hexdigest()


def replay(skill, problem, evidence):
    if not isinstance(skill, str) or skill not in KINDS:
        raise ValueError("skill: choose a supported science checker from --help")
    identity = {}
    if skill in CYBERNETICS:
        fields(problem, "problem", "system", "claim")
        if not isinstance(problem["system"], dict):
            raise ValueError("problem.system: supply the versioned system object")
        identity = {"system_sha256": system_digest(problem["system"]), "model_sha256": load_model()}
    checker = ROOT / skill / "scripts" / "check.py"
    # Only load the allowlisted installed module. Hash and run the same bytes, bypassing stale caches.
    source = checker.read_bytes()
    source_hash = hashlib.sha256(source).hexdigest()
    module = {"__name__": skill, "__file__": str(checker)}
    exec(compile(source, str(checker), "exec"), module)
    status, details = module["check"](problem, evidence)
    if status not in ("verified", "refuted", "unresolved") or not isinstance(details, dict):
        raise ValueError(f"{skill}: invalid checker output, inspect the installed release")
    return {"status": status, "skill": skill, "scope": KINDS[skill],
            "checker_sha256": source_hash, "details": details, **identity}


def bundle(plan, evidence):
    fields(plan, "plan", "version", "checks")
    integer(plan["version"], "version", 1, 1)
    checks = {}
    for i, entry in enumerate(array(plan["checks"], "checks", 1, 32)):
        fields(entry, f"checks[{i}]", "id", "skill", "problem")
        key = entry["id"]
        if not isinstance(key, str) or not re.fullmatch("[a-z][a-z0-9-]{0,63}", key) or key in checks:
            raise ValueError(f"checks[{i}].id: use a unique short lowercase name starting with a letter")
        checks[key] = entry
    fields(evidence, "evidence", *checks)
    results = {}
    for key, entry in checks.items():
        try:
            results[key] = replay(entry["skill"], entry["problem"], evidence[key])
        except ValueError as exc:
            raise ValueError(f"{key}: {exc}") from exc
    statuses = {result["status"] for result in results.values()}
    status = "verified"
    if "refuted" in statuses:
        status = "refuted"
    elif "unresolved" in statuses:
        status = "unresolved"
    return {"status": status, "skill": "bundle", "scope": "conjunction", "checks": results}


def loop(plan, evidence):
    """Derive every question from one system, disallowing local replacements."""
    fields(plan, "plan", "version", "system", "checks")
    entries = []
    for i, entry in enumerate(array(plan["checks"], "checks", 1, 8)):
        fields(entry, f"checks[{i}]", "id", "skill", "claim")
        name = entry["skill"]
        if not isinstance(name, str) or name not in CYBERNETICS:
            raise ValueError(f"checks[{i}].skill: choose a cybernetics specialist")
        if name == "design-feedback-control" and (not isinstance(entry["claim"], dict)
                                                  or entry["claim"].get("mode") != "verify"):
            raise ValueError(f"checks[{i}].claim: synthesize separately, freeze K and use mode verify")
        entries.append({"id": entry["id"], "skill": name,
                        "problem": {"system": plan["system"], "claim": entry["claim"]}})
    result = bundle({"version": plan["version"], "checks": entries}, evidence)
    reports = result["checks"].values()
    digest = system_digest(plan["system"])
    if any(r["system_sha256"] != digest for r in reports) or len({r["model_sha256"] for r in reports}) != 1:
        raise ValueError("system or model checker changed during replay. Restore a single revision")
    return dict(result, skill="loop", scope="same-system conjunction", system_sha256=digest)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("skill", choices=[*KINDS, "bundle", "loop"])
    parser.add_argument("problem", type=Path, help="frozen claim or bundle plan (JSON)")
    parser.add_argument("evidence", type=Path, help="witness or evidence by check ID (JSON)")
    parser.add_argument("--expect", action="append", help="require this independently saved problem SHA-256")
    parser.add_argument("--expect-evidence", action="append", help="require this independently saved evidence SHA-256")
    args = parser.parse_args()
    for flag, pins in (("--expect", args.expect), ("--expect-evidence", args.expect_evidence)):
        if pins and len(pins) > 1:
            parser.error(f"repeated {flag} would replace a trusted digest. Supply one pin and rerun")
    problem, problem_hash = read(args.problem)
    if args.expect is not None and args.expect[0] != problem_hash:
        raise ValueError("problem digest changed: restore the frozen input or review the new claim")
    evidence, evidence_hash = read(args.evidence)
    if args.expect_evidence is not None and args.expect_evidence[0] != evidence_hash:
        raise ValueError("evidence digest changed: restore the recorded witness or repeat review")
    if args.skill == "loop":
        result = loop(problem, evidence)
    elif args.skill == "bundle":
        result = bundle(problem, evidence)
    else:
        result = replay(args.skill, problem, evidence)
    result.update(version=1, problem_sha256=problem_hash, evidence_sha256=evidence_hash,
                  runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    print(json.dumps(result, allow_nan=False))
    return 0 if result["status"] == "verified" else 1


if __name__ == "__main__":
    sys.modules["science"] = sys.modules[__name__]
    try:
        raise SystemExit(main())
    except (OSError, ValueError, ArithmeticError, RecursionError, ImportError) as error:
        print(f"Science check could not complete: {error}", file=sys.stderr)
        raise SystemExit(2)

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
INTERACTIONS = {
    "model-agent-interactions": "binary local rules and scheduled transitions",
    "analyze-interaction-networks": "timed opportunities for influence",
    "verify-coarse-graining": "exact controlled Markov aggregation",
    "analyze-collective-dynamics": "finite collective event probabilities",
}
RESILIENCE = {
    "compose-dynamical-systems": "simultaneous linear signals and stock balance",
    "analyze-stochastic-dynamics": "finite stationary laws and eventual hitting",
    "trace-cascades": "least closure of a weighted threshold process",
    "verify-system-viability": "indefinite safety in a finite game",
}
ADAPTATION = {
    "study-adaptive-systems": "joint finite updates and frozen controls",
    "study-evolutionary-dynamics": "exact attribution over a recorded ancestry table",
    "analyze-strategic-interactions": "unilateral deviations and social welfare in a finite game",
    "study-observer-effects": "hidden and disclosed rule orbits and independent outcomes",
}
ORGANIZATION = {
    "measure-predictive-complexity": "finite histories grouped by conditional word laws",
    "test-emergent-mechanisms": "matched interaction, removal, restoration and common drive",
    "test-critical-phenomena": "held-out finite-size forecasts and sweep sensitivity",
    "analyze-nonequilibrium-systems": "stationarity, probability currents and detailed balance",
}
KINDS = {
    **ORGANIZATION,
    **ADAPTATION,
    **RESILIENCE,
    **CYBERNETICS,
    **INTERACTIONS,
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


def load_model(name):
    path = Path(__file__).resolve().with_name(name + ".py")
    source = path.read_bytes()
    model = ModuleType(name)
    exec(compile(source, str(path), "exec"), model.__dict__)
    sys.modules[name] = model
    return hashlib.sha256(source).hexdigest()


def load_checker(skill):
    if not isinstance(skill, str) or skill not in KINDS:
        raise ValueError("skill: choose a supported science checker from --help")
    checker = ROOT / skill / "scripts" / "check.py"
    # Only load the allowlisted installed module. Hash and run the same bytes, bypassing stale caches.
    source = checker.read_bytes()
    source_hash = hashlib.sha256(source).hexdigest()
    module = {"__name__": skill, "__file__": str(checker)}
    exec(compile(source, str(checker), "exec"), module)
    return module["check"], source_hash


def replay(skill, problem, evidence):
    if not isinstance(skill, str) or skill not in KINDS:
        raise ValueError("skill: choose a supported science checker from --help")
    identity = {}
    if any(skill in family for family in (CYBERNETICS, INTERACTIONS, RESILIENCE, ADAPTATION, ORGANIZATION)):
        fields(problem, "problem", "system", "claim")
        if not isinstance(problem["system"], dict):
            raise ValueError("problem.system: supply the versioned system object")
        identity = {"system_sha256": system_digest(problem["system"])}
        if skill in CYBERNETICS:
            identity["model_sha256"] = load_model("cybernetics")
        elif skill in INTERACTIONS or skill in ("analyze-stochastic-dynamics", "verify-system-viability"):
            identity["model_sha256"] = load_model("interactions")
    check, source_hash = load_checker(skill)
    status, details = check(problem, evidence)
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


def shared(plan, evidence, family, mode):
    """Derive every question from one system, disallowing local replacements."""
    fields(plan, "plan", "version", "system", "checks")
    entries = []
    for i, entry in enumerate(array(plan["checks"], "checks", 1, 8)):
        fields(entry, f"checks[{i}]", "id", "skill", "claim")
        name = entry["skill"]
        if not isinstance(name, str) or name not in family:
            raise ValueError(f"checks[{i}].skill: choose a {mode} specialist")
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
    return dict(result, skill=mode, scope="same-system conjunction", system_sha256=digest)


def loop(plan, evidence):
    return shared(plan, evidence, CYBERNETICS, "loop")


def transfer(entries, reports, reduction, outcome):
    """Test event membership on every block before replaying on the quotient."""
    view, full = reports[reduction], reports[outcome]
    if view["status"] != "verified" or full["status"] == "unresolved":
        return {"status": "unresolved", "reason": "Resolve the exact reduction and original event first."}
    mapping = view["details"]["partition"]
    targets = set(full["details"]["targets"])
    blocks = {mapping[s] for s in targets}
    for s, group in enumerate(mapping):
        if s not in targets and group in blocks:
            return {"status": "refuted", "block": group, "outside": s,
                    "inside": min(i for i in targets if mapping[i] == group),
                    "reason": "Event splits a block. Refine the partition to preserve target membership."}

    claim = dict(entries[outcome]["claim"], initial=mapping[full["details"]["initial"]], targets=sorted(blocks))
    derived = {"system": view["details"]["quotient"], "claim": claim}
    reduced = replay(full["skill"], derived, {"recompute": True})
    if any(reduced[key] != full[key] for key in ("model_sha256", "checker_sha256")):
        raise ValueError("transfer: verifier changed during replay. Restore a single installed revision")
    result = {"reduced": reduced, "claim": claim, "derived_sha256": system_digest(derived)}
    if reduced["status"] == "unresolved":
        return dict(result, status="unresolved", reason="Resolve the reduced event first.")
    for event in ("hit", "endpoint", "persist"):
        if full["details"][event] != reduced["details"][event]:
            return dict(result, status="refuted", reason=f"{event} differs. Recheck projection and event laws.")
    return dict(result, status="verified")


def network(plan, evidence):
    if "transfers" not in plan:
        return shared(plan, evidence, INTERACTIONS, "network")
    fields(plan, "plan", "version", "system", "checks", "transfers")
    links = array(plan["transfers"], "transfers", 1, 8)
    base = {key: plan[key] for key in ("version", "system", "checks")}
    report = shared(base, evidence, INTERACTIONS, "network")
    entries = {item["id"]: item for item in base["checks"]}
    seen = set()
    report["transfers"] = []
    for i, link in enumerate(links):
        at = f"transfers[{i}]"
        fields(link, at, "reduction", "outcome")
        a, b = link["reduction"], link["outcome"]
        if (not isinstance(a, str) or entries.get(a, {}).get("skill") != "verify-coarse-graining"
                or entries[a]["claim"]["exact"] is not True):
            raise ValueError(f"{at}.reduction: reference a partition check claiming exact reduction")
        if not isinstance(b, str) or entries.get(b, {}).get("skill") != "analyze-collective-dynamics":
            raise ValueError(f"{at}.outcome: reference a collective event check")
        if (a, b) in seen:
            raise ValueError(f"{at}: remove this duplicate transfer")
        seen.add((a, b))
        result = transfer(entries, report["checks"], a, b)
        report["transfers"].append(dict(link, **result))
        if result["status"] == "refuted" or report["status"] == "verified":
            report["status"] = result["status"]
    return report


def triangle(checks, reports):
    """Derive the original three-cycle claims without trusting an encoding supplied by the solver."""
    edges = ((1, 2), (2, 3), (1, 3))
    colors = [clause for a, b in edges for clause in ([a, b], [-a, -b])]
    select = [[-a, -b] for a, b in edges] + [[1, 2, 3]]
    relaxation = [[int(i in edge) for i in (1, 2, 3)] for edge in edges]
    expected = {
        "selection": ("solve-constraints", {"variables": 3, "clauses": select, "claim": "sat"}),
        "exclusion": ("solve-constraints", {"variables": 3, "clauses": colors, "claim": "unsat"}),
        "coverage": ("verify-exhaustive-search", {"variables": 3, "clauses": colors, "claim": "unsat"}),
        "relaxation": ("certify-optimization", {"A": relaxation, "b": [1] * 3, "c": [1] * 3,
                                                "claim": {"optimum": "3/2"}})}
    for name, (skill, problem) in expected.items():
        if checks[name]["skill"] != skill or system_digest(problem) != system_digest(checks[name]["problem"]):
            return {"status": "unresolved", "reason": f"Rebuild {name} from the three edges of the triangle."}
    # Independent truth table on graph edges, including the empty and all-selected assignments.
    independent, proper = [], []
    for word in range(8):
        chosen = {vertex for vertex in (1, 2, 3) if word & 1 << (vertex - 1)}
        if chosen and all(not chosen.issuperset(pair) for pair in edges):
            independent.append(word)
        if all(len(chosen.intersection(pair)) == 1 for pair in edges):
            proper.append(word)
    picked = sum(bit << i for i, bit in enumerate(reports["selection"]["details"]["assignment"]))
    coverage = reports["coverage"]["details"]
    if (picked not in independent or coverage["cases"] != 8 or coverage["count"] != len(proper)
            or proper or reports["relaxation"]["details"]["optimum"] != "3/2"):
        return {"status": "refuted", "reason": "Reconcile the checked assignment, graph counts and relaxation."}
    return {"status": "verified", "cases": 8, "nonempty_independent_sets": len(independent),
            "proper_two_colorings": len(proper), "lp_optimum": "3/2", "domain": "one three-cycle"}


def consume(mode, plan, report, goal):
    """Select the facts needed for one protected question. Preserve unrelated local outcomes."""
    fields(goal, "goal", "version", "mode", "checks", "relations")
    integer(goal["version"], "goal.version", 1, 1)
    if mode not in ("network", "loop", "bundle") or goal["mode"] != mode:
        raise ValueError("goal.mode: freeze the same bundle, network or loop mode as the checker")
    approved = goal["checks"]
    if type(approved) is not dict or not 1 <= len(approved) <= 32:
        raise ValueError("goal.checks: supply 1 to 32 independently pinned questions")
    actual = {row["id"]: row for row in plan["checks"]}
    reports = report["checks"]
    open_checks = []
    matched = {}
    for name, pin in approved.items():
        fields(pin, name, "skill", "problem_sha256")
        if (not re.fullmatch("[a-z][a-z0-9-]{0,63}", name) or type(pin["skill"]) is not str or pin["skill"] not in KINDS
                or type(pin["problem_sha256"]) is not str or not re.fullmatch("[0-9a-f]{64}", pin["problem_sha256"])):
            raise ValueError(f"{name}: choose a registered checker and canonical SHA-256 of the original question")
        if name not in actual:
            open_checks.append(f"{name}: missing result. Replay the pinned problem.")
            continue
        row = actual[name]
        problem = row["problem"] if mode == "bundle" else {"system": plan["system"], "claim": row["claim"]}
        if row["skill"] != pin["skill"] or system_digest(problem) != pin["problem_sha256"]:
            open_checks.append(f"{name}: problem or checker differs. Replay the original question.")
        elif reports[name]["status"] != "verified":
            open_checks.append(f"{name}: {reports[name]['status']}. Resolve the original check.")
        else:
            matched[name] = pin
    relations = []
    seen = set()
    for i, need in enumerate(array(goal["relations"], "goal.relations", 0, 32)):
        path = f"goal.relations[{i}]"
        kind = need.get("kind") if isinstance(need, dict) else None
        if kind == "triangle" and mode == "bundle":
            fields(need, path, "kind")
            names = {"selection", "coverage", "exclusion", "relaxation"}
        elif (kind, mode) in (("event", "network"), ("same-input", "bundle")):
            fields(need, path, "kind", "from", "to")
            a, b = need["from"], need["to"]
            if not all(isinstance(n, str) for n in (a, b)) or a == b:
                raise ValueError(f"{path}: supply two different question IDs")
            names = {a, b}
        else:
            raise ValueError(f"{path}: require a registered transfer for this mode. No universal lifting is installed")
        if system_digest(need) in seen or not names <= approved.keys():
            raise ValueError(f"{path}: declare each relation once and pin all endpoints in the consumer goal")
        seen.add(system_digest(need))
        if not names <= matched.keys():
            result = {"status": "unresolved", "reason": f"Verify endpoints {sorted(names - matched.keys())} first."}
        elif kind == "triangle":
            result = triangle(actual, reports)
        elif kind == "same-input":
            same = matched[a]["problem_sha256"] == matched[b]["problem_sha256"]
            result = {"status": "verified"} if same else {"status": "unresolved", "reason": "Restore identical problems."}
        else:
            result = next((row for row in report.get("transfers", []) if row["reduction"] == a and row["outcome"] == b),
                          {"status": "unresolved", "reason": f"Replay the required event transfer {a} to {b}."})
        relations.append({"need": need, "result": result})
        if result["status"] != "verified":
            open_checks.append(f"{path}: {result['reason']}")
    return {"skill": mode, "status": "unresolved" if open_checks else "verified", "scope": "pinned checks and relations",
            "verified_inputs": matched, "relations": relations, "local": report,
            "unresolved": ["NYE-SCOPE-01 " + issue for issue in open_checks]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("skill", choices=[*KINDS, "bundle", "loop", "network", "resilience", "adaptation", "organization"])
    parser.add_argument("problem", type=Path, help="frozen claim or bundle plan (JSON)")
    parser.add_argument("evidence", type=Path, help="witness or evidence by check ID (JSON)")
    parser.add_argument("--expect", action="append", help="require this independently saved problem SHA-256")
    parser.add_argument("--expect-evidence", action="append", help="require this independently saved evidence SHA-256")
    parser.add_argument("--goal", type=Path, action="append", help="controller-owned consumer question and links")
    parser.add_argument("--expect-goal", action="append", help="required independently saved SHA-256 for --goal")
    args = parser.parse_args()
    if args.goal or args.expect_goal:
        if len(args.goal or []) != 1 or len(args.expect_goal or []) != 1:
            parser.error("pin exactly one --goal with one --expect-goal")
        goal, goal_hash = read(args.goal[0])
        if goal_hash != args.expect_goal[0]:
            raise ValueError("goal digest changed. Restore the controller's original question")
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
    elif args.skill == "network":
        result = network(problem, evidence)
    elif args.skill in ("resilience", "adaptation", "organization"):
        digest = load_model(args.skill)
        result = sys.modules[args.skill].study(problem, evidence)
        result["study_sha256"] = digest
    elif args.skill == "bundle":
        result = bundle(problem, evidence)
    else:
        result = replay(args.skill, problem, evidence)
    if args.goal:
        result = dict(consume(args.skill, problem, result, goal), goal_sha256=goal_hash)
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

"""Authorize an exact transition only from a previously integrated controller record."""

import argparse
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
CAPS = run_path(str(HERE / "capabilities.py"))
GATE = CAPS["GATE"]
INV = CAPS["FORMAL"]["INV"]
TICKET = ".nyestack/successor.json"
CONTRACT = ".nyestack/contracts.json"
REQUIRED = "resource-coverage"
ISSUER = "nyestack-base-verifier"
OBSERVERS = {"all-shipped-python": "static", "classified-paths": "static", "lint-bytes": "budget",
             REQUIRED: "static"}


def require(ok, path, message):
    if not ok:
        raise ValueError(f"{path}: NYE-POLICY-01 {message}. A candidate cannot authorize its own successor. "
                         "Restore the protected input or stage a separate exact successor digest and retry.")


def projection(files):
    """Include both ends of moves. Derived views are checked independently, never used as authority."""
    roles = GATE["load"](files[CAPS["CONTRACTS"]], CAPS["CONTRACTS"])["resources"]
    return {path: INV["digest"](data) for path, data in files.items() if path != TICKET and (
        path.startswith((".github/", ".nyestack/", "tests/baselines/", "tests/check_", "skills/engineering-mode/scripts/",
                         "skills/compose-guarantees/scripts/"))
        or path in ("lean-toolchain", "tests/lean_contract.py", "tests/test_target_replay.py", "tests/test_formal_policy.py",
                    CAPS["CONTRACTS"], CAPS["REGISTRY"], CAPS["FORMAL"]["TARGETS"])
        or roles.get(path) in {"checker", "controller", "generator", "policy", "model", "model-config", "counterexample"})}


def manifest(files):
    return [GATE["load"](files[name], name) for name in (GATE["POLICY"], CONTRACT)]


def proposal(before, after, reason):
    """For review only. The protected parent must already contain this exact record on use."""
    left, right = projection(before), projection(after)
    changed = sorted(INV["differences"](left, right))
    require(changed and CAPS["text"](reason), TICKET, "name the changed protected inputs and reason")
    return {"version": 1, "from": GATE["canonical_sha"](left), "to": GATE["canonical_sha"](right),
            "paths": changed, "successor_sha256": GATE["canonical_sha"](manifest(after)), "reason": reason}


def read_ticket(files):
    data = GATE["load"](files[TICKET], TICKET)
    GATE["fields"](data, ("version", "from", "to", "paths", "successor_sha256", "reason"), TICKET)
    require(type(data["version"]) is int and data["version"] == 1 and CAPS["text"](data["reason"])
            and CAPS["REG"]["strings"](data["paths"]) and data["paths"] and TICKET not in data["paths"],
            TICKET, "use a complete version 1 transition")
    for field in ("from", "to", "successor_sha256"):
        GATE["check_digest"](data[field], TICKET + "/" + field)
    return data


def authorize(before, after):
    """A proposal-only change may stage an intent. Never consult a candidate ticket for authorization."""
    require(TICKET in before and TICKET in after, TICKET, "retain the controller record")
    if before[TICKET] != after[TICKET]:
        require(INV["differences"](before, after) == {TICKET: "modified"}, TICKET,
                "change the approval record alone without implementation, policy, or resource edits")
        proposed = read_ticket(after)
        require(proposed["from"] == GATE["canonical_sha"](projection(before)) and proposed["from"] != proposed["to"],
                TICKET, "bind the current trust projection and a distinct successor")
        return {}
    if projection(before) == projection(after):
        return {}
    approved = read_ticket(before)
    wanted = proposal(before, after, approved["reason"])
    require(approved == wanted, TICKET,
            f"unapproved changes in {wanted['paths']}. Review transition {wanted['from']} to {wanted['to']}")
    return {"successor_sha256": approved["successor_sha256"]}


def lean_port(before, after, left, right):
    """Constrain the one reviewed re-elaboration. Authorization and fresh execution remain separate."""
    formal = CAPS["FORMAL"]
    path = formal["TARGETS"]
    require(left["lean"] == formal["LEAN"] and right["lean"] == formal["PORT"], path,
            "use the reviewed, forward-only lean compiler transition")
    for source, targets, prefix in ((before, left, "PARENT"), (after, right, "PORT")):
        require(formal["identity"](targets) == formal[prefix + "_REGISTRY"]
                and formal["lean_sources"](source) == formal[prefix + "_SOURCES"], path,
                f"restore the {prefix.lower()} registry and complete Lean source inventory")
        resolved, pins = formal["tree_registry"](source)
        require(resolved == targets and formal["identity"](pins) == formal[prefix + "_PARTS"],
                path, f"restore the {prefix.lower()} index and all reviewed part files")
        formal["inventory"](source, targets)
    require(after.get("lean-toolchain") == b"leanprover/lean4:v4.37.1\n", "lean-toolchain",
            "pin the reviewed Lean release for local execution")
    require(left["tlc"] == right["tlc"] and left["runs"] == right["runs"]
            and left["modules"].keys() == right["modules"].keys(), path, "retain every model and proof module")
    removed = []
    for module, prior in left["modules"].items():
        current = right["modules"][module]
        edges = [{n: row["path"] for n, row in entry["imports"].items()} for entry in (prior, current)]
        require(edges[0] == edges[1], module, "restore the complete import graph")
        for name, row in prior["exports"].items():
            site = f"{module}#{name}"
            if name not in current["exports"]:
                removed.append(site)
                continue
            actual = current["exports"][name]
            require(actual["kind"] == row["kind"] and set(actual["axioms"]) <= set(row["axioms"]),
                    site, "retain the declaration kind and remove additional axioms")
    require(len(removed) == 55 and formal["identity"](sorted(removed)) ==
            "b6dcdedb512b489670150e232e431b06bb6073ae14d6937ea29b7829fb80d93e", path,
            "restrict omissions to the 55 reviewed generated names")


def obligations(before, after):
    """Require additive enrollment apart from one exact, independently reviewed compiler port."""
    old_policy, old = manifest(before)
    new_policy, new = manifest(after)
    base = GATE["validate_policy"](old_policy)
    future = GATE["validate_policy"](new_policy)
    GATE["composition"]()["validate"](new, future, GATE)
    require(base.keys() == future.keys() and base.keys() == {"source-coverage", "shipped-python-lint"},
            CONTRACT, "keep both existing guarantees active")
    require(all(set(old["coverage"][key]) <= set(new["coverage"][key]) for key in old["coverage"]),
            CONTRACT, "keep all original coverage selectors")
    for name, row in base.items():
        revised = future[name]
        require(set(row["paths"]) <= set(revised["paths"]) and set(row["skills"]) <= set(revised["skills"])
                and set(row["stages"]) == set(revised["stages"]) == {"merge"}, name,
                "preserve all current paths, skills and stages")
        prior = old["contracts"][name]["stages"]["merge"]
        proposed = new["contracts"][name]["stages"]["merge"]
        require(prior["requires"] == proposed["requires"] and all(
            proposed["checks"].get(k) == v for k, v in prior["checks"].items()), name,
            "preserve original obligations and the provider relation")
        require(all(check in revised["stages"]["merge"] for check in row["stages"]["merge"]), name,
                "preserve existing issuers and observations")
        for check in revised["stages"]["merge"]:
            key = check["id"]
            require(check["issuer"] == ISSUER and key in OBSERVERS
                    and (key == "all-shipped-python") == (name == "shipped-python-lint")
                    and proposed["checks"][key]["rule"]["kind"] == OBSERVERS[key], key,
                    "install the corresponding protected dispatch before enrollment")
    prior_caps, caps = [GATE["load"](f[CAPS["CONTRACTS"]], CAPS["CONTRACTS"]) for f in (before, after)]
    require(set(caps["legacy"]) <= set(prior_caps["legacy"]), CAPS["CONTRACTS"],
            "do not grow, transfer or rename the legacy list")
    (left, earlier), (right, later) = [CAPS["FORMAL"]["tree_registry"](f) for f in (before, after)]
    path = CAPS["FORMAL"]["TARGETS"]
    require(len(earlier) == 1 or len(later) > 1, path,
            "retain the partitioned registry after migration and restore older clients as complete releases")
    if left["lean"] != right["lean"]:
        lean_port(before, after, left, right)
        return REQUIRED in new["contracts"]["source-coverage"]["stages"]["merge"]["checks"]
    for anchor in ("lean", "tlc", "observer"):
        require(left[anchor] == right[anchor], path, f"retain the reviewed {anchor} trust anchor")
    for group in ("modules", "runs"):
        for name, rule in left[group].items():
            require(name in right[group] and GATE["canonical_sha"](right[group][name]) == GATE["canonical_sha"](rule), name,
                    "retain the existing target and enroll a separate replacement with its own controls")
    return REQUIRED in new["contracts"]["source-coverage"]["stages"]["merge"]["checks"]


def inspect(repo, base, candidate):
    _, before = INV["read_tree"](repo, base)
    _, after = INV["read_tree"](repo, candidate)
    approval = authorize(before, after)
    active = obligations(before, after)
    observed = CAPS["reconcile"](after)
    return approval, {"report_sha256": observed}, active


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--base", required=True, help="full protected Git object")
    parser.add_argument("--candidate", required=True, help="full proposed Git object, for example git write-tree")
    parser.add_argument("--reason", required=True)
    args = parser.parse_args()
    _, before = INV["read_tree"](args.repo, args.base)
    _, after = INV["read_tree"](args.repo, args.candidate)
    obligations(before, after)
    CAPS["reconcile"](after)
    print(json.dumps(proposal(before, after, args.reason), indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        sys.exit(f"Successor proposal held. {exc}")

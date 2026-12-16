"""Connect a registered skill output to the exact bytes and scoped evidence requested by its consumer."""

from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CAP = run_path(str(HERE / "capabilities.py"))
K = run_path(str(HERE / "knowledge.py"))
C, S = K["C"], K["S"]
need, fields, sha = S["need"], S["fields"], S["sha"]

# Each material output must be an actual replayed input. The subject of a review is deliberately
# a separate artifact from its signed assertion. No category grants write authority.
FILES = {"instances": "answers", "science": "witness", "system": "facts", "study": "exhibit",
         "lean": "source", "strict-boundary": "witness", "batch-port": "adapter", "journey": "build",
         "review": "subject", "model": "model", "specialist": "report"}
PROFILES = {"worked-example": ("instances",), "scientific-certificate": ("science",),
            "systems-certificate": ("system",), "study": ("study",),
            "coordination": (), "review": (), "proof-plan": (), "specialist-tool": (), "formal-example": ()}
EXTRA = {"verify-protocol": ("model",), "verify-contracts": ("strict-boundary", "batch-port"), "verify-journey": ("journey",),
         "design-user-experience": ("journey",), "check-refinement": ("batch-port",),
         "reproduce-research": ("study",), "analyze-research-evidence": ("study",)}


def methods(name, profile):
    need(profile in PROFILES, name, "classify the new profile before using its output")
    extra = {"specialist"} if profile == "specialist-tool" and name in C["adapter"]("specialist")[1] else set()
    return sorted({"lean", "review", *PROFILES[profile], *EXTRA.get(name, ()), *extra})


def describe(name, root=ROOT):
    item = CAP["installed"](name, root)
    return {**item, "methods": {kind: FILES[kind] for kind in methods(name, item["profile"])},
            "unverified": [item["excludes"], "external effects", "unregistered semantic links"],
            "decision": "requires-current-evidence"}


def inventory(root=ROOT):
    raw = S["read"](root / CAP["INDEX"][7:])
    catalog = CAP["parse_index"](raw)["skills"]
    actual = {p.parent.name for p in root.glob("*/SKILL.md")}
    missing, changes, unavailable, legacy = [], {}, {}, []
    counts = Counter()
    for name, spec in catalog.items():
        counts[spec["profile"]] += 1
        if spec["legacy"]:
            legacy.append(name)
        if name not in actual:
            missing.append(name)
            continue
        row = describe(name, root)
        if row["changed"] or row["missing"] or row["actual_sha256"] != row["closure_sha256"]:
            changes[name] = {"changed": row["changed"], "missing": row["missing"]}
        if row["missing_tools"]:
            unavailable[name] = row["missing_tools"]
    return {"version": 1, "index_sha256": sha(raw), "skills": len(catalog), "profiles": dict(counts),
            "legacy": legacy, "missing": missing, "changed": changes, "unavailable": unavailable,
            "unregistered": sorted(actual - catalog.keys()), "scope": "installed resources and executable discovery only"}


def validate(binding, policy, root=ROOT):
    fields(binding, "version skill output closure_sha256 goal claim method purpose", "output contract")
    name = S["key"](binding["skill"])
    method = S["key"](binding["method"])
    item = describe(name, root)
    need(type(binding["version"]) is int and binding["version"] == 1 and binding["output"] == item["output"]
         and not item["legacy"], name, "enroll the current versioned output")
    need(not item["missing"] and not item["changed"]
         and item["actual_sha256"] == item["closure_sha256"] == binding["closure_sha256"],
         name, f"restore the protected skill and its dependencies {item['missing'] + item['changed']}")
    goal = S["key"](binding["goal"])
    spec = policy["goals"].get(goal)
    need(spec and C["claim_id"](spec["claim"]) == binding["claim"], goal, "enroll the exact consumer claim")
    kind = spec["claim"]["kind"]
    if method == "review":
        need(spec["claim"]["discipline"] == name and spec["claim"]["context_sha256"] == item["closure_sha256"],
             name, "bind the signed question to this skill ID and its exact reviewed closure")
    need(method in item["methods"] and kind in C["METHODS"][method], name,
         f"check the required method and output kind for {item['output']}")
    need(binding["purpose"] in C["TYPES"][kind], goal, f"limit {kind} to an authorized use {C['TYPES'][kind]}")
    need(any(v["method"] == method and v["params"].get("skill", name) == name for v in spec["routes"].values()),
         name, "supply a registered route for this skill and purpose")
    return item


def proposal(state, name, ref, purpose, root=ROOT):
    info = state.describe(ref)
    skill = describe(name, root)
    result = {"version": 1, "skill": name, "output": skill["output"], "closure_sha256": skill["closure_sha256"],
              "goal": info["goal"], "claim": info["claim"], "method": info["method"], "purpose": purpose}
    validate(result, state.policy, root)
    return result


def match(row, binding, data, target):
    """Never relabel a generic observation as a proof or attach a checked artifact to another file."""
    method, name = binding["method"], binding["skill"]
    need((row["method"], row["goal"], row["claim"]) == (method, binding["goal"], binding["claim"]),
         name, "match the checked evidence, method and protected question")
    need(row["files"].get(FILES[method]) == sha(data), name, "replay the exact bytes being consumed")
    obs = row["result"]
    if method in ("instances", "system", "specialist"):
        need(obs["skill"] == name, name, "use the actual registered operation")
    if method == "science":
        checked = {v["skill"] for v in obs["result"]["verified_inputs"].values()}
        need(name in checked, name, "require this skill in the verified question, including any transfers")
    if method == "review":
        need(target == obs["review"]["purpose"], name, "keep the judgment within the signed purpose")
    if method == "study":
        need(target == obs["audience"], name, "use only the approved audience")


def verify(state, binding, ref, data, target, root=ROOT):
    item = validate(binding, state.policy, root)
    need(ref in state.eligible(binding["goal"]), binding["goal"], "resolve a current evidence ID before use")
    row = state.log.evidence[ref]
    if "origin" in row:
        run_path(str(HERE / "exchange.py"))["purpose"](row, binding["purpose"], target)
    match(row, binding, data, target)
    state.replay(ref)
    obs = row["result"]
    return {**({"transfer": state.describe(ref)["transfer"]} if "origin" in row else {}),
            "binding": binding, "artifact_sha256": sha(data), "evidence": ref, "target": target,
            "claim": state.describe(ref)["spec"], "strength": obs["strength"], "files": row["files"],
            "limitations": {k: obs[k] for k in ("limits", "unresolved", "expires", "review", "wording", "audience",
                                                "outcome", "properties", "axioms", "source_sha256")
                            if k in obs}, "excludes": item["excludes"],
            "result": "replayed", "authority": "no publication or effect"}


def main():
    p = K["PARSER"](description=__doc__, allow_abbrev=False)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("inventory")
    sub.add_parser("describe").add_argument("skill")
    for op in ("propose", "verify"):
        cmd = sub.add_parser(op, allow_abbrev=False)
        cmd.add_argument("--store", type=Path, required=True)
        cmd.add_argument("--expect-policy", required=True)
        cmd.add_argument("--evidence", required=True)
        if op == "propose":
            cmd.add_argument("--skill", required=True)
            cmd.add_argument("--purpose", required=True)
        else:
            cmd.add_argument("--binding", type=Path, required=True)
            cmd.add_argument("--expect-binding", required=True)
            cmd.add_argument("--artifact", type=Path, required=True)
            cmd.add_argument("--target", required=True)
            cmd.add_argument("--lean", type=Path)
            cmd.add_argument("--jar", type=Path)
            mode = cmd.add_mutually_exclusive_group()
            mode.add_argument("--isolated", action="store_true")
            mode.add_argument("--trusted-local", action="store_true")
    a = p.parse_args()
    try:
        if a.command == "inventory":
            result = inventory()
        elif a.command == "describe":
            result = describe(a.skill)
        else:
            log = K["Ledger"](a.store)
            need(a.expect_policy == log.policy_id, "policy", "use the current independent policy identity")
            state = K["State"](log, vars(a))
            if a.command == "propose":
                result = {"binding": proposal(state, a.skill, a.evidence, a.purpose),
                          "authority": "proposal only, require independent approval"}
            else:
                binding = K["pinned"](a.binding, a.expect_binding)
                result = verify(state, binding, a.evidence, S["read"](a.artifact), S["short"](a.target, "target"))
                need(K["Ledger"](a.store).token == log.token, "store", "reconcile concurrent decisions and replay")
        print(json.dumps(result, sort_keys=True))
    except (OSError, TypeError, ValueError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        print(f"NYE-OUTPUT-01 {exc}. Hold this use and repeat the output check.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

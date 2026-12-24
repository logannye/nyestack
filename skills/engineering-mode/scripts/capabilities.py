"""Reconcile capability declarations with actual resources, generate the index and explain a check."""

import argparse
import ast
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
from runpy import run_path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REF = "skills/engineering-mode/references/"
CONTRACTS = REF + "capabilities.json"
INDEX = REF + "capability-index.json"
REGISTRY = REF + "decision-registry.json"
CASES = "tests/routing/capability-cases.json"
FORMAL = run_path(str(HERE / "formal.py"))
GATE = FORMAL["GATE"]
REG = run_path(str(HERE / "registry.py"))
COMMAND = "python3 -IB skills/engineering-mode/scripts/registry.py"
# The observer table is controller code. A proposal cannot add a shell command.
PROFILES = {
    "review": ("accountable-review", "Question, supporting artifacts, owner and dissent", "truth or permission to act"),
    "worked-example": ("example-replay", "Frozen example and expected observation", "an arbitrary project input"),
    "scientific-certificate": ("science", "Protected problem, witness and required transfers", "unproved generalization"),
    "systems-certificate": ("specialist", "Specific operations, contract and observed facts", "another implementation"),
    "formal-example": ("formal", "Protected names, definitions, trust and model bounds", "an unlinked implementation"),
    "specialist-tool": ("tool-review", "Original inputs, output bytes and independent check", "automatic acceptance"),
    "coordination": ("decision", "Selected obligations and independent results", "evidence from selection alone"),
    "proof-plan": ("conditional-plan", "Nodes, dependencies and resolved evidence", "proof from scheduling alone"),
    "study": ("study-review", "Authorized study, data lineage, coverage and subgroup criteria", "unsupported confirmation"),
}
ROLES = {
    ".py": {"tool", "checker", "example", "helper", "generator", "controller"},
    ".cfg": {"model-config", "counterexample"}, ".tla": {"model"},
    ".lean": {"target", "checker", "import"}, ".md": {"guide", "reference", "generated"},
    ".csv": {"input"}, ".json": {"input", "evidence", "policy", "generated", "schema", "counterexample"},
    ".yaml": {"config"}, ".sha256": {"digest"}, ".txt": {"reference", "input"},
}
LEGACY = "tests/baselines/948c475.json"
ROUTER = "engineering-mode"
COMMON = ("scripts/route.py", "scripts/capabilities.py", "scripts/registry.py", "scripts/skill_gate.py",
          "scripts/gate_arguments.py", "scripts/formal.py", "scripts/inventory.py", "scripts/verification_gate.py", "references/decision-registry.json", "references/capabilities.json")


def require(ok, location, repair, code="NYE-RESOURCE-01"):
    if not ok:
        raise ValueError(f"{location}: {code} coverage is incomplete. {repair}. "
                         f"Run {COMMAND} generate and {COMMAND} check.")


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def fields(item, expected, location):
    require(isinstance(item, dict) and item.keys() == set(expected.split()), location, f"Supply exactly {expected}")


def text(value):
    return type(value) is str and 0 < len(value) <= 1024 and value.isprintable() and value == value.strip()


def resource_names(files):
    return {p for p in files if p.startswith(("skills/", "examples/")) and p != INDEX}


def examples(name, profile, row, paths):
    """Command argument vectors, for documented synthetic cases only. Never execute these during discovery."""
    root = name + "/"
    router = ROUTER + "/scripts/"
    result = {}

    def add(entry, *args):
        result[root + "scripts/" + entry] = ["python3", "-IB", *args]

    if profile == "scientific-certificate":
        add("check.py", router + "science.py", name, root + "examples/problem.json", root + "examples/evidence.json")
    if profile == "systems-certificate":
        add("check.py", router + "try_specialists.py", name)
    if profile == "worked-example":
        add("example.py", root + "scripts/example.py")
    if name == "plan-proof-reductions":
        add("plan.py", root + "scripts/plan.py", root + "examples/ramsey.json")
    if name == "search-formal-proofs":
        add("search.py", root + "scripts/search.py", "formalize-mathematics/examples/problem.json", "--depth", "2")
    for stem in row.get("extensions", {}).values():
        action = stem.replace("-", "_") + ".py"
        add(action, root + "scripts/" + action)
    for script, command in result.items():
        for item in [script, *command[2:]]:
            if "/" in item:
                require("skills/" + item in paths, name, f"Restore the registered example dependency {item}")
    return result


def validate(files):
    """Parse only bounded, inert inputs. Independently enumerate packages, assets, imports and formal paths."""
    missing = {CONTRACTS, REGISTRY, LEGACY, FORMAL["TARGETS"]} - files.keys()
    require(not missing, CONTRACTS, f"Restore {sorted(missing)}")
    declarations = GATE["load"](files[CONTRACTS], CONTRACTS)
    fields(declarations, "version skills families resources legacy controls", CONTRACTS)
    require(type(declarations["version"]) is int and declarations["version"] == 1, CONTRACTS, "Use schema version 1")
    registry = GATE["load"](files[REGISTRY], REGISTRY)
    REG["validate"](registry)
    decisions = registry["decisions"]
    skills = declarations["skills"]
    roles = declarations["resources"]
    families = declarations["families"]
    for key in ("skills", "families", "resources"):
        require(type(declarations[key]) is dict, CONTRACTS, f"Supply a mapping for {key}")
    discovered = {p.split("/")[1] for p in files if re.fullmatch(r"skills/[^/]+/SKILL\.md", p)}
    for ids in (set(skills), set(decisions) | {ROUTER}):
        require(ids == discovered, CONTRACTS, f"Reconcile missing or extra skill names {sorted(ids ^ discovered)}")
    names = resource_names(files)
    require(names == set(roles), CONTRACTS, f"Classify added, deleted or moved resources {sorted(names ^ roles.keys())}")
    wanted = {entry["family"] for entry in decisions.values()} | {"Controller"}
    require(wanted == set(families), CONTRACTS, f"Reconcile families {sorted(wanted ^ families.keys())}")
    for family, rule in families.items():
        fields(rule, "record reject accept", family)
        require(all(text(s) for s in rule.values()) and len(set(rule.values())) == 3, family,
                "Name a reusable record and distinct failing and allowed cases")
    overrides = declarations["controls"]
    require(type(overrides) is dict and set(overrides) == discovered, CONTRACTS,
            f"Supply the six controls for every skill and retire orphan entries {sorted(discovered ^ overrides.keys()) if isinstance(overrides, dict) else []}")
    for key, case in overrides.items():
        fields(case, "accept reject subject assumptions invalidate_on consumer", key)
        require(all(text(s) for s in case.values()) and len(set(case.values())) == len(case), key,
                "Specify distinct controls, assumptions, trigger, consumer and subject")
    require(declarations["legacy"] == [], CONTRACTS, "Keep the retired legacy list empty")
    catalog = REF + "instance-controls.json"
    samples = GATE["load"](files[catalog], catalog)
    examples_by_name = {n for n, v in skills.items() if type(v) is dict and v.get("profile") == "worked-example"}
    require(type(samples) is dict and examples_by_name == set(samples), catalog,
            "Register two externally supplied finite inputs and separated results per worked example")
    for name, item in samples.items():
        fields(item, "instances expected", name)
        task = item["instances"]
        fields(task, "version skill operation revision inputs", name)
        case = "skills/" + name + "/scripts/example.py"
        require(case in files and text(task["operation"]) and type(task["version"]) is int and task["version"] == 1
                and task["skill"] == name and sha256(files[case]).hexdigest() == task["revision"], case,
                "Requalify the registered example operation and pin the exact checked source")
        require(type(task["inputs"]) is list and type(item["expected"]) is list and
                len(task["inputs"]) == len(item["expected"]) and 2 <= len(task["inputs"]) <= 16 and
                encode(task["inputs"][0]) != encode(task["inputs"][1]) and encode(item["expected"][0]) != encode(item["expected"][1]),
                name, "Choose distinct external inputs with distinguishable expected values")
    for path, role in roles.items():
        p = PurePosixPath(path)
        require(type(role) is str and role in ROLES.get(p.suffix, set()) and
                ((role == "guide") == (p.name == "SKILL.md")), path, "Declare the registered resource role")
        require(not path.startswith("skills/") or p.parts[1] in skills, path, "Restore the owning capability")
    targets, commitments = FORMAL["tree_registry"](files)
    for path in commitments:
        require(roles.get(path) == "policy", path, "Protect every target registry file as policy")
    FORMAL["inventory"](files, targets)
    for path in targets["modules"]:
        require(roles.get(path) == "target", path, "Register the theorem as a replay target")
    for path, entry in targets["runs"].items():
        require(roles.get(path) == ("counterexample" if type(entry["outcome"]) is str else "model-config"),
                path, "Distinguish passing models from expected counterexamples")
    science = run_path(str(HERE / "science.py"))["KINDS"]
    for name, spec in skills.items():
        fields(spec, "owner profile consumes output", name)
        require(text(spec["owner"]) and text(spec["output"]), name, "Name an accountable owner and versioned output")
        require(spec["output"] == name + ".v1", name, "Use the canonical output ID")
        require(text(spec["profile"]) and spec["profile"] in PROFILES, name, "Choose a registered verifier profile")
        require(REG["strings"](spec["consumes"]) and set(spec["consumes"]) <= skills.keys() - {name}, name,
                "Use distinct installed prerequisite names")
        paths = [p for p in names if p.startswith("skills/" + name + "/scripts/") and p.endswith(".py")]
        if name != ROUTER:
            require(sorted(PurePosixPath(p).name for p in paths) == decisions[name]["assets"], name,
                    "Align the decision registry with the actual scripts")
        if spec["profile"] == "scientific-certificate":
            require("engineering-mode" in spec["consumes"], name, "Include shared scientific checker inputs")
            require(name in science, name, "Register the science adapter")
        if spec["profile"] == "systems-certificate":
            require({"engineering-mode", "compose-guarantees"} <= set(spec["consumes"]), name,
                    "Include the specialist runner and composition adapter")
            require(name in REG["SYSTEM_CHECKS"], name, "Register the systems adapter")
        if spec["profile"] == "formal-example":
            require(any(k.startswith("skills/" + name + "/") and k.endswith(FORMAL["FORMAL"]) for k in names),
                    name, "Supply the formal input")
    return declarations, registry, targets


def import_graph(files, roles):
    """Resolve ordinary local imports and literal file references. Register dynamic edges separately."""
    scripts = {p for p in roles if p.endswith(".py")}
    edges = {}
    for path in sorted(scripts):
        try:
            tree = ast.parse(files[path], filename=path)
        except SyntaxError as exc:
            raise ValueError(f"{path}:{exc.lineno}: repair Python syntax before verifying dependencies") from exc
        selected = set()
        for node in ast.walk(tree):
            candidates = []
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.endswith(".py"):
                candidates = [node.value]
            if isinstance(node, ast.Import):
                candidates = [name.name.replace(".", "/") + ".py" for name in node.names]
            if isinstance(node, ast.ImportFrom) and node.module:
                candidates = [node.module.replace(".", "/") + ".py"]
            for item in candidates:
                for ref in (str(PurePosixPath(path).parent / item), "skills/" + item, item):
                    if ref in scripts and ref != path:
                        selected.add(ref)
        if path == "skills/engineering-mode/scripts/science.py":
            selected.update("skills/engineering-mode/scripts/" + stem + ".py"
                            for stem in ("cybernetics", "interactions", "adaptation", "organization", "resilience"))
        if selected:
            require(selected <= scripts, path, f"Resolve dynamic inputs {sorted(selected - scripts)}")
            edges[path] = sorted(selected)
    reachable = closure([p for p in scripts if roles[p] != "helper"], edges)
    require(scripts == reachable, CONTRACTS,
            f"Connect orphan helpers to executable consumers {sorted(scripts - reachable)}")
    return edges


def closure(seeds, edges):
    found, queue = set(), list(seeds)
    while queue:
        key = queue.pop()
        if key not in found:
            found.add(key)
            queue.extend(edges.get(key, []))
    return found


def related(name, contracts, paths):
    """Include all package inputs of named prerequisites, plus the shared routing implementation."""
    queue = [name]
    found = set()
    while queue:
        key = queue.pop()
        if key not in found:
            found.add(key)
            queue.extend(contracts["skills"][key]["consumes"])
    selected = {p for p in paths if p.startswith("skills/") and p.split("/")[1] in found}
    selected.update(f"skills/{ROUTER}/{path}" for path in COMMON)
    return sorted(closure(selected, contracts["imports"]))


def public_cases(name, row, family):
    """These five public diagnostics teach scope and routing. Never use them as blind trials."""
    return {"natural": row["when"], "neighbor": row["exclude"], "ordinary": "Correct a typo in the title only.",
            "mixed": row["when"] + " Also check whether the combined candidate can be accepted.",
            "missing": "An input is absent. State what remains open for " + name + ".",
            "expected": row["evidence"], "reject": family["reject"], "accept": family["accept"]}


def generate(files):
    contracts, registry, targets = validate(files)
    paths = resource_names(files)
    contracts["imports"] = import_graph(files, contracts["resources"])
    hashes = {p: sha256(files[p]).hexdigest() for p in paths}
    skills = {}
    cases = {}
    for name, spec in sorted(contracts["skills"].items()):
        row = registry["decisions"].get(name, {"family": "Controller", "when": "Plan several linked decisions.",
                                               "exclude": "A single ordinary edit needs no specialist.",
                                               "evidence": "Reconcile current independent results against the plan.",
                                               "reopen": "A premise or the plan changes."})
        profile = spec["profile"]
        family = contracts["families"][row["family"]]
        controls = contracts["controls"].get(name, {})
        if controls:
            family = {**family, **controls}
        scope = related(name, contracts, paths)
        require(set(scope) <= paths, name, f"Restore shared inputs {sorted(set(scope) - paths)}")
        checks = [p for p in (*targets["modules"], *targets["runs"]) if p.startswith(f"skills/{name}/")]
        cases[name] = public_cases(name, row, family)
        skills[name] = {"profile": profile, "subject": controls.get("subject", row["when"]),
                        "consumer": controls.get("consumer", "Protected task owner"),
                        "assumptions": controls.get("assumptions", PROFILES[profile][1]),
                        "invalidate_on": controls.get("invalidate_on", row["reopen"]), "family": row["family"], "output": spec["output"],
                        "owner": spec["owner"], "consumes": spec["consumes"], "legacy": name in contracts["legacy"],
                        "authority": "advisory" if name in contracts["legacy"] else "scoped-evidence",
                        "examples": examples(name, profile, row, paths), "formal": sorted(checks),
                        "closure_sha256": GATE["canonical_sha"]({p: hashes[p] for p in scope})}
    index = {"version": 1, "resources": hashes, "skills": skills, "imports": contracts["imports"],
             "diagnostics_sha256": sha256(encode(cases)).hexdigest()}
    return {INDEX: encode(index), CASES: encode({"version": 1, "cases": cases})}


def reconcile(files):
    for name, value in generate(files).items():
        if files.get(name) != value:
            stale = set()
            if name == INDEX and name in files:
                current = GATE["load"](files[name], name).get("resources", {})
                stale = FORMAL["INV"]["differences"](current, json.loads(value)["resources"])
            require(False, name, f"Restore the generated view. Changed inputs {sorted(stale)}")
    return sha256(files[INDEX]).hexdigest()


def checkout(root):
    """Read staged and untracked resources from the working directory without following links."""
    names = subprocess.check_output(["git", "-C", str(root), "ls-files", "-co", "--exclude-standard", "-z",
                                     "--", "skills", "examples", "tests", LEGACY], timeout=20)
    files = {}
    for name in set(names.decode().split("\0")) - {""}:
        path = root / name
        require(not any(p.is_symlink() for p in (path, *path.parents) if p != root.parent), name,
                "Use regular project files")
        if path.is_file():
            require(path.stat().st_size <= FORMAL["INV"]["MAX_BYTES"], name, "Reduce the resource size")
            files[name] = path.read_bytes()
    return files


def build(root, action):
    files = checkout(root)
    if action == "generate":
        for key, data in generate(files).items():
            if files.get(key) != data:
                (root / key).write_bytes(data)
                files[key] = data
    return reconcile(files)


@lru_cache(maxsize=4)
def parse_index(data):
    result = GATE["load"](data, INDEX)
    fields(result, "version resources skills imports diagnostics_sha256", INDEX)
    require(type(result["version"]) is int and result["version"] == 1, INDEX, "Use a version 1 reader")
    return result


def installed(name, root):
    """Return explicit limitations for partial and customized installs without hiding their readable guides."""
    data = (root / INDEX[7:]).read_bytes()
    index = parse_index(data)
    require(name in index["skills"], name, "Install the matching capability declaration")
    row = index["skills"][name]
    observer, inputs, excludes = PROFILES[row["profile"]]
    expected = index["resources"]
    scope = related(name, index, expected)
    actual = {}
    absent = []
    for key in scope:
        path = root / key[7:]
        if not path.is_file():
            absent.append(key[7:])
        else:
            actual[key] = sha256(path.read_bytes()).hexdigest()
    changed = [k[7:] for k in actual if actual[k] != expected[k]]
    tools = ["python3"]
    if any(p.endswith(".lean") for p in row["formal"]):
        tools.extend(["lean", "leanchecker"])
    if any(p.endswith(".cfg") for p in row["formal"]):
        tools.append("java")
    if row["profile"] in ("review", "coordination", "specialist-tool"):
        tools.append("ssh-keygen")
    missing_tools = sorted(t for t in tools if not shutil.which(t))
    invocation = ["python3", "-IB", "engineering-mode/scripts/capabilities.py", "inspect", name]
    if row["formal"]:
        invocation = ["python3", "-IB", "engineering-mode/scripts/formal.py", "--run", "<attempt>",
                      "--repo", "<approved-repository>", "--lean", "<lean>", "--jar", "<tlc>", "--isolated"]
    if row["profile"] == "worked-example":
        invocation = ["python3", "-IB", "engineering-mode/scripts/instance_checks.py", "example", name]
    return {**row, "observer": observer, "inspect_or_replay": invocation, "requires": inputs, "excludes": excludes, "files": [p[7:] for p in scope],
            "missing": absent, "changed": changed, "missing_tools": missing_tools,
            "actual_sha256": GATE["canonical_sha"](actual), "index_sha256": sha256(data).hexdigest(),
            "ready_for_review": not (absent or changed or missing_tools) and row["closure_sha256"] == GATE["canonical_sha"](actual)}


def draft(name, owner, profile):
    require(re.fullmatch(r"[a-z][a-z0-9-]{1,60}", name) and text(owner) and profile in PROFILES,
            name, "Name a new capability, accountable owner and profile")
    return {"version": 1, "skill": name,
            "contract": {"owner": owner, "profile": profile, "output": name + ".v1", "consumes": []},
            "guide": f"---\nname: {name}\ndescription: Replace with the decision and boundary.\n---\n\n# {name}\n",
            "controls": dict.fromkeys(("accept", "reject", "subject", "assumptions", "invalidate_on", "consumer")),
            "resources": {"skills/" + name + "/SKILL.md": "guide"},
            "cases": dict.fromkeys(("natural", "neighbor", "ordinary", "mixed", "missing")),
            "decision": dict.fromkeys(("when", "terms", "cue", "distinguish", "family", "assets", "exclude",
                                       "instead", "evidence", "reopen")),
            "evidence": {"approved_scope": PROFILES[profile][1], "excludes": PROFILES[profile][2],
                         "checker": PROFILES[profile][0], "owner": owner,
                         "replay": ["python3", "-IB", "engineering-mode/scripts/outputs.py", "describe", name]},
            "next": "Fill the decision and controls, classify resources and run each public control before admission."}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="action", required=True)
    create = commands.add_parser("new-skill")
    create.add_argument("name")
    create.add_argument("--owner", required=True)
    create.add_argument("--profile", required=True, choices=sorted(PROFILES))
    commands.add_parser("inspect").add_argument("name")
    for action in ("generate", "check"):
        commands.add_parser(action).add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    if args.action == "new-skill":
        result = draft(args.name, args.owner, args.profile)
    elif args.action == "inspect":
        result = installed(args.name, HERE.parents[1])
    else:
        result = {"index_sha256": build(args.root.resolve(), args.action)}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RecursionError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))

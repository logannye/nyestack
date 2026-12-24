"""Find formal examples and plan rechecks. Discovery does not admit a result."""

import argparse
from collections import deque
from graphlib import TopologicalSorter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import re

REF = Path(__file__).resolve().parents[1] / "references"
BASE = "examples/verification/assurance/"
GROUPS = ("methods", "laws", "applications", "challenges")
ROLES = {"procedure", "theorem", "mixed", "operations", "search", "judgment", "transfer"}
LEAN = "f72c35b3f637c8c6571d353742168ab66cc22c00"
ENGINE_LEAN = "6be762c4573d467cf3159beda61a8e74cc269a36"
SCOPE = "Declaration only. Recheck the receiving goal, assumptions, authority and current inputs."


def require(ok, location, repair):
    if not ok:
        raise ValueError(f"{location}: NYE-A2-01 lookup held. {repair} Rerun assurance.py verify --root PATH.")


def unique(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, name, "Keep exactly one entry for this key.")
        result[name] = value
    return result


def exact(row, keys, name):
    require(type(row) is dict and row.keys() == set(keys.split()), name, f"Supply exactly {keys}.")


def pin(value):
    return type(value) is str and re.fullmatch("[a-f0-9]{64}", value)


def keys(row, pattern, location):
    require(isinstance(row, dict) and row and all(re.fullmatch(pattern, k) for k in row),
            location, "Restore the complete set of names in canonical form.")


def names(items, group):
    return [n for key in group for n in items[key]]


def order(modules):
    return tuple(TopologicalSorter({k: v["imports"] for k, v in modules.items()}).static_order())


def closure(modules, seeds):
    todo = list(seeds)
    result = set()
    while todo:
        name = todo.pop()
        if name not in result:
            result.add(name)
            todo.extend(modules[name]["imports"])
    return result


def validate(data, targets):
    exact(data, "schema modules entries declarations", "assurance.json")
    require(type(data["schema"]) is int and data["schema"] == 1 and targets.get("lean") == LEAN,
            "schema", "Review catalog version 1 with its pinned Lean and formal targets.")
    modules, entries, exports = data["modules"], data["entries"], data["declarations"]
    keys(modules, r"[A-Z][A-Za-z0-9]*", "modules")
    keys(entries, r"[a-z]+(?:-[a-z]+)*", "entries")
    keys(exports, r"NyeStack(?:\.[A-Za-z][A-Za-z0-9_]*)+", "declarations")
    for name, row in modules.items():
        exact(row, "imports path sha256", name)
        path, parents = row["path"], row["imports"]
        require(type(path) is str and re.fullmatch(r"(?:skills|examples)/(?:[\w-]+/)+" + name + r"\.lean", path)
                and path in targets["modules"] and pin(row["sha256"]), name,
                "Pin the exact enrolled file for this module.")
        require(type(parents) is list and all(type(k) is str and k in modules for k in parents)
                and len(parents) == len(set(parents)), path, "Name each direct import once.")
    for name in order(modules):
        row = modules[name]
        expected = {k: {"path": modules[k]["path"], "sha256": modules[k]["sha256"]}
                    for k in closure(modules, row["imports"])}
        require(targets["modules"][row["path"]]["imports"] == expected, name,
                "Reconcile the complete import closure with formal-targets.json.")
    for symbol, row in exports.items():
        exact(row, "module axioms kind shape type_sha256 display engine", symbol)
        require(type(row["module"]) is str and row["module"] in modules, symbol,
                "Restore the provider of this declaration.")
        change = row["engine"]
        require(type(change) is dict and change.keys() <= {"shape", "axioms"}
                and all(change[k] != row[k] for k in change), symbol,
                "Record only reviewed differences for this exact Engine toolchain.")
        require(pin(row["type_sha256"]) and type(row["display"]) is str
                and row["display"].lstrip("@").startswith(symbol) and row["display"].isprintable(),
                symbol, "Observe the canonical type and its displayed signature.")
        if "shape" in change:
            require(row["kind"] == "definition" and pin(change["shape"]), symbol,
                    "Check the altered definition and keep the same signature.")
        if "axioms" in change:
            axioms = change["axioms"]
            require(type(axioms) is list and all(k in ("propext", "Quot.sound", "Classical.choice")
                    for k in axioms) and sorted(set(axioms)) == axioms, symbol,
                    "Keep exact, reviewed standard axiom sets for both compilers.")
        registered = targets["modules"][modules[row["module"]]["path"]]["exports"]
        require(registered.get(symbol) == {key: row[key] for key in ("kind", "shape", "axioms")}
                and pin(row["shape"]) and type(row["axioms"]) is list
                and all(a in ("propext", "Quot.sound", "Classical.choice") for a in row["axioms"]),
                symbol, "Review the formal observer's kind, type digest and full axiom set.")
    used = set()
    for skill, row in entries.items():
        exact(row, "role guide_sha256 inputs outcome limits methods laws applications challenges", skill)
        require(type(row["role"]) is str and row["role"] in ROLES and pin(row["guide_sha256"])
                and all(type(row[k]) is str and row[k].strip() and row[k].isprintable()
                        for k in ("inputs", "outcome", "limits")), skill,
                "Pin the guide and document its decision, premises, result and limits.")
        for key in GROUPS:
            items = row[key]
            require(type(items) is list and items and all(type(i) is str and i in exports for i in items)
                    and len(items) == len(set(items)), f"{skill}.{key}", "Name the enrolled declarations.")
            if key in ("laws", "challenges"):
                require(all(exports[n]["kind"] == "theorem" for n in items), f"{skill}.{key}",
                        "Supply proved statements here. Put definitions under methods.")
            used.update(items)
    require(used == set(exports), "declarations", "Connect every declaration to its consuming guide.")
    represented = {v["module"] for v in exports.values()}
    roots = {k for k, v in modules.items() if v["path"].startswith("examples/verification/capability/")}
    require({k for k, v in modules.items() if v["path"].startswith(BASE)} <= represented
            and closure(modules, roots | represented) == set(modules), "modules",
            "Reconcile each A2 module and remove unrelated providers.")
    return data


def catalog(directory=REF):
    def read(name):
        return json.loads((directory / name).read_bytes(), object_pairs_hook=unique)
    formal = run_path(str(Path(__file__).with_name("formal.py")))
    return validate(read("assurance.json"), formal["disk_registry"](directory)[0])


def source(root, name, digest):
    path = root / name
    require(path.resolve() == path and path.is_file(), name,
            "Use the original regular file inside the checkout. Remove symbolic redirects.")
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest, name,
            "Restore the reviewed bytes or check every affected use and publish a new pin.")
    return raw


def verify(data, root):
    """Read each input once. Return the bytes that should actually be compiled."""
    root = root.resolve(strict=True)
    for name, row in data["entries"].items():
        source(root, f"skills/{name}/SKILL.md", row["guide_sha256"])
    files = {}
    for name in order(data["modules"]):
        row = data["modules"][name]
        raw = source(root, row["path"], row["sha256"])
        imports = re.findall(rb"^import (\w+)$", raw, re.M)
        require([k.decode() for k in imports if k not in (b"Init", b"Std")] == row["imports"],
                name, "Align direct import order with the source.")
        files[name] = raw
    for folder in (BASE, "examples/verification/capability/"):
        registered = {v["path"] for v in data["modules"].values() if v["path"].startswith(folder)}
        found = {p.relative_to(root).as_posix() for p in (root / folder).rglob("*.lean")}
        require(found == registered, folder, f"Reconcile these untracked or missing modules {sorted(found ^ registered)}.")
    return files


def show(data, skill):
    require(skill in data["entries"], skill, "Choose a guide from assurance.py list.")
    row = data["entries"][skill]
    exports = {k: data["declarations"][k] for k in names(row, GROUPS)}
    providers = closure(data["modules"], [v["module"] for v in exports.values()])
    contract = {"schema": data["schema"], "skill": skill, "lean": LEAN, "engine_lean": ENGINE_LEAN,
                **row, "declarations": exports, "modules": {k: data["modules"][k] for k in sorted(providers)}}
    version = sha256(json.dumps(contract, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"scope": SCOPE, "contract_sha256": version, **contract}


def impact(data, changed):
    """Shortest path to a changed source for each consumer, under the declared module imports."""
    modules = data["modules"]
    require(changed and set(changed) <= modules.keys(), "changed",
            f"Use known module names. Unknown inputs {sorted(set(changed) - modules.keys())} require a new graph.")
    users = {k: [] for k in modules}
    for name in sorted(modules):
        for provider in modules[name]["imports"]:
            users[provider].append(name)
    paths = {k: [k] for k in sorted(set(changed))}
    queue = deque(paths)
    while queue:
        provider = queue.popleft()
        for name in users[provider]:
            if name not in paths:
                paths[name] = [name, *paths[provider]]
                queue.append(name)
    other = sorted(modules.keys() - paths.keys())
    require(closure(modules, other) == set(other), "impact",
            "Include all consumers before retaining an unaffected region.")
    affected = {}
    for skill, row in data["entries"].items():
        hit = [n for n in dict.fromkeys(names(row, GROUPS)) if data["declarations"][n]["module"] in paths]
        if hit:
            affected[skill] = hit
    return {"scope": "Declared module imports only. Review external dependencies and new edges separately.",
            "paths": paths, "outside": other, "recheck": affected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("list")
    sub.add_parser("show").add_argument("skill")
    sub.add_parser("impact").add_argument("modules", nargs="+")
    sub.add_parser("verify").add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    try:
        data = catalog()
        if args.action == "show":
            result = show(data, args.skill)
        elif args.action == "impact":
            result = impact(data, args.modules)
        elif args.action == "verify":
            checked = verify(data, args.root)
            result = {"scope": "Source and declaration pins only. Run the Lean replay separately.",
                      "lean": LEAN, "guides": len(data["entries"]), "modules": list(checked),
                      "declarations": len(data["declarations"])}
        else:
            result = {"scope": SCOPE, "guides": {k: v["outcome"] for k, v in data["entries"].items()}}
        print(json.dumps(result, indent=2, sort_keys=True))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()

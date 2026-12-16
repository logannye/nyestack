"""Validate the specialist registry and regenerate the portable discovery views."""

import argparse
from collections import deque
from hashlib import sha256
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
from runpy import run_path
import re


ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "engineering-mode" / "references"
FILE = REF / "decision-registry.json"
INDEX = REF / "skill-routes.json"
STARTUP = REF / "required-instructions.md"
NAME = re.compile("[a-z0-9]+(?:-[a-z0-9]+)*")
CORE = {"when", "evidence", "distinguish"}
RECHECK = "python3 -IB skills/engineering-mode/scripts/registry.py check"


VIEWS = {
    "Direction and coordination": (
        "Choose and delegate work",
        "Maintain the product and the team",
    ),
    "Product and implementation": (
        "Design the change",
        "Build and integrate",
        "Draw, render and interact with a model",
    ),
    "Systems and assurance": (
        "Check low-level behavior",
        "Verify and review",
        "Carry a guarantee from design into production",
    ),
    "Operations and applications": (
        "Operate a production service",
        "Build assessments, benchmarks, and simulations",
        "Build with System One models",
    ),
    "Study design and publication": (
        "Conduct scientific research",
        "Review and publish research",
    ),
    "Learning and empirical inference": (
        "Investigate machine learning results",
        "Choose and evaluate learning methods",
    ),
    "Mathematical research and proof methods": (
        "Mathematical research",
        "Finite structures and games",
        "Number theory",
        "Algebra and geometry",
        "Analysis and dynamics",
        "Logic and foundations",
    ),
    "Theoretical computer science": (
        "Models and algorithm analysis",
        "Structure and explicit constructions",
        "Lower bounds and reductions",
    ),
    "Physics": (
        "Measurement and sampling",
        "Quantum operations and states",
        "Symmetries and interactions",
        "Nonlinear and transport equations",
        "Spacetime",
    ),
    "Mathematics, physical and complex systems": (
        "Develop and test mathematical results",
        "Formal physics",
        "Verify a scientific result",
        "Study feedback and regulation",
        "Study interacting systems",
        "Investigate interconnection and resilience",
        "Investigate adaptation and incentives",
        "Investigate organization across scales",
    ),
}
SYSTEM_CHECKS = {
    "verify-memory-safety", "verify-atomics", "verify-failure-atomicity", "enforce-authority",
    "protect-data-flow", "design-algorithms", "verify-numerics", "optimize-kernels",
    "reconcile-data", "verify-incremental-computation",
}


def ensure(ok, location, remedy):
    if not ok:
        raise ValueError(f"NYE-ROUTE-001 {FILE.name}/{location}: {remedy}. Recheck with {RECHECK}")


def unique(pairs):
    obj = {}
    for key, value in pairs:
        ensure(key not in obj, key, "duplicate key hides an earlier decision, keep just one definition")
        obj[key] = value
    return obj


def text(value):
    return isinstance(value, str) and value.strip() and not any(c in value for c in "\r\n\x00")


def strings(value):
    return isinstance(value, list) and all(map(text, value)) and len(set(value)) == len(value)


def fields(row, keys, where):
    ensure(isinstance(row, dict) and set(row) == keys, where, f"supply exactly {sorted(keys)}")


def ordered(names, edges):
    dependencies = {name: [] for name in sorted(names)}
    for edge in edges:
        if edge["first"] in names and edge["then"] in names:
            dependencies[edge["then"]].append(edge["first"])
    try:
        return list(TopologicalSorter({k: sorted(v) for k, v in dependencies.items()}).static_order())
    except CycleError as exc:
        ensure(False, "before", f"cycle {exc.args[1]} prevents an order, remove the conflicting edge")


def validate(data):
    fields(data, {"version", "decisions", "aliases", "facts", "companions", "before", "startup"}, "root")
    ensure(type(data["version"]) is int and data["version"] == 1, "version", "use version 1")
    for key in ("decisions", "facts", "startup"):
        ensure(isinstance(data[key], dict) and data[key], key, "supply a nonempty mapping")
    rows, facts, aliases = data["decisions"], data["facts"], data["aliases"]
    ensure(aliases == {"comment-code": "enforce-lint-rules"} and aliases.keys() <= rows.keys(),
           "aliases", "keep the supported explicit legacy route and its current destination")
    active = rows.keys() - aliases.keys()
    ensure(set(aliases.values()) <= active, "aliases", "restore the current guide")
    for name, row in rows.items():
        loc = f"decisions/{name}"
        ensure(NAME.fullmatch(name) and name != "engineering-mode", loc, "use a specialist directory ID")
        optional = {"phrases", "extensions"}.intersection(row) if isinstance(row, dict) else set()
        fields(row, CORE | {"terms", "instead", "exclude", "reopen", "family", "cue", "assets"} | optional, loc)
        for key in CORE | {"exclude", "reopen", "family", "cue"}:
            ensure(text(row[key]), loc + "/" + key, "give a nonempty single line")
            for neighbor in re.findall(r"`([^`]+)`", row[key]):
                ensure(neighbor in rows, loc + "/" + key, f"replace unknown reference {neighbor}")
        for key in ("terms", "instead", "assets"):
            ensure(strings(row[key]), loc + "/" + key, "use distinct nonempty strings")
        if "phrases" in row:
            ensure(strings(row["phrases"]) and row["phrases"] and
                   all(len(s.split()) >= 2 for s in row["phrases"]) and
                   set(row["phrases"]).isdisjoint(row["terms"]), loc + "/phrases",
                   "supply distinct multiword cues outside terms, or remove the optional field")
        ensure(len({v.casefold().strip() for v in row["terms"]}) >= 3, loc + "/terms", "give three distinct search cues")
        ensure(row["instead"] and set(row["instead"]) <= active - {name}, loc + "/instead",
               "use other current specialists for nearby decisions")
        ensure(all(re.fullmatch(r"[A-Za-z0-9_-]+\.py", p) for p in row["assets"]), loc + "/assets",
               "use plain Python file names relative to the specialist scripts folder")
        if "extensions" in row:
            entries = row["extensions"]
            ensure(isinstance(entries, dict) and entries, loc + "/extensions", "map each fact to its reference stem")
            for fact, stem in entries.items():
                ensure(isinstance(facts.get(fact), dict) and facts[fact].get("skill") == name
                       and text(stem) and NAME.fullmatch(stem)
                       and stem.replace("-", "_") + ".py" in row["assets"], loc + "/extensions/" + fact,
                       "use a fact owned by this guide, a plain reference stem and its listed Python example")
    families = [family for group in VIEWS.values() for family in group]
    ensure(len(set(families)) == len(families) and set(families) == {r["family"] for r in rows.values()},
           "decisions/family", "map each family once in VIEWS so catalog can find every guide")
    for key, row in facts.items():
        fields(row, {"skill", "question"}, f"facts/{key}")
        ensure(NAME.fullmatch(key) and text(row["question"]) and
               (row["skill"] is None or text(row["skill"]) and row["skill"] in active),
               f"facts/{key}", "use a stable ID, a question and a current specialist or null")
    guards = set()
    for label, keys in (("companions", {"source", "fact", "target"}), ("before", {"first", "then"})):
        ensure(isinstance(data[label], list), label, "list the typed relationships")
        seen = set()
        for i, item in enumerate(data[label]):
            loc = f"{label}/{i}"
            fields(item, keys, loc)
            ensure(all(map(text, item.values())), loc, "use nonempty references")
            pair = {item[k] for k in keys - {"fact"}}
            ensure(len(pair) == 2 and pair <= active, loc, "link two distinct active specialists")
            if label == "companions":
                ensure(item["fact"] in facts, loc, "reference a declared condition")
                guards.add(item["fact"])
            edge = tuple(sorted(item.items()))
            ensure(edge not in seen, loc, "remove duplicate relationship")
            seen.add(edge)
    for key, row in facts.items():
        ensure(row["skill"] or key in guards, f"facts/{key}", "connect the condition to a decision")
    ordered(active, data["before"])
    used = set()
    for title, group in data["startup"].items():
        ensure(text(title) and strings(group) and len(group) > 1 and set(group) <= active - used,
               f"startup/{title}", "list distinct current specialists per discovery group")
        used.update(group)


def load():
    raw = FILE.read_bytes()
    data = json.loads(raw, object_pairs_hook=unique)
    validate(data)
    return data, sha256(raw).hexdigest()


def expand(data, seeds, observations):
    """Compute the least additive closure. Neither alternatives nor ordering edges activate guides."""
    facts = set(observations)
    unknown = facts - data["facts"].keys()
    if unknown:
        raise ValueError(f"unknown facts {sorted(unknown)}, choose IDs from route.py facts")
    reasons = {name: [] for name in sorted(seeds)}
    queue = deque(reasons)

    def add(name, reason):
        if name not in reasons:
            queue.append(name)
            reasons[name] = []
        reasons[name].append(reason)

    for fact in sorted(facts):
        name = data["facts"][fact]["skill"]
        if name:
            add(name, {"fact": fact})
    while queue:
        source = queue.popleft()
        if source in data["aliases"]:
            add(data["aliases"][source], {"alias": source})
        for edge in data["companions"]:
            if edge["source"] == source and edge["fact"] in facts:
                add(edge["target"], {"with": source, "fact": edge["fact"]})
    return reasons


def render(data):
    rows = data["decisions"]
    index = {name: {k: v for k, v in row.items() if k in CORE} for name, row in rows.items()}
    groups = []
    for title, members in data["startup"].items():
        entries = [f"{rows[name]['cue']} → `{name}`" for name in members]
        groups.append(f"- **{title}** — " + " · ".join(entries))
    policy = (REF / "routing-policy.md").read_text(encoding="utf-8")
    ensure(policy.count("{{discovery}}") == 1, "startup", "restore the single {{discovery}} slot in routing-policy.md")
    return {INDEX: json.dumps(index, indent=2, ensure_ascii=False) + "\n",
            STARTUP: policy.replace("{{discovery}}", "\n".join(groups))}


def check_catalog(data, root):
    rows = data["decisions"]
    actual = {p.parent.name for p in root.glob("*/SKILL.md")} - {"engineering-mode"}
    ensure(actual == rows.keys(), "decisions", f"reconcile guide and registry IDs {sorted(actual ^ rows.keys())}")
    for name, row in rows.items():
        files = sorted(p.name for p in (root / name / "scripts").glob("*.py"))
        ensure(files == row["assets"], f"decisions/{name}/assets", f"list the shipped tools {files}")
        for fact, stem in row.get("extensions", {}).items():
            relative = f"references/{stem}.md"
            ensure((root / name / relative).is_file()
                   and f"]({relative})" in (root / name / "SKILL.md").read_text(encoding="utf-8"),
                   f"decisions/{name}/extensions/{fact}", f"restore {name}/{relative} and link it from SKILL.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "generate"))
    opts = parser.parse_args()
    try:
        data, fingerprint = load()
        check_catalog(data, ROOT)
        for path, content in render(data).items():
            if path.is_file() and path.read_bytes() == content.encode():
                continue
            if opts.command == "check":
                raise ValueError(f"NYE-ROUTE-002 {path.name}: stale discovery view. Regenerate from {FILE.name} "
                                 f"with {RECHECK.removesuffix('check')}generate and rerun {RECHECK}")
            path.write_bytes(content.encode())
            print(f"Updated {path.name}")
        caps = run_path(str(Path(__file__).with_name("capabilities.py")))
        index_sha = caps["build"](ROOT.parent, opts.command)
        print(f"Reconciled capability index {index_sha}")
        print(f"Checked {len(data['decisions'])} specialist decisions. Registry SHA-256 {fingerprint}")
    except (ValueError, OSError, KeyError, TypeError, RecursionError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()

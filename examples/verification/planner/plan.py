"""Plan checks for a deliberately closed Python fixture language; candidate source is never executed."""

import ast
import json
from pathlib import Path
import re


class Unknown(ValueError):
    """Conversion to a complete graph failed, so the affected guarantee must stay open."""


def target(body):
    if len(body) != 1 or not isinstance(body[0], ast.Return):
        raise Unknown("unsupported function body")
    expr = body[0].value
    if isinstance(expr, ast.Constant) and type(expr.value) is int:
        return None
    if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and not expr.args and not expr.keywords:
        return expr.func.id
    raise Unknown("unresolved or unsupported return expression")


def inventory(files, sink):
    edges, symbols, imports = {}, {}, set()
    entries = set()
    for path, source in sorted(files.items()):
        if re.fullmatch(r"docs/[a-z_]+\.md", path):
            continue
        match = re.fullmatch(r"src/([a-z_]+)\.py", path)
        if not match:
            raise Unknown(f"unclassified file: {path}")
        module = match[1]
        resolved, local_calls = {}, {}
        for node in ast.parse(source, filename=path).body:
            if isinstance(node, ast.ImportFrom) and not node.level and node.module and re.fullmatch(r"[a-z_]+", node.module):
                for alias in node.names:
                    name = alias.asname or alias.name
                    if name in resolved or alias.name == "*":
                        raise Unknown(f"ambiguous import in {path}")
                    resolved[name] = f"{node.module}.{alias.name}"
                    imports.add(resolved[name])
            elif (isinstance(node, ast.FunctionDef) and not node.decorator_list and not node.returns
                  and not getattr(node, "type_params", []) and not any((node.args.posonlyargs, node.args.args,
                  node.args.vararg, node.args.kwonlyargs, node.args.kwarg)) and node.name not in resolved):
                sym = f"{module}.{node.name}"
                resolved[node.name] = sym
                symbols[sym] = path
                local_calls[sym] = target(node.body)
            else:
                raise Unknown(f"unsupported definition in {path}")
        for sym, name in local_calls.items():
            if name is None:
                edges[sym] = set()
            elif name in resolved:
                edges[sym] = {resolved[name]}
            else:
                raise Unknown(f"unresolved name in {sym}")
        if module.startswith("entry_"):
            entry = f"{module}.run"
            if entry not in symbols:
                raise Unknown(f"missing entry {entry}")
            entries.add(entry)
    if sink not in symbols or imports - symbols.keys():
        raise Unknown("missing sink or unresolved imported symbol")
    return edges, symbols, entries


def ancestors(edges, sink):
    back = {}
    for caller, callees in edges.items():
        for callee in callees:
            back.setdefault(callee, set()).add(caller)
    seen, todo = {sink}, [sink]
    while todo:
        sym = todo.pop()
        for caller in back.get(sym, set()) - seen:
            seen.add(caller)
            todo.append(caller)
    return seen


def plan(policy, base, candidate, assigned=(), assigned_guarantees=()):
    checks, guides, rollout, holds = {"baseline"}, set(assigned), set(), []
    changed = {p for p in base.keys() | candidate.keys() if base.get(p) != candidate.get(p)}
    reasons, diagnostics = [], []
    for item in sorted(set(assigned_guarantees)):
        if item != policy["id"]:
            holds.append(f"unknown assigned guarantee: {item}")
            continue
        reasons.append({"assigned_guarantee": item})
        guides.update(policy["guide_ids"])
        checks.update(policy["integration_checks"])
        rollout.update(policy["rollout_checks"])
    for label, files in (("base", base), ("candidate", candidate)):
        try:
            edges, paths, entries = inventory(files, policy["sink"])
        except (Unknown, SyntaxError) as exc:
            holds.append(f"{label} inventory unknown: {exc}")
            guides.update(policy["guide_ids"])
            checks.update(policy["integration_checks"])
            rollout.update(policy["rollout_checks"])
            continue
        reaches = ancestors(edges, policy["sink"])
        affected = sorted(changed & {paths[n] for n in reaches})
        if affected:
            reasons.append({"tree": label, "changed_protected_paths": affected})
            guides.update(policy["guide_ids"])
            checks.update(policy["integration_checks"])
            rollout.update(policy["rollout_checks"])
        if label == "candidate":
            bad_roots = (entries & reaches) - set(policy["approved_entrypoints"])
            direct = {name for name, calls in edges.items() if policy["sink"] in calls}
            for kind, bad in (("entry", bad_roots), ("direct caller", direct - set(policy["approved_direct_callers"]))):
                for name in sorted(bad):
                    holds.append(f"unregistered {kind}: {name}")
                    path = paths[name]
                    node = next(n for n in ast.parse(files[path]).body
                                if isinstance(n, ast.FunctionDef) and n.name == name.rsplit(".", 1)[1])
                    site = node.body[0].value
                    route = [name]
                    while route[-1] != policy["sink"]:
                        route.append(next(iter(edges[route[-1]])))
                    diagnostics.append({"rule": "NYE-WRITER-001", "path": path, "line": site.lineno,
                                        "column": 1 + site.col_offset, "observed": " -> ".join(route),
                                        "why": f"Unregistered {kind} can reach protected publication.",
                                        "repair": "Use the approved ownership-checking entrypoint or submit this writer and its contract for separate owner review.",
                                        "recheck": "python3 -B planner/plan.py"})
    if holds:
        guides.update(policy["guide_ids"])
        checks.update(policy["integration_checks"])
        rollout.update(policy["rollout_checks"])
    return {"status": "hold" if holds else "planned", "holds": sorted(holds),
            "guides": sorted(guides), "integration": sorted(checks),
            "rollout": sorted(rollout), "reasons": reasons, "diagnostics": diagnostics}


def example():
    before = {"src/store.py": "def publish(): return 1", "src/helper.py": "def step(): return 0",
              "src/entry_api.py": "from store import publish\ndef run(): return publish()",
              "src/entry_repair.py": "def run(): return 0", "docs/help.md": "lease"}
    a = {"src/entry_repair.py": "from helper import step as apply\ndef run(): return apply()"}
    b = {"src/helper.py": "from store import publish\ndef step(): return publish()"}
    return before, a, b


def main():
    policy = json.loads(Path(__file__).with_name("policy.json").read_text())
    base, a, b = example()
    cases = {"text": {"docs/help.md": "lease spelling"}, "A": a, "B": b, "combined": {**a, **b},
             "unknown": {"src/entry_repair.py": "def run(): return eval('publish()')"}}
    print(json.dumps({k: plan(policy, base, {**base, **v}) for k, v in cases.items()}, indent=2))


if __name__ == "__main__":
    main()

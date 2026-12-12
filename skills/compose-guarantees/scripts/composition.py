"""Close the affected contracts over their premises and check plan-bound observations."""

import fnmatch
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
PREDICATES = run_path(str(HERE / "predicates.py"))
REGISTRY = ".nyestack/contracts.json"
REPORTS = {"static", "bounded", "test", "observation", "refinement"}
CHECKS = {"startup", "budget", "interval"}


def demand(condition, where, remedy):
    if not condition:
        raise ValueError(f"{where}: {remedy}")


def exact(obj, keys, where):
    demand(isinstance(obj, dict) and obj.keys() == set(keys), where,
           "supply exactly " + ", ".join(sorted(keys)))


def label(value, where):
    demand(isinstance(value, str) and 0 < len(value.strip()) <= len(value) <= 1024 and value.isprintable(),
           where, "give an explicit printable value of at most 1024 characters")


def names(values, where):
    demand(isinstance(values, list) and len(values) <= 256, where, "provide a list of at most 256 names")
    for v in values:
        label(v, where)
    demand(len(set(values)) == len(values), where, "remove duplicate values")


def count(value, where, minimum=0):
    demand(type(value) is int and minimum <= value < 2**63, where,
           f"supply an integer between {minimum} and 2^63 minus 1")


def validate_rule(rule, where, gate):
    demand(isinstance(rule, dict) and isinstance(rule.get("kind"), str), where, "identify the evidence kind")
    kind = rule["kind"]
    if kind in CHECKS:
        PREDICATES["validate"](rule)
    elif kind in REPORTS:
        exact(rule, ["kind"], where)
    elif kind == "proof":
        exact(rule, ["kind", "theorem", "statement_sha256", "axioms", "toolchain"], where)
        label(rule["theorem"], where)
        label(rule["toolchain"], where)
        gate["check_digest"](rule["statement_sha256"], where)
        names(rule["axioms"], where)
        demand("sorryAx" not in rule["axioms"], where, "remove the proof placeholder and discharge its obligation")
    elif kind == "performance":
        exact(rule, ["kind", "metric", "unit", "max", "min_samples", "workload_sha256"], where)
        for k in ("metric", "unit"):
            label(rule[k], where)
        count(rule["max"], where)
        count(rule["min_samples"], where, 1)
        gate["check_digest"](rule["workload_sha256"], where)
    else:
        raise ValueError(f"{where}: unsupported evidence kind {kind!r}. Register an independent check.")


def validate(data, registry, gate):
    exact(data, ["version", "contracts", "coverage"], REGISTRY)
    demand(type(data["version"]) is int and data["version"] == 1, REGISTRY, "use contract version 1")
    exact(data["contracts"], registry, "contracts")
    stages = {s for row in registry.values() for s in row["stages"]}
    exact(data["coverage"], stages, "coverage")
    for stage, patterns in data["coverage"].items():
        names(patterns, f"coverage.{stage}")
        demand(patterns and all(not set(p.split("/")) & {"", ".", ".."} for p in patterns),
               f"coverage.{stage}", "list repository-relative patterns for paths requiring an obligation")
    graphs = {s: {} for s in stages}
    for key, node in data["contracts"].items():
        exact(node, ["owner", "promise", "assumptions", "stages"], key)
        label(node["owner"], key)
        label(node["promise"], key)
        names(node["assumptions"], key)
        exact(node["stages"], registry[key]["stages"], key)
        for stage, group in node["stages"].items():
            where = f"{key}.{stage}"
            exact(group, ["requires", "checks"], where)
            checks = group["checks"]
            exact(checks, [i["id"] for i in registry[key]["stages"][stage]], where)
            edges = group["requires"]
            demand(isinstance(edges, dict), where, "map each provider to a joint check on this contract")
            for provider, link in edges.items():
                demand(provider in registry and stage in registry[provider]["stages"] and
                       isinstance(link, str) and link in checks, where,
                       f"register provider {provider!r} at this stage and name its joint check")
            graphs[stage][key] = sorted(edges)
            for name, spec in checks.items():
                site = f"{where}.{name}"
                exact(spec, ["scope", "rule"], site)
                label(spec["scope"], site)
                validate_rule(spec["rule"], site, gate)
    for stage, graph in graphs.items():
        try:
            tuple(TopologicalSorter(graph).static_order())
        except CycleError as exc:
            loop = " -> ".join(reversed(exc.args[1]))
            raise ValueError(f"{stage}: unsupported circular evidence {loop}. Establish a base case or "
                             "enroll one independently checked joint argument for the cycle.") from exc
    return graphs


def document(gate, repo, revision, name):
    row = gate["git"](repo, "ls-tree", "--full-tree", "-z", revision, "--", name)
    demand(row.startswith((b"100644 blob ", b"100755 blob ")), name,
           "restore the enrolled regular file. A missing or indirect policy cannot justify acceptance")
    return gate["load"](gate["git"](repo, "cat-file", "blob", f"{revision}:{name}"), name)


def closure(graph, seeds):
    """Invalidate downstream promises first. Then obtain the premises of those decisions."""
    affected = set(seeds)
    order = tuple(TopologicalSorter(graph).static_order())
    for key in order:
        if affected.intersection(graph[key]):
            affected.add(key)
    required = affected.copy()
    for key in reversed(order):
        if key in required:
            required.update(graph[key])
    return affected, required


def extend(gate, repo, identity, registry, paths, stage, seeds, context):
    data = document(gate, repo, identity["base"], REGISTRY)
    graphs = validate(data, registry, gate)
    policy = gate["POLICY"]
    edits = {REGISTRY, policy}.intersection(paths)
    if edits:
        future = document(gate, repo, identity["candidate"], REGISTRY)
        manifest = document(gate, repo, identity["candidate"], policy)
        successor = gate["validate_policy"](manifest)
        validate(future, successor, gate)
        if gate["canonical_sha"]([manifest, future]) != context.get("successor_sha256"):
            demand(future == data and registry.keys() == successor.keys() and all(
                set(row["paths"]) <= set(successor[k]["paths"]) and row["skills"] == successor[k]["skills"]
                and row["stages"] == successor[k]["stages"] for k, row in registry.items()), REGISTRY,
                "the contract or selector changed. Restore the approved policy or have the protected controller "
                "authorize the exact successor digest separately. The old obligations still apply")
    graph = graphs.get(stage, {})
    patterns = data["coverage"].get(stage, [])
    demand(len(paths) * len(patterns) <= 4_000_000, REGISTRY, "split the change to fit the coverage comparison bound")
    matched = set().union(*seeds.values()) if seeds else set()
    for path in paths:
        if path not in matched and any(fnmatch.fnmatchcase(path, p) for p in patterns):
            raise ValueError(f"{path!r}: NYE-CONTRACT-001 unclassified {stage} change. Enroll the path "
                             "in a base-owned guarantee and recheck the combined tree.")
    direct = set(seeds)
    if edits:
        direct.update(graph)
    affected, required = closure(graph, direct)
    info = {"registry_sha256": gate["canonical_sha"](data),
            "tools": {p.name: gate["sha"](p.read_bytes()) for p in [Path(__file__), HERE / "predicates.py"]},
            "invalidated": sorted(affected), "premises": sorted(required - affected),
            "contracts": {k: data["contracts"][k] for k in sorted(required)}}
    return info, required


def check_facts(gate, spec, facts):
    rule = spec["rule"]
    kind = rule["kind"]
    if kind in CHECKS:
        return PREDICATES["evaluate"](rule, facts)
    extra = {"proof": ["theorem", "statement_sha256", "axioms", "toolchain"],
             "performance": ["metric", "unit", "workload_sha256", "value", "samples"]}
    exact(facts, ["report_sha256", *extra.get(kind, [])], kind)
    gate["check_digest"](facts["report_sha256"], f"{kind}.report_sha256")
    if kind == "proof":
        names(facts["axioms"], "proof.axioms")
        demand(set(facts["axioms"]) <= set(rule["axioms"]) and all(
            facts[k] == rule[k] for k in ("theorem", "statement_sha256", "toolchain")), kind,
            "recheck the exact theorem, definition digest, toolchain and permitted axiom set")
    if kind == "performance":
        count(facts["value"], kind)
        count(facts["samples"], kind, 1)
        demand(all(facts[k] == rule[k] for k in ("metric", "unit", "workload_sha256")), kind,
               "restore the declared workload, metric and units")
        demand(facts["samples"] >= rule["min_samples"] and facts["value"] <= rule["max"], kind,
               f"observed {facts['value']} {rule['unit']} in {facts['samples']} samples. "
               f"Require at most {rule['max']} across at least {rule['min_samples']} samples")
    return facts


def inspect(gate, plan, receipts, evidence):
    nodes = plan["composition"]["contracts"]
    expected = {(r["guarantee"], r["check"]): r for r in receipts}
    reports = {}
    problems = []
    for raw in evidence:
        row = gate["load"](raw, "evidence")
        exact(row, ["plan_sha256", "guarantee", "check", "issuer", "scope", "kind", "facts"], "evidence")
        for field in ("guarantee", "check", "issuer"):
            gate["check_id"](row[field], f"evidence.{field}")
        key = row["guarantee"], row["check"]
        label_id = "/".join(key)
        demand(key in expected and key not in reports, label_id, "supply one observation per required result")
        receipt = expected[key]
        spec = nodes[key[0]]["stages"][plan["stage"]]["checks"][key[1]]
        demand(gate["sha"](raw) == receipt["evidence_sha256"] and
               all(row[k] == receipt[k] for k in ("plan_sha256", "issuer")) and
               row["scope"] == spec["scope"] and row["kind"] == spec["rule"]["kind"],
               label_id, "evidence bytes, identity, scope or kind differ. Reissue the exact required observation")
        try:
            reports[key] = check_facts(gate, spec, row["facts"])
        except ValueError as exc:
            problems.append(f"{label_id}: {str(exc).rstrip('.')}. Correct the affected contract or facts and rerun verify.")
            reports[key] = None
    for key in sorted(expected.keys() - reports.keys()):
        problems.append(f"{'/'.join(key)}: missing evidence. Supply the trusted --evidence file and rerun verify.")
    return problems, {"/".join(k): v for k, v in sorted(reports.items())}

"""Close the affected contracts over their premises and check plan-bound observations."""

import fnmatch
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
PREDICATES = run_path(str(HERE / "predicates.py"))
SYSTEMS = run_path(str(HERE / "systems.py"))
ATTEST = run_path(str(HERE / "attest.py"))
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
    elif kind in SYSTEMS["KINDS"]:
        SYSTEMS["validate"](gate, rule)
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
    signed = isinstance(data, dict) and "observers" in data
    extras = set(data) & {"observers", "dependency_stages"} if isinstance(data, dict) else set()
    exact(data, {"version", "contracts", "coverage"} | extras, REGISTRY)
    if signed:
        ATTEST["validate"](gate, data["observers"], registry)
    demand(type(data["version"]) is int and data["version"] == 1, REGISTRY, "use contract version 1")
    exact(data["contracts"], registry, "contracts")
    stages = {s for row in registry.values() for s in row["stages"]}
    exact(data["coverage"], stages, "coverage")
    names(data.get("dependency_stages", []), "dependency_stages")
    demand(set(data.get("dependency_stages", [])) <= stages, "dependency_stages", "enroll only declared stages")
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
            joint = []
            for provider, link in edges.items():
                demand(provider in registry and stage in registry[provider]["stages"], where,
                       f"register provider {provider!r} at this stage and name its joint check")
                if type(link) is dict:
                    validate_input(link, provider, registry, data, stage, group, where)
                    demand(link["check"] not in joint, where, "use one provider per typed input")
                    joint.append(link["check"])
                else:
                    demand(type(link) is str and link in checks, where,
                           f"register provider {provider!r} at this stage and name its joint check")
            graphs[stage][key] = sorted(edges)
            for name, spec in checks.items():
                site = f"{where}.{name}"
                reuse = isinstance(spec, dict) and "reuse" in spec
                keyed = isinstance(spec, dict) and "key" in spec
                exact(spec, ["scope", "rule"] + (["reuse"] if reuse else []) + (["key"] if keyed else []), site)
                label(spec["scope"], site)
                rule = spec["rule"]
                validate_rule(rule, site, gate)
                if keyed:
                    PREDICATES["observation_key"](spec["key"], site)
                    demand(rule["kind"] == "interval" and rule["unit"] == spec["key"]["unit"] and not reuse,
                           site, "bind a current interval in the key's original unit")
                if reuse:
                    demand(name not in edges.values() and name not in joint, site, "rerun joint checks on current provider observations")
                    ATTEST["reuse_policy"](gate, spec, stage, signed)
                for skill in SYSTEMS["required_guides"](rule):
                    demand(skill in registry[key]["skills"], site,
                           f"include the assigned specialist in the guarantee's skills ({skill})")
                if rule["kind"] in ("implementation", "provenance"):
                    demand(signed and stage != "merge", site, "require signed observations at an artifact stage")
                if rule["kind"] == "implementation":
                    proof = checks.get(rule["proof"])
                    owners = {c["id"]: c["issuer"] for c in registry[key]["stages"][stage]}
                    demand(isinstance(proof, dict) and isinstance(proof.get("rule"), dict)
                           and proof["rule"].get("kind") == "proof" and owners[name] != owners[rule["proof"]],
                           site, "link the named proof check to a different implementation observer")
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
            demand(gate["canonical_sha"](future) == gate["canonical_sha"](data) and registry.keys() == successor.keys() and all(
                set(row["paths"]) <= set(successor[k]["paths"]) and row["skills"] == successor[k]["skills"]
                and row["stages"] == successor[k]["stages"] for k, row in registry.items()), REGISTRY,
                "the contract or selector changed. Restore the approved policy or have the protected controller "
                "authorize the exact successor digest separately. The old obligations still apply")
    graph = graphs.get(stage, {})
    discovered = None
    if stage in data.get("dependency_stages", []):
        observed = context.get("dependencies")
        exact(observed, ("base", "candidate", "inputs"), "context.dependencies")
        demand(all(observed[k] == identity[k] for k in ("base", "candidate")), "context.dependencies",
               "recompute the source inventory for this base and combined commit")
        discovered = observed["inputs"]
        exact(discovered, graph, "dependencies.inputs")
        changed = set(paths)
        for key, inputs in discovered.items():
            gate["array"](inputs, key, 8192)
            for path in inputs:
                label(path, key)
                demand(not set(path.split("/")) & {"", ".", ".."}, key, "use exact repository-relative inputs")
            demand(inputs == sorted(set(inputs)), key, "sort and deduplicate the input inventory")
            indirect = changed.intersection(inputs)
            if indirect:
                seeds[key] = sorted(indirect.union(seeds.get(key, [])))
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
            "tools": {p.name: gate["sha"](p.read_bytes()) for p in [Path(__file__), HERE / "predicates.py",
                     HERE / "systems.py", HERE / "attest.py"]},
            "invalidated": sorted(affected), "premises": sorted(required - affected),
            "contracts": {k: data["contracts"][k] for k in sorted(required)}}
    if discovered is not None:
        info["dependency_inputs_sha256"] = gate["canonical_sha"](discovered)
    for node in info["contracts"].values():
        for spec in node["stages"][stage]["checks"].values():
            rule = spec["rule"]
            for skill in SYSTEMS["required_guides"](rule):
                tool = Path(SYSTEMS["specialist"](skill)["__file__"])
                info["tools"][skill + "/check.py"] = gate["sha"](tool.read_bytes())
    if "observers" in data:
        ATTEST["prepare"](gate, repo, identity, info, registry, stage, context, data["observers"], graph)
    return info, required


def check_facts(gate, spec, facts, plan, group):
    rule = spec["rule"]
    kind = rule["kind"]
    if kind in CHECKS:
        return PREDICATES["evaluate"](rule, facts)
    if kind in SYSTEMS["KINDS"]:
        return SYSTEMS["evaluate"](gate, rule, facts, plan, group)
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


def typed_edges(group):
    return {ref["check"]: (provider, ref) for provider, ref in group["requires"].items() if type(ref) is dict}


def validate_input(ref, provider, registry, data, stage, group, where):
    """Old string edges specify ordering only. A typed interval input binds one exact observation."""
    exact(ref, ("check", "source", "issuer", "key", "relation"), where)
    for field in ("check", "source", "issuer"):
        demand(type(ref[field]) is str, where, f"identify the provider and consumer checks in {field}")
    issuers = {item["id"]: item["issuer"] for item in registry[provider]["stages"][stage]}
    demand(issuers.get(ref["source"]) == ref["issuer"], where, "restore the exact source check and assigned issuer")
    PREDICATES["observation_key"](ref["key"], where)
    owner = data["contracts"][provider]
    demand(type(owner) is dict and type(owner.get("stages")) is dict and
           type(owner["stages"].get(stage)) is dict and type(owner["stages"][stage].get("checks")) is dict,
           where, f"restore the checked provider stage {provider}.{stage}")
    inputs = owner["stages"][stage]["checks"]
    upstream, downstream = inputs.get(ref["source"]), group["checks"].get(ref["check"])
    demand(type(upstream) is dict and type(downstream) is dict and
           all(type(spec.get("rule")) is dict and spec["rule"].get("kind") == "interval"
               for spec in (upstream, downstream)), where, "link two interval checks at this stage")
    demand(upstream.get("key") == ref["key"] and "reuse" not in upstream and "reuse" not in downstream,
           where, "pin the same observation key and require current results at both ends")
    PREDICATES["scale"](ref["key"], downstream["rule"].get("unit"), ref["relation"])
    if "key" in downstream:
        demand(downstream["key"] == {**ref["key"], "unit": downstream["rule"]["unit"]}, where,
               "pass the complete key forward, changing only a checked unit")


def inspect_link(reference, facts, reports, expected):
    provider, ref = reference
    source = provider, ref["source"]
    label = "/".join(source)
    actual = reports.get(source)
    demand(actual is not None, label, "resolve this provider observation first")
    exact(facts, ["from", "copy"] if type(facts) is dict and "copy" in facts else ["from"], label)
    demand(facts["from"] == label, label, "use a direct reference to the declared source")
    demand("copy" not in facts or type(facts["copy"]) is dict, label, "omit an absent copy")
    receipt = expected[source]
    demand(receipt["issuer"] == ref["issuer"], label, "use the exact assigned issuer")
    return actual, {"source": label, "issuer": receipt["issuer"], "source_sha256": receipt["evidence_sha256"]}


def inspect(gate, plan, receipts, evidence):
    nodes = plan["composition"]["contracts"]
    expected = {(r["guarantee"], r["check"]): r for r in receipts}
    reports, rows = {}, {}
    problems = []
    stage = plan["stage"]
    groups = {name: node["stages"][stage] for name, node in nodes.items()}
    for raw in evidence:
        row = gate["load"](raw, "evidence")
        exact(row, ["plan_sha256", "guarantee", "check", "issuer", "scope", "kind", "facts"], "evidence")
        for field in ("guarantee", "check", "issuer"):
            gate["check_id"](row[field], f"evidence.{field}")
        key = row["guarantee"], row["check"]
        label_id = "/".join(key)
        demand(key in expected and key not in rows, label_id, "supply one observation per required result")
        receipt = expected[key]
        spec = groups[key[0]]["checks"][key[1]]
        demand(gate["sha"](raw) == receipt["evidence_sha256"] and
               all(row[k] == receipt[k] for k in ("plan_sha256", "issuer")) and
               row["scope"] == spec["scope"] and row["kind"] == spec["rule"]["kind"],
               label_id, "evidence bytes, identity, scope or kind differ. Reissue the exact required observation")
        rows[key] = row["facts"]
    order = TopologicalSorter({name: sorted(s["requires"]) for name, s in sorted(groups.items())})
    for name in order.static_order():
        group = groups[name]
        typed = typed_edges(group)
        for check, spec in sorted(group["checks"].items()):
            key = name, check
            if key not in rows:
                continue
            facts = rows[key]
            try:
                if check in typed:
                    ref = typed[check][1]
                    source, provenance = inspect_link(typed[check], facts, reports, expected)
                    result = PREDICATES["bind"](spec["rule"], ref["key"], source["key"],
                                                source["producer"], ref["relation"], facts.get("copy"))
                    reports[key] = {**result, **provenance}
                elif "key" in spec:
                    exact(facts, ["key", "interval"], name)
                    PREDICATES["observation_key"](facts["key"], name)
                    demand(facts["key"] == spec["key"], name, "remeasure the protected subject, window and inputs")
                    reports[key] = {**check_facts(gate, spec, facts["interval"], plan, group["checks"]),
                                    "key": facts["key"]}
                else:
                    reports[key] = check_facts(gate, spec, facts, plan, group["checks"])
            except ValueError as exc:
                problems.append(f"{name}/{check}: {str(exc).rstrip('.')}. Correct the affected contract or facts and rerun verify.")
                reports[key] = None
    for key in sorted(expected.keys() - reports.keys()):
        problems.append(f"{'/'.join(key)}: missing evidence. Supply the trusted --evidence file and rerun verify.")
    return problems, {"/".join(k): v for k, v in sorted(reports.items())}

"""Fixed replay methods for project claims. A contribution cannot supply an executable."""

import base64
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
import re
from runpy import run_path
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
S = run_path(str(HERE / "knowledge_store.py"))
need, fields, short = S["need"], S["fields"], S["short"]
key, digest, identity = S["key"], S["digest"], S["identity"]
sha, parse, read = S["sha"], S["parse"], S["read"]
TYPES = {
    "theorem": ("premise", "report"),
    "conditional": ("conditional", "report"),
    "counterexample": ("refutation", "report"),
    "finite": ("bounded", "report"),
    "diagnostic": ("descriptive", "report"),
    "review": ("review",),
    "observation": ("observed", "report"),
}
METHODS = {"lean": {"theorem", "conditional", "counterexample"}, "strict-boundary": {"counterexample"},
           "science": {"finite"}, "review": {"review"}, "batch-port": {"observation"},
           "study": {"diagnostic"}, "journey": {"observation"},
           "instances": {"finite"}, "system": {"finite"}, "specialist": {"observation"},
           "model": {"finite", "counterexample"}}


def claim_id(claim):
    fields(claim, "kind discipline statement scope subject_sha256 context_sha256 variables units assumptions", "claim")
    need(key(claim["kind"]) in TYPES, "claim.kind", "select an established claim kind")
    for field in ("statement", "discipline", "scope", "units"):
        short(claim[field], field)
    for field in ("context_sha256", "subject_sha256"):
        digest(claim[field], field)
    for name in ("variables", "assumptions"):
        values = claim[name]
        need(type(values) is list and len(values) <= 256 and all(short(v, name) for v in values)
             and len(set(values)) == len(values), name, "supply distinct declarations in canonical order")
    return identity("claim", claim)


def validate(policy):
    fields(policy, "version project goals reviewers conflicts", "policy")
    need(type(policy["version"]) is int and policy["version"] == 1, "version", "use policy version 1")
    key(policy["project"])
    goals = policy["goals"]
    need(type(goals) is dict and 1 <= len(goals) <= 256, "goals", "provide 1 to 256 protected consumer questions")
    need(type(policy["reviewers"]) is dict, "reviewers", "map independent reviewer IDs to keys")
    for issuer, value in policy["reviewers"].items():
        need(key(issuer) != "controller" and type(value) is str, issuer, "select a dedicated reviewer")
        blob = base64.b64decode(value, validate=True)
        need(len(blob) == 51 and blob.startswith(b"\0\0\0\x0bssh-ed25519\0\0\0\x20"), issuer,
             "supply the base64 field of a pinned Ed25519 key")
    claims = {}
    for name, spec in goals.items():
        fields(spec, "claim routes", key(name))
        claims[name] = claim_id(spec["claim"])
        need(type(spec["routes"]) is dict and 1 <= len(spec["routes"]) <= 32, name, "supply 1 to 32 sufficient routes")
    need(len(set(claims.values())) == len(goals), "claims", "put alternatives under a single claim")
    edges = {n: set() for n in goals}
    for name, spec in goals.items():
        for route, rule in spec["routes"].items():
            fields(rule, "method issuer params needs pins", key(route))
            kind = key(rule["method"])
            need(kind in METHODS and spec["claim"]["kind"] in METHODS[kind], route, "use a registered method for this kind")
            need(type(rule["params"]) is dict and type(rule["pins"]) is dict and type(rule["needs"]) is dict,
                 route, "declare parameters, expected input digests and typed premises")
            if kind == "review":
                need(key(rule["issuer"]) in policy["reviewers"], route, "require a registered reviewer")
            else:
                need(rule["issuer"] == "controller", route, "use independent local replay")
            for alias, value in rule["pins"].items():
                digest(value, key(alias))
            knobs = rule["params"]
            if kind == "lean":
                fields(knobs, "declaration", route)
                short(knobs["declaration"], route)
                need("target" in rule["pins"], route, "pin the reviewed target before admitting proofs")
            elif kind == "review":
                fields(knobs, "purpose", route)
                short(knobs["purpose"], route)
            elif kind == "science":
                fields(knobs, "mode", route)
                need(knobs["mode"] in ("bundle", "network", "loop") and {"goal", "plan"} <= rule["pins"].keys()
                     and rule["pins"]["goal"] == spec["claim"]["subject_sha256"], route,
                     "pin the consumer goal, original plan and selected scientific method")
            elif kind == "model":
                fields(knobs, "configuration", route)
                name_cfg = short(knobs["configuration"], route)
                need(name_cfg.endswith(".cfg") and set(rule["pins"]) == {"model", "config", "target"}
                     and rule["pins"]["target"] == spec["claim"]["subject_sha256"], route,
                     "bind the original model, configuration and expected target")
            elif kind in ("instances", "system", "specialist"):
                fields(knobs, "skill", route)
                skill = key(knobs["skill"])
                path, registry, tag = adapter(kind)
                need(skill in registry and set(rule["pins"]) == {tag}
                     and rule["pins"][tag] == spec["claim"]["subject_sha256"], route,
                     f"pin the {tag} and use one published {kind} checker at {path.name}")
            elif kind == "study":
                fields(knobs, "audience", route)
                key(knobs["audience"], route)
                need(set(rule["pins"]) == {"study", "protocol", "custody", "data"}
                     and rule["pins"]["study"] == spec["claim"]["subject_sha256"], route,
                     "pin the authorized study, protocol, custody history and observations")
            elif kind == "journey":
                need(not knobs and set(rule["pins"]) == {"build", "window"}
                     and rule["pins"]["build"] == spec["claim"]["subject_sha256"], route,
                     "pin the build and observation window")
            elif kind == "batch-port":
                need(not knobs and set(rule["pins"]) == {"adapter"}
                     and rule["pins"]["adapter"] == spec["claim"]["subject_sha256"] and len(rule["needs"]) == 1,
                     route, "freeze the adapter build and require the batch theorem")
            elif kind == "strict-boundary":
                need(knobs == {"variant": "strict"}, route, "select the strict-boundary check")
            for ref, edge in rule["needs"].items():
                fields(edge, "relation claim_sha256 module", key(ref))
                need(ref in goals and claims[ref] == edge["claim_sha256"], ref, "pin the exact upstream proposition")
                if edge["relation"] == "lean-import":
                    need(kind == "lean" and goals[ref]["claim"]["kind"] in {"theorem", "conditional", "counterexample"}
                         and re.fullmatch(r"[A-Z][A-Za-z0-9_]*", short(edge["module"], ref)),
                         ref, "use a named theorem module and recheck the implication")
                else:
                    need(edge["relation"] == "exact" and edge["module"] is None and kind != "lean", ref,
                         "provide a checked import for a theorem or an exact scoped prerequisite for local evidence")
                edges[name].add(ref)
    try:
        list(TopologicalSorter(edges).static_order())
    except CycleError as exc:
        raise ValueError(f"Unproved circular dependence {exc.args[1]}. Encapsulate induction in a checked theorem.") from exc
    seen = set()
    need(type(policy["conflicts"]) is list, "conflicts", "supply a list of incompatible goal pairs")
    for pair in policy["conflicts"]:
        need(type(pair) is list and len(pair) == 2 and all(key(a) in goals for a in pair)
             and pair[0] != pair[1] and tuple(sorted(pair)) not in seen, "conflicts", "choose distinct registered claims")
        seen.add(tuple(sorted(pair)))
    return claims


def adapter(kind):
    if kind == "specialist":
        path = HERE / "tool_replay.py"
        return path, run_path(str(path))["SPECIALISTS"], "problem"
    if kind == "system":
        path = HERE.parents[1] / "compose-guarantees/scripts/systems.py"
        return path, run_path(str(path))["GUIDES"], "contract"
    path = HERE / "instance_checks.py"
    return path, run_path(str(path))["OPERATIONS"], "instances"


def operation_path(method, skill):
    if method == "specialist":
        return run_path(str(HERE / "tool_replay.py"))["source"](skill)
    filename = "example.py" if method == "instances" else "check.py"
    return HERE.parents[1] / key(skill) / "scripts" / filename


def tool(method):
    """Reopen only routes depending on a changed checker, excluding unrelated theorems and evidence bytes."""
    paths = [Path(__file__), HERE / "knowledge_store.py", HERE / "knowledge.py"]
    extras = {"python": list(sys.version_info[:3])}
    if method == "model":
        formal = run_path(str(HERE / "formal.py"))
        paths.append(HERE / "formal.py")
        extras["tlc"] = formal["JAR"]
    if method == "lean":
        formal = run_path(str(HERE / "formal.py"))
        paths.extend([HERE / "formal.py", HERE.parents[2] / formal["OBSERVER"], HERE / "verification_gate.py"])
        paths.extend([HERE / "lean_environment.py", formal["ENV"]["LOCK"]])
        extras.update(lean=formal["LEAN"], core=sorted(formal["CORE"]))
    if method == "review":
        paths.append(HERE / "worker_delivery.py")
    if method in ("instances", "system", "specialist"):
        paths.append(adapter(method)[0])
    if method == "study":
        paths.extend([HERE / "study_evidence.py", HERE.parents[1] / "audit-paper-claims/scripts/check_research.py"])
    if method == "journey":
        paths.extend([HERE / "reservations.py", HERE / "observe_journey.py"])
        extras["sqlite"] = S["sqlite3"].sqlite_version
    if method == "batch-port":
        paths.extend([HERE / "reservations.py", HERE / "check_reservations.py"])
        extras["sqlite"] = S["sqlite3"].sqlite_version
    if method == "science":
        paths.append(HERE / "science.py")
    return {**extras, "files": {path.name: sha(read(path)) for path in paths}}


def route_id(rule, policy):
    return identity("route", [rule, policy["reviewers"].get(rule["issuer"])])


def lean(goal, rule, files, providers, env):
    """Check the independently frozen fingerprint, elaborated definitions, imports, proof and axiom closure."""
    formal = run_path(str(HERE / "formal.py"))
    fields(rule["params"], "declaration", "lean")
    name = short(rule["params"]["declaration"], "declaration")
    fields(files, "target source", "lean.files")
    need(rule["pins"].get("target") == sha(files["target"]), "lean", "pin the independently reviewed target")
    target = parse(files["target"])
    fields(target, "exports imports", "lean.target")
    need(type(target["exports"]) is dict and type(target["imports"]) is dict and name in target["exports"],
         name, "include the required declaration")
    for label, entry in target["exports"].items():
        fields(entry, "shape kind axioms", label)
        digest(entry["shape"], label)
        need(type(entry["axioms"]) is list and set(entry["axioms"]) <= formal["CORE"],
             label, "remove unapproved logical dependencies")
    need(target["exports"][name]["kind"] == "theorem", name, "select an actual theorem")
    need(goal["subject_sha256"] == identity("lean-target", [formal["LEAN"], name, target]), name,
         "restore the original specification, imports and allowed axioms")
    imports = {}
    for ref, parent in providers.items():
        module = rule["needs"][ref]["module"]
        need(module not in imports and module in target["imports"] and parent["row"]["method"] == "lean",
             ref, "supply a distinct reachable Lean module for the exact premise")
        info = target["imports"][module]
        fields(info, "path sha256", module)
        need(info["path"].endswith("/" + module + ".lean")
             and sha(parent["files"]["source"]) == info["sha256"], ref,
             "recheck the consuming theorem against this proof revision")
        imports[module] = parent["files"]["source"]
        for sub, data in parent["imports"].items():
            need(sub not in imports or imports[sub] == data, sub, "resolve conflicting imported modules")
            imports[sub] = data
    need(set(imports) == set(target["imports"]) and all(sha(raw) == target["imports"][m]["sha256"]
         for m, raw in imports.items()), name, "restore the complete reviewed import closure")
    need(env.get("lean") and (env.get("trusted_local") or env.get("isolated")), "lean",
         "supply --lean and select --isolated or --trusted-local for independently trusted inputs only")
    runner = formal["Runner"](env["lean"], isolated=bool(env.get("isolated")))
    observed, dependencies = runner.module(files["source"], imports, name)
    formal["compare"](name, target["exports"], observed)
    need(name in observed, name, "restore the intended declaration")
    reached, work = set(), [name]
    while work:
        here = work.pop()
        if here not in reached:
            reached.add(here)
            work.extend(dependencies.get(here, []))
    for ref, parent in providers.items():
        need(parent["row"]["result"]["declaration"] in reached, ref, "consume the imported theorem in the actual proof")
    return {"declaration": name, "signature": observed[name]["shape"], "axioms": observed[name]["axioms"],
            "dependency_closure": sorted(reached), "imports": sorted(imports), "strength": "kernel"}, imports


def boundary(goal, rule, files):
    fields(rule["params"], "variant", "reservation")
    need(rule["params"]["variant"] == "strict" and goal["subject_sha256"] == identity("reservation", "strict"),
         "reservation", "use the protected strict-boundary proposition")
    fields(files, "witness", "reservation")
    values = parse(files["witness"])
    fields(values, "free requested", "witness")
    f, q = values["free"], values["requested"]
    need(all(type(x) is int and 0 <= x < 2**63 for x in (f, q)), "witness", "provide nonnegative integer operands")
    expected = f - q if q <= f else None
    candidate = f - q if q < f else None
    need(expected != candidate, "witness", "exhibit an actual difference between inclusive and strict acceptance")
    return {"strength": "counterexample", "witness": values, "expected": expected, "strict": candidate}


def science(goal, rule, files):
    fields(rule["params"], "mode", "science")
    fields(files, "plan goal witness", "science")
    mode = rule["params"]["mode"]
    need(mode in ("bundle", "network", "loop") and set(rule["pins"]) >= {"goal", "plan"}
         and goal["subject_sha256"] == sha(files["goal"]), "science", "bind the consumer goal and original problem")
    source = HERE / "science.py"
    engine = ModuleType("science")
    engine.__file__ = str(source)
    plan, witness = parse(files["plan"]), parse(files["witness"])
    # Standalone checkers share the helpers imported from the installed runner. Do not consult sys.path.
    prior = {k: sys.modules.get(k) for k in ("science", "interactions", "cybernetics")}
    try:
        sys.modules["science"] = engine
        exec(compile(read(source), str(source), "exec"), engine.__dict__)
        local = vars(engine)[mode](plan, witness)
        result = engine.consume(mode, plan, local, parse(files["goal"]))
    finally:
        for name, module in prior.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module
    need(result["status"] == "verified", "science", f"replay missing transfers {result['unresolved']}")
    # Use the science CLI's JSON representation for tuple-valued results and integer state indices.
    return {"strength": "bounded", "result": parse(S["encode"](result))}


def signed_review(policy, goal, rule, files, now):
    fields(rule["params"], "purpose", "review")
    fields(files, "review signature subject", "review.files")
    row = parse(files["review"])
    fields(row, "type claim subject purpose reviewer decision basis dissent limitations expires", "review")
    need(row["type"] == "nyestack-judgment-v1" and row["claim"] == claim_id(goal)
         and row["subject"] == sha(files["subject"]) == goal["subject_sha256"]
         and row["purpose"] == rule["params"]["purpose"] and row["reviewer"] == rule["issuer"],
         "review", "bind this review to the exact question, subject, issuer and purpose")
    for field in ("decision", "basis", "limitations", "purpose"):
        short(row[field], field)
    need(type(row["dissent"]) is list and all(short(v, "dissent") for v in row["dissent"]),
         "review", "preserve dissent explicitly")
    need(S["integer"](row["expires"], "expires") > now, "review", "obtain a current review")
    delivery = run_path(str(HERE / "worker_delivery.py"))
    config = {"reviewer": row["reviewer"], "key": policy["reviewers"][row["reviewer"]]}
    delivery["verify_review"](config, row, files["signature"].decode("ascii"))
    return {"strength": "attributable judgment", "review": row, "expires": row["expires"]}


def model(goal, rule, files, env):
    formal = run_path(str(HERE / "formal.py"))
    fields(files, "target model config", "model")
    entry = parse(files["target"])
    fields(entry, "model properties outcome model_sha256 config_sha256", "target")
    config, name = rule["params"]["configuration"], entry["model"]
    need(type(name) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*[.]tla", Path(name).name)
         and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*[.]cfg", Path(config).name), "target", "use reviewed model filenames")
    need(entry["model_sha256"] == sha(files["model"]) and entry["config_sha256"] == sha(files["config"])
         and entry["properties"] and re.findall(r"(?m)^INVARIANT\s+(\w+)", files["config"].decode()) == entry["properties"],
         name, "reconcile the configuration, model bytes and all invariants")
    outcome = entry["outcome"]
    need((goal["kind"] == "finite" and type(outcome) is int and outcome > 0) or
         (goal["kind"] == "counterexample" and outcome == "stale-lease"),
         config, "preserve the positive state count or the explicit stale-lease violation")
    need(env.get("lean") and env.get("jar") and (env.get("isolated") or env.get("trusted_local")), config,
         "supply the reviewed --lean, --jar and isolation mode")
    runner = formal["Runner"](env["lean"], env["jar"], isolated=bool(env.get("isolated")))
    runner.model(config, entry, {name: files["model"], config: files["config"]})
    return {"strength": "bounded model" if goal["kind"] == "finite" else "checked counterexample",
            "properties": entry["properties"], "outcome": outcome, "limits": ["configured model only"]}


def compute(method, skill, files):
    path, registry, tag = adapter(method)
    need(skill in registry, skill, "choose a registered operation")
    engine = run_path(str(path))
    if method == "specialist":
        return engine["verify"](skill, files)
    if method == "instances":
        fields(files, "instances answers", method)
        return engine["verify"](skill, parse(files[tag]), parse(files["answers"]))
    fields(files, "contract facts", method)
    checker = operation_path(method, skill)
    data = read(checker)
    module = {"__name__": "installed_specialist", "__file__": str(checker)}
    exec(compile(data, str(checker), "exec"), module)
    contract, facts = parse(files[tag]), parse(files["facts"])
    module["validate"](contract)
    observations = module["check"](contract, facts)
    return {"skill": skill, "strength": "checked specialist facts", "source_sha256": sha(data),
            "observations": parse(S["encode"](observations)),
            "limits": ["provided facts under this rule", "independent collection and implementation link required"]}


def evaluate(policy, goal, rule, files, providers, env, now):
    need(all(k in files and sha(files[k]) == h for k, h in rule["pins"].items()),
         "input", "restore each pinned input or review a different route")
    method = rule["method"]
    if method == "lean":
        return lean(goal, rule, files, providers, env)
    if method in ("instances", "system", "specialist"):
        return compute(method, rule["params"]["skill"], files), {}
    if method == "study":
        checker = run_path(str(HERE / "study_evidence.py"))
        return checker["check"](files, policy["project"], rule["params"]["audience"]), {}
    if method == "journey":
        return run_path(str(HERE / "observe_journey.py"))["observe"](files, now), {}
    if method == "batch-port":
        fields(files, "adapter", "batch-port")
        parent = next(iter(providers.values()))["row"]
        need(parent["method"] == "lean" and parent["result"]["declaration"] == "Batch.exact", "batch-port",
             "resolve the reviewed conservation theorem for this adapter")
        return run_path(str(HERE / "check_reservations.py"))["replay"](files["adapter"]), {}
    if method == "model":
        return model(goal, rule, files, env), {}
    if method == "strict-boundary":
        return boundary(goal, rule, files), {}
    if method == "science":
        return science(goal, rule, files), {}
    if method == "review":
        if providers:
            basis = parse(files["subject"])
            fields(basis, "type question evidence", "subject")
            short(basis["question"], "question")
            links = {k: identity("evidence", item["row"]) for k, item in providers.items()}
            need(basis["type"] == "nyestack-review-basis-v1" and basis["evidence"] == links, "review",
                 "sign the exact question and independently replayed evidence set")
        return signed_review(policy, goal, rule, files, now), {}
    raise ValueError("Unknown verification method. Register an independent verifier before admitting evidence.")

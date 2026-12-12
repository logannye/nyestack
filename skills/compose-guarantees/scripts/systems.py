"""Predicates for shared effects, resource histories, release links and specialist checks."""

from functools import lru_cache
from pathlib import Path
from runpy import run_path


DERIVED = ("reconcile-data", "verify-incremental-computation")
GUIDES = ("verify-memory-safety", "verify-atomics", "verify-failure-atomicity", "enforce-authority",
          "protect-data-flow", "design-algorithms", "verify-numerics", "optimize-kernels") + DERIVED
KINDS = ("specialist", "derived-view", "effects", "resources", "implementation", "provenance", "throughput", "controls")
EFFECTS = ("reads", "writes", "transfers", "emits", "capabilities")


def require(condition, where, action):
    if not condition:
        raise ValueError(f"{where}: {action}")


def exact(row, fields, where):
    require(type(row) is dict and set(row) == set(fields), where,
            "supply exactly " + ", ".join(sorted(fields)))


def number(value, where, low=0, high=2**63-1):
    require(type(value) is int and low <= value <= high, where, f"supply an integer in [{low}, {high}]")


def token(value, where):
    require(type(value) is str and value.isprintable() and 0 < len(value.strip()) <= len(value) <= 256,
            where, "name the exact value or observation")


def unique(values, where):
    require(type(values) is list and len(values) <= 512, where, "provide a list of at most 512 values")
    for value in values:
        token(value, where)
    require(len(set(values)) == len(values), where, "remove duplicate names")


def mapping(row, where):
    require(type(row) is dict and 0 < len(row) <= 512, where, "supply a nonempty mapping of up to 512 entries")
    for name in row:
        token(name, where)


@lru_cache(maxsize=len(GUIDES))
def specialist(name):
    require(name in GUIDES, "specialist.skill", "select an installed systems specialist")
    path = Path(__file__).resolve().parents[2] / name / "scripts/check.py"
    require(path.is_file(), name, "install this guide alongside compose-guarantees from the same release")
    return run_path(str(path))


def required_guides(rule):
    """Use one inventory for enrollment and checker fingerprints."""
    if rule["kind"] == "specialist":
        return (rule["skill"],)
    return DERIVED if rule["kind"] == "derived-view" else ()


def view_policy(rule):
    return {"snapshot": rule["source"]["snapshot"], "cuts": rule["cuts"]}


def validate(gate, rule):
    kind = rule["kind"]
    if kind == "specialist":
        exact(rule, ("kind", "skill", "policy"), kind)
        require(rule["skill"] in GUIDES, kind, "use a registered skill name")
        specialist(rule["skill"])["validate"](rule["policy"])
    elif kind == "derived-view":
        exact(rule, ("kind", "source", "cuts"), kind)
        source = rule["source"]
        specialist("reconcile-data")["validate"](source)
        specialist("verify-incremental-computation")["validate"](view_policy(rule))
        count, final = len(source["expected"]), rule["cuts"][-1]
        require(final == count or (source["allow_retries"] and 0 < count < final),
                "derived-view.cuts", "end at the inventory size plus only permitted retries")
    elif kind == "effects":
        exact(rule, ("kind", "actors", "links"), kind)
        mapping(rule["actors"], "actors")
        for actor, row in rule["actors"].items():
            exact(row, EFFECTS, actor)
            for key, values in row.items():
                unique(values, actor + "." + key)
        gate["array"](rule["links"], "links", 1024)
        seen = set()
        for link in rule["links"]:
            exact(link, ("provider", "consumer", "property", "value"), "link")
            for field, value in link.items():
                token(value, field)
            key = (link["provider"], link["consumer"], link["property"])
            require(key not in seen and key[0] != key[1], "links",
                    "declare each cross-actor property once with distinct provider and consumer")
            seen.add(key)
            require({link["provider"], link["consumer"]} <= rule["actors"].keys(), kind,
                    "assign the named provider and consumer before dispatch")
    elif kind == "controls":
        exact(rule, ("kind", "mutations", "alternatives", "min_cases", "oracle_sha256"), kind)
        mapping(rule["mutations"], "mutations")
        for value in rule["mutations"].values():
            token(value, "assertion")
        unique(rule["alternatives"], "alternatives")
        require(rule["alternatives"] and not set(rule["alternatives"]).intersection(rule["mutations"]),
                kind, "name separate allowed and defective variants")
        number(rule["min_cases"], "min_cases", 1)
        gate["check_digest"](rule["oracle_sha256"], "oracle")
    elif kind == "resources":
        exact(rule, ("kind", "limits", "required"), kind)
        mapping(rule["limits"], "limits")
        for resource, limit in rule["limits"].items():
            number(limit, resource, 1)
        mapping(rule["required"], "required")
        for name, resource in rule["required"].items():
            token(resource, name)
            require(resource in rule["limits"], name, "select a budgeted resource")
    elif kind == "throughput":
        exact(rule, ("kind", "workload_sha256", "min_per_second", "baseline_per_second",
                     "max_regression_bps", "offered", "max_failed"), kind)
        gate["check_digest"](rule["workload_sha256"], kind)
        for key in ("min_per_second", "baseline_per_second", "offered"):
            number(rule[key], key, 1)
        number(rule["max_failed"], "max_failed", 0, rule["offered"] - 1)
        number(rule["max_regression_bps"], "max_regression_bps", 0, 10000)
    elif kind == "implementation":
        exact(rule, ("kind", "proof", "entry", "target", "method", "build_sha256"), kind)
        gate["check_id"](rule["proof"], "proof")
        for key in ("entry", "target"):
            token(rule[key], key)
        require(rule["method"] in ("proved", "bounded", "tested"), kind, "specify the required correspondence method")
        gate["check_digest"](rule["build_sha256"], "build_sha256")
    elif kind == "provenance":
        exact(rule, ("kind", "builder", "recipe_sha256", "lock_sha256", "inventory_sha256"), kind)
        token(rule["builder"], "builder")
        for field in ("recipe_sha256", "lock_sha256", "inventory_sha256"):
            gate["check_digest"](rule[field], field)
    else:
        raise ValueError("choose a supported systems rule")


def effects(rule, facts):
    exact(facts, ("actors",), "effects")
    actors = facts["actors"]
    exact(actors, rule["actors"], "actors")
    for actor, row in actors.items():
        exact(row, (*EFFECTS, "provides", "needs"), actor)
        for key in EFFECTS:
            unique(row[key], actor + "." + key)
            require(set(row[key]) == set(rule["actors"][actor][key]), actor + "." + key,
                    "unreviewed effect change. Reconcile the observed inventory with the approved boundaries")
        for field in ("provides", "needs"):
            require(type(row[field]) is dict, actor, "map each property to its observed value")
            for name, value in row[field].items():
                token(name, actor)
                token(value, name)
    required = {(actor, name, value) for actor, row in actors.items() for name, value in row["needs"].items()}
    linked = set()
    for edge in rule["links"]:
        source, target = edge["provider"], edge["consumer"]
        key, value = edge["property"], edge["value"]
        require(actors[source]["provides"].get(key) == value == actors[target]["needs"].get(key),
                f"{source} -> {target} ({key})", f"restore {value!r} or recheck the changed consumer assumption")
        linked.add((target, key, value))
    require(linked == required, "needs", "map every new dependency to a protected joint check")
    return {"actors": len(actors), "links": len(rule["links"])}


def resources(rule, facts):
    exact(facts, ("events",), "resources")
    events = facts["events"]
    require(type(events) is list and 0 < len(events) <= 4096, "events", "supply the complete bounded resource trace")
    held, seen = {}, set()
    current = dict.fromkeys(rule["limits"], 0)
    peak = current.copy()
    for i, event in enumerate(events):
        where = f"events[{i}]"
        exact(event, ("op", "id", "amount"), where)
        name, amount = event["id"], event["amount"]
        token(name, where)
        number(amount, where, 1)
        require(name in rule["required"], where, "register each allocation with its resource")
        resource = rule["required"][name]
        if event["op"] == "acquire":
            require(name not in seen, where, "assign distinct IDs to overlapping or repeated acquisitions")
            seen.add(name)
            held[name] = amount
            current[resource] += amount
            peak[resource] = max(peak[resource], current[resource])
            require(current[resource] <= rule["limits"][resource], where,
                    f"{resource} reached {current[resource]}. Reduce overlap before admitting {name}")
        else:
            require(event["op"] == "release" and held.get(name) == amount, where,
                    "release the current reservation exactly once for the original amount")
            del held[name]
            current[resource] -= amount
    require(not held and seen == rule["required"].keys(), "events",
            "include every required allocation and close all reservations after the last use")
    return {"peaks": peak, "closed": len(seen)}


def throughput(rule, facts):
    exact(facts, ("workload_sha256", "correct", "failed", "timed_out", "rejected", "elapsed_ns"), "throughput")
    require(facts["workload_sha256"] == rule["workload_sha256"], "workload", "restore the declared workload")
    for field in ("correct", "failed", "timed_out", "rejected", "elapsed_ns"):
        number(facts[field], field, int(field == "elapsed_ns"))
    lost = facts["failed"] + facts["timed_out"] + facts["rejected"]
    require(facts["correct"] + lost == rule["offered"] and lost <= rule["max_failed"], "offered",
            "account for every offered operation and meet the loss budget")
    rate = facts["correct"] * 10**9
    elapsed = facts["elapsed_ns"]
    require(rate >= elapsed * rule["min_per_second"] and
            rate * 10000 >= elapsed * rule["baseline_per_second"] * (10000 - rule["max_regression_bps"]),
            "correct", "restore the absolute throughput floor and baseline regression limit")
    return {"correct": facts["correct"], "lost": lost, "per_second_floor": rate // elapsed}


def controls(gate, rule, facts):
    exact(facts, ("seed", "cases", "oracle_sha256", "baseline", "restored", "mutations", "alternatives"), "controls")
    number(facts["seed"], "seed")
    number(facts["cases"], "cases", rule["min_cases"])
    require(facts["oracle_sha256"] == rule["oracle_sha256"], "oracle", "rerun the pinned independent oracle")
    exact(facts["mutations"], rule["mutations"], "mutations")
    exact(facts["alternatives"], rule["alternatives"], "alternatives")
    for name, result in [("baseline", facts["baseline"]), ("restored", facts["restored"]),
                         *facts["alternatives"].items()]:
        require(result == "pass", name, "restore baseline and behavior-preserving controls before crediting detection")
    for name, result in facts["mutations"].items():
        exact(result, ("status", "assertion", "replay_sha256"), name)
        gate["check_digest"](result["replay_sha256"], name)
        require(result["status"] == "detected" and result["assertion"] == rule["mutations"][name],
                name, "replay the intended behavioral counterexample. A build failure or timeout cannot clear it")
    return {"cases": facts["cases"], "seed": facts["seed"], "detected": len(rule["mutations"])}


def evaluate(gate, rule, facts, plan, group):
    kind = rule["kind"]
    if kind == "specialist":
        return specialist(rule["skill"])["check"](rule["policy"], facts)
    if kind == "derived-view":
        # One capture prevents an inventory of feed A from clearing a rebuild on feed B.
        exact(facts, ("snapshot", "events", "views"), kind)
        feed = {"snapshot": facts["snapshot"], "events": facts["events"]}
        coverage = specialist("reconcile-data")["check"](rule["source"], feed)
        replay = specialist("verify-incremental-computation")["check"](view_policy(rule), facts)
        return {"coverage": coverage, "replay": replay}
    if kind == "controls":
        return controls(gate, rule, facts)
    checks = {"effects": effects, "resources": resources, "throughput": throughput}
    if kind in checks:
        return checks[kind](rule, facts)
    expected = {k: v for k, v in rule.items() if k != "kind"}
    expected.update(tree=plan["subject"]["tree"], artifact_sha256=plan["context"]["artifact_sha256"])
    if kind == "implementation":
        proof = group[rule["proof"]]["rule"]
        expected.update(theorem=proof["theorem"], statement_sha256=proof["statement_sha256"])
    elif kind == "provenance":
        expected.update(signature_verified=True, outstanding_advisories=[])
    else:
        raise ValueError("unknown release evidence")
    exact(facts, (*expected, "report_sha256"), kind)
    gate["check_digest"](facts["report_sha256"], "report_sha256")
    for field, value in expected.items():
        require(type(facts[field]) is type(value) and facts[field] == value, f"{kind}.{field}",
                "repeat the independent check on the selected tree, artifact and approved configuration")
    return facts

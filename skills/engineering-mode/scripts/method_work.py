"""Propose local work from an approved point-in-time view. This command cannot admit an answer."""

import argparse
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

import route
import engine_methods
from engine_io import Inputs, MIB, Refusal, decode, encode, exact, key, natural, pin, require
from engine_read import provider, SKILLS
from work_shape import Certificate, array, fill, flat, identifier, match, parse, signature

SCHEMA = "nyestack.method-work/1"
PROFILE = "observable units direction assumptions domain error"
MAX_OFFERS = 48


def unique(values, field, limit=64):
    values = array(values, limit, field)
    require(all(type(v) is str and v for v in values) and len(set(values)) == len(values),
            field, "Use separate nonempty identifiers without repetition.")
    return values


def profile(row, field):
    exact(row, PROFILE, field)
    for name in ("observable", "units", "assumptions", "domain"):
        pin(row[name], field + "." + name)
    require(row["direction"] in ("forward", "reverse", "exact"), field, "Specify a proved direction.")
    natural(row["error"], field + ".error")
    require(row["direction"] != "exact" or not row["error"], field, "An exact observation has zero error.")


def visible(entries, permit, field):
    """Skip inaccessible payloads before even reading their signatures or version identifiers."""
    known = set()
    for i, envelope in enumerate(array(entries, 128, field)):
        location = f"{field}[{i}]"
        exact(envelope, "reader body", location)
        pin(envelope["reader"], location + ".reader")
        if envelope["reader"] != permit:
            continue
        row = envelope["body"]
        require(type(row) is dict, location, "Supply a reviewed visible record.")
        pin(row.get("version"), location + ".version")
        require(row["version"] not in known, location, "Resolve duplicate versions in the approved view.")
        known.add(row["version"])
        yield location, row


def current_rows(snapshot, permit, sig):
    history, live = {}, {}
    for field, row in visible(snapshot["evidence"], permit, "evidence"):
        exact(row, "version state origin goal profile answer earlier", field)
        pin(row["answer"], field + ".answer")
        pin(row["origin"], field + ".origin")
        profile(row["profile"], field + ".profile")
        parse(sig, row["goal"], field + ".goal")
        for earlier in array(row["earlier"], 32, field + ".earlier"):
            pin(earlier, field + ".earlier")
            require(earlier in history, field, "Put every visible dependency strictly before its consumer.")
        require(row["state"] in ("usable", "withdrawn", "opposed", "unknown"), field,
                "Retain unavailable, disputed and withdrawn states explicitly.")
        version = row["version"]
        history[version] = row
        if row["state"] == "usable" and all(v in live for v in row["earlier"]):
            live[version] = row
    return history, live


def methods(snapshot, permit, sig):
    result = {}
    for field, row in visible(snapshot["methods"], permit, "methods"):
        names = "version record guide state conclusion ports profile cost"
        if "origin" in row:
            # A typed projection can bind the declaration sources in addition
            # to the digest of the exact independently reviewed record bytes.
            pin(row["origin"], field + ".origin")
            names += " origin"
        exact(row, names, field)
        require(row["state"] in ("usable", "withdrawn", "opposed", "unknown"), field, "Supply the method status.")
        require(type(row["guide"]) is str and row["guide"], field, "Name a guide from this installation.")
        pin(row["record"], field + ".record")
        profile(row["profile"], field + ".profile")
        natural(row["cost"], field + ".cost")
        variables = {}
        parse(sig, row["conclusion"], field + ".conclusion", variables=variables)
        for i, p in enumerate(array(row["ports"], 16, field + ".ports")):
            parse(sig, p, f"{field}.ports[{i}]", variables=variables)
        result[row["version"]] = (row, variables)
    return result


def choices(client, field):
    selected = {}
    for i, plan in enumerate(array(client["choices"], 16, field)):
        part = f"{field}[{i}]"
        exact(plan, "method pins arguments request", part)
        for name in ("method", "request"):
            pin(plan[name], part + "." + name)
        for value in array(plan["pins"], 16, part + ".pins"):
            if value is not None:
                pin(value, part + ".pins")
        require(plan["method"] not in selected, part, "Use one explicit plan per method for this client.")
        array(plan["arguments"], 32, part + ".arguments")
        selected[plan["method"]] = plan
    return selected


def charges(client, field):
    seen, spent = set(), 0
    for item in array(client["attempts"], 512, field):
        exact(item, "id cost outcome", field)
        pin(item["id"], field + ".id")
        require(item["id"] not in seen, field, "Reconcile a retry against the prior charge.")
        seen.add(item["id"])
        require(item["outcome"] in ("open", "failed", "held", "checked", "abandoned"), field,
                "Preserve the outcome and cost even when no answer survived.")
        natural(item["cost"], field + ".cost")
        spent += item["cost"]
    natural(spent, field + ".total")
    return spent


class Duties:
    """Run the ordinary route closure first. A suggestion can only add prerequisites."""

    def __init__(self, gate):
        exact(gate, "scope required facts task", "gate")
        pin(gate["scope"], "gate.scope")
        require(type(gate["task"]) is str and len(gate["task"]) <= 4096, "gate.task", "Supply the current task.")
        self.report = dict(required=unique(gate["required"], "gate.required", 215), scope=gate["scope"])
        self.facts = unique(gate["facts"], "gate.facts", 256)
        self.task = gate["task"]
        self.data, self.registry = route.REG["load"]()
        self.assets = {}
        self.cache = {}
        self.base = self.resolve(None)

    def resolve(self, extra):
        if extra in self.cache:
            return self.cache[extra]
        require(extra is None or extra in self.data["decisions"] or extra == "engineering-mode", "method.guide",
                "Use the same registered guide catalog as the controller.")
        names = ["engineering-mode", "verify-contracts", "formalize-mathematics"]
        if extra:
            names += [*self.base, extra]
        duties = route.resolve(self.data, self.task, self.facts, names, None, (), self.report)
        order = route.REG["ordered"](duties, self.data["before"])
        for name in order:
            if name in self.assets:
                continue
            d = route.details(self.data, name, SKILLS)
            active = d["capability"]
            require(active["ready_for_review"], "guide." + name,
                    "Restore the approved guide closure and tools. Run route.py show for the guide.")
            self.assets[name] = dict(guide=d["guide_sha256"], registration=active["actual_sha256"],
                                     tools=d["tools"])
        self.cache[extra] = order
        return order


def resolve(sig, method, variables, client, choice, field):
    env = {}
    if choice:
        for arg in choice["arguments"]:
            exact(arg, "variable value", field)
            n = identifier(arg["variable"], field)
            require(n in variables and n not in env, field, "Supply each declared argument at most once.")
            require(parse(sig, arg["value"], field) == variables[n], field, "Supply the declared argument sort.")
            env[n] = arg["value"]
    if not match(sig, method["conclusion"], client["goal"], env):
        return None, "shape-or-shared-witness"
    if set(env) != variables.keys():
        return None, "supply-arguments"
    return env, None


def application(method, variables, client, pick, inputs, spent):
    sig, live, duties, proof, scope, at = inputs
    stub = dict(method=method["version"])
    if method["state"] != "usable":
        return dict(stub, reason="method-" + method["state"])
    if method["profile"] != client["profile"]:
        return dict(stub, reason="different-receiver-contract")
    field = "choices." + method["version"]
    env, reason = resolve(sig, method, variables, client, pick, field)
    if reason:
        return dict(stub, reason=reason)
    required = duties.resolve(method["guide"])
    rows = {v: r["goal"] for v, r in live.items() if r["profile"] == client["profile"]}
    pins = pick["pins"] if pick else [None] * len(method["ports"])
    require(len(method["ports"]) == len(pins), field, "Supply one selection or null per ordered premise.")
    ports = []
    for i, (pattern, version) in enumerate(zip(method["ports"], pins)):
        question = fill(pattern, env)
        require(len(flat(question)) <= 128, field, "Split a large obligation into smaller typed goals.")
        parse(sig, question, field)
        valid = version is not None and rows.get(version) == question
        alternatives = [v for v, q in rows.items() if q == question and v != version]
        ports.append(dict(position=i, goal=question, selected=version, live=valid, alternatives=alternatives,
                          state="replay" if valid else "choose" if version is None else "reopen"))
    cost = method["cost"]
    within = spent + cost <= client["budget"] and at < client["deadline"]
    ready = within and all(p["live"] for p in ports)
    reason = ("deadline" if at >= client["deadline"] else "budget" if not within else
              "premises" if not ready else "specify-request" if not pick else "replay-required")
    result = dict(stub, scope=scope, ports=ports, at=at, reason=reason, cost=cost, spent=spent,
                  within=within, ready=ready, required=required, record=method["record"],
                  request=pick["request"] if pick else None,
                  arguments=[dict(variable=n, value=v) for n, v in sorted(env.items())])
    proof.offer(client, method, env, rows, pins, duties.base, required, result)
    return result


def projection(spec, snapshot, proof):
    exact(snapshot, "head acquisition epoch at gate clients evidence methods", "snapshot")
    for name in ("head", "acquisition"):
        pin(snapshot[name], "snapshot." + name)
    for name in ("epoch", "at"):
        natural(snapshot[name], "snapshot." + name)
    duties = Duties(snapshot["gate"])
    sig = signature(spec["signature"])
    permit = key([spec[k] for k in ("run", "consumer", "purpose", "theory")])
    history, live = current_rows(snapshot, permit, sig)
    library = methods(snapshot, permit, sig)
    scope = key([permit, spec["provider"], sig, *(snapshot[k] for k in ("head", "acquisition", "epoch", "gate"))])
    outputs, links, valid = {}, {}, {}
    clients = array(snapshot["clients"], 12, "clients")
    require(len(clients) * len(library) <= MAX_OFFERS, "clients", "Split this batch into at most 48 client-method pairs.")
    for i, client in enumerate(clients):
        field = f"clients[{i}]"
        exact(client, "external goal profile attempts choices deadline budget", field)
        external = client["external"]
        pin(external, field + ".external")
        require(external not in outputs, field, "Separate the external request IDs. Equal goals may have separate owners.")
        profile(client["profile"], field + ".profile")
        parse(sig, client["goal"], field + ".goal")
        for n in ("deadline", "budget"):
            natural(client[n], field + "." + n)
        spent = charges(client, field + ".attempts")
        selected = choices(client, field + ".choices")
        inputs = sig, live, duties, proof, scope, snapshot["at"]
        offers = []
        for version, (method, variables) in library.items():
            row = application(method, variables, client, selected.get(version), inputs, spent)
            offers.append(row)
            for p in row.get("ports", []):
                group = key([scope, client["profile"], p["goal"]])
                links.setdefault(group, []).append(dict(client=external, method=version, position=p["position"],
                                                        selected=p["selected"], live=p["live"]))
        offers += [dict(method=v, reason="no-current-offer") for v in selected if v not in library]
        offers.sort(key=lambda r: (r.get("reason") != "replay-required", not r.get("within"),
                                   sum(not p["live"] for p in r.get("ports", [])), r.get("cost", 0), r["method"]))
        outputs[external] = dict(goal=client["goal"], profile=client["profile"], spent=spent, budget=client["budget"],
                                 deadline=client["deadline"], attempts=key(client["attempts"]), offers=offers)
        valid[external] = client
    identities = {k: key({f: v for f, v in row.items() if f != "state"}) for k, row in history.items()}
    identities.update({"method." + k: key({f: v for f, v in row.items() if f != "state"})
                       for k, (row, _) in library.items()})
    return dict(scope=scope, registry=duties.registry, required=duties.base, assets=duties.assets,
                clients=outputs, links=links), valid, identities


def changes(previous, current, before, after):
    require(current["epoch"] > previous["epoch"] and current["at"] >= previous["at"], "previous",
            "Supply increasing cut epochs and monotonic planning times.")
    old, older, identities = before
    new, newer, now = after
    require(all(identities[k] == now[k] for k in identities.keys() & now.keys()), "version",
            "Give changed goals, records or provenance new version IDs.")
    require(older.keys() <= newer.keys(), "clients", "Keep the prior client and its costs in this comparison.")
    alerts = []
    for client, q in newer.items():
        if client not in older:
            alerts.append(dict(client=client, cause="new"))
            continue
        prior = older[client]
        require(prior["goal"] == q["goal"] and prior["profile"] == q["profile"], "clients.goal",
                "Give a changed observation, model, budget of error or units a fresh external question ID.")
        costs = prior["attempts"]
        require(q["attempts"][:len(costs)] == costs, "clients.attempts", "Restore the full cost prefix, including failures.")
        left, right = old["clients"][client], new["clients"][client]
        # Every change of cut requires another live replay even when answers agree.
        causes = ["new-cut"]
        if old["required"] != new["required"]:
            causes.append("requirements")
        if (left["spent"], left["deadline"], left["budget"]) != (right["spent"], right["deadline"], right["budget"]):
            causes.append("resources")
        earlier = {o["method"]: o for o in left["offers"]}
        later = {o["method"]: o for o in right["offers"]}
        for v in sorted(earlier.keys() | later.keys()):
            a, b = earlier.get(v, {}), later.get(v, {})
            if (a.get("reason"), a.get("ports"), a.get("request"), a.get("arguments")) != (
                    b.get("reason"), b.get("ports"), b.get("request"), b.get("arguments")):
                causes.append(dict(method=v, before=a.get("reason"), after=b.get("reason")))
        alerts.append(dict(client=client, cause=causes))
    return alerts


def prepare(spec):
    exact(spec, "schema provider run consumer purpose theory tools signature previous current", "plan")
    require(spec["schema"] == SCHEMA, "schema", "Use the supported version of the work view.")
    for field in ("provider", "run", "consumer", "purpose", "theory"):
        pin(spec[field], field)
    exact(spec["tools"], "lean leanchecker", "tools")
    proof = Certificate()
    before = projection(spec, spec["previous"], proof) if spec["previous"] is not None else None
    after = projection(spec, spec["current"], proof)
    alerts = changes(spec["previous"], spec["current"], before, after) if before else []
    return after[0], alerts, proof


def replay(spec, result, args, files):
    """Bind this exact request to object replay. Evidence IDs are still not arguments of a proof."""
    pin(args.method, "method")
    pin(args.external, "external")
    pin(args.record_pin, "record-pin")
    current = spec["current"]
    client = result["clients"].get(args.external)
    require(client is not None, "external", "Select a current client.")
    choice = next((o for o in client["offers"] if o["method"] == args.method), None)
    require(choice and choice["reason"] == "replay-required", "method",
            "Resolve the visible method, ordered ports, target, permission and remaining budget.")
    policy = decode(files.read(args.policy, MIB, "record-policy", args.record_pin), "record-policy")
    bindings = {k: spec[k] for k in ("provider", "consumer", "purpose", "run", "tools")}
    bindings.update(head=current["head"], epoch=current["epoch"], external=args.external,
                    input=choice["record"], request=choice["request"], engine=spec["theory"])
    for field, expected in bindings.items():
        require(policy.get(field) == expected, "record-policy." + field,
                "Select the independently approved record for this exact proposal.")
    request = SimpleNamespace(**vars(args))
    request.pin = args.record_pin
    receipt, _ = engine_methods.replay(request)
    require(receipt["remaining"] == len(choice["ports"]), "ports",
            "Describe every residual binder of the conditional answer, in order.")
    return dict(method=args.method, scope=result["scope"], client=args.external, receipt=receipt,
                rule="standalone conditional replay only", typed_arguments_applied=False)


def run(args):
    pin(args.pin, "pin")
    files = Inputs()
    spec = decode(files.read(args.view, MIB, "view", args.pin), "view")
    status = provider(SKILLS)
    require(status["state"] == "available" and status["provider"] == spec.get("provider"), "provider",
            "Restore the approved installation before comparing methods.")
    require(args.trusted_local, "execution", "Use --trusted-local only with reviewed local inputs and tools.")
    result, alerts, proof = prepare(spec)
    receipt = proof.check(args.lean, files, spec["tools"])
    flags = (args.method, args.external, args.record_pin, args.policy, args.record, args.request, args.reviewed)
    require(all(v is None for v in flags) or all(v is not None for v in flags), "replay",
            "Supply the method, external ID, record pin, policy, record, request and reviewed directory together.")
    selected = replay(spec, result, args, files) if args.method is not None else None
    files.recheck()
    require(provider(SKILLS) == status, "provider", "Repeat with the same receiver assets.")
    return dict(schema=SCHEMA, view=args.pin, wake=alerts, projection=result, verified=receipt,
                authority="none", state="proposals-only", replay=selected)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--view", required=True, type=Path)
    parser.add_argument("--pin", required=True)
    parser.add_argument("--lean", required=True, type=Path)
    parser.add_argument("--trusted-local", action="store_true")
    for flag in ("method", "external", "record-pin"):
        parser.add_argument("--" + flag)
    for flag in ("policy", "record", "request", "reviewed"):
        parser.add_argument("--" + flag, type=Path)
    try:
        data = encode(run(parser.parse_args()))
        require(len(data) <= 2 * MIB, "result", "Split the batch and reduce the visible alternatives.")
        print(data.decode())
        return 0
    except Refusal as exc:
        message = str(exc).replace("engine_read.py read", "method_work.py")
    except (ValueError, KeyError, OSError, TypeError, AttributeError, RecursionError):
        message = "view: Check the approved inputs and registered guides with route.py and rerun method_work.py."
    print("NYE-WORK-01 no offer. " + message, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

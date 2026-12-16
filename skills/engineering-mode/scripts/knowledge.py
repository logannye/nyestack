"""Admit, find and independently replay scoped evidence in a private, single-project controller."""

import json
from pathlib import Path
from runpy import run_path
import subprocess
import time

HERE = Path(__file__).resolve().parent
PARSER = run_path(str(HERE / "gate_arguments.py"))["GateParser"]
C = run_path(str(HERE / "knowledge_checks.py"))
S = C["S"]
need, fields, key = S["need"], S["fields"], S["key"]
digest, identity, sha = S["digest"], S["identity"], S["sha"]
parse, read, resolve, Ledger = S["parse"], S["read"], S["resolve"], S["Ledger"]


def pairs(values, load, where):
    result = {}
    for item in values:
        name, sep, raw = item.partition("=")
        need(sep and raw and key(name) not in result, where, "use a distinct ALIAS=VALUE for each input")
        result[name] = load(raw)
    return result


def pinned(path, expected):
    raw = read(path)
    need(sha(raw) == digest(expected), "input", "restore the pinned controller bytes")
    return parse(raw)


def now():
    return int(time.time())


class State:
    """Recompute eligibility from the authoritative log and bytes. Search never establishes a use."""

    def __init__(self, ledger, env=None):
        self.log, self.policy, self.env = ledger, ledger.policy, env or {}
        self.claims = C["validate"](self.policy)
        self.goals = self.policy["goals"]
        self.by_goal = {k: [] for k in self.goals}
        self.problems, self.replayed, self.tools = {}, {}, {}
        for ref, row in self.log.evidence.items():
            try:
                self.current(ref, row)
            except (ValueError, KeyError, OSError, TypeError) as exc:
                self.problems[ref] = str(exc)
            else:
                self.by_goal[row["goal"]].append(ref)
        for first, second in self.policy["conflicts"]:
            if self.by_goal[first] and self.by_goal[second]:
                for ref in self.by_goal[first] + self.by_goal[second]:
                    self.problems[ref] = f"Contradictory evidence for {first} and {second}. Resolve the conflict independently."
        # Evidence can only refer to earlier entries. One ordered pass propagates every hold.
        for ref, row in self.log.evidence.items():
            for dep in row["using"].values():
                if dep in self.problems:
                    self.problems.setdefault(ref, f"Premise {dep} is open. {self.problems[dep][:500]} Explain that premise and replay.")
                    break

    def checker(self, method):
        if method not in self.tools:
            self.tools[method] = C["tool"](method)
        return identity("checker", self.tools[method])

    def current(self, ref, row):
        name = row["goal"]
        need(self.claims.get(name) == row["claim"], name, "claim changed or retired. Match the current scope")
        route = self.goals[name]["routes"].get(row["route"])
        need(route and row["route_sha256"] == C["route_id"](route, self.policy),
             name, "route, premise, input or issuer changed. Replay under the current policy")
        need(row["checker"] == self.checker(row["method"]), ref, "checker or environment changed. Replay on this release")
        reasons = sorted(S["dependencies"](ref, row).intersection(self.log.revoked))
        need(not reasons, ref, f"withdrawn support {reasons}. Select an independent route")
        need(row["result"].get("expires", 2**63) > now(), ref, "observation expired. Repeat the current check")
        for fingerprint in row["files"].values():
            resolve(self.log.objects, fingerprint)
        if row["method"] in ("instances", "system", "specialist"):
            operation = C["operation_path"](row["method"], route["params"]["skill"])
            need(row["result"]["source_sha256"] == sha(read(operation)), ref,
                 "specialist changed. Check the new operation and replay")
        if row["method"] == "science":
            for check in row["result"]["result"]["local"]["checks"].values():
                checker = HERE.parents[1] / check["skill"] / "scripts/check.py"
                need(check["checker_sha256"] == sha(read(checker)), ref, "science checker changed. Repeat replay")
                if "model_sha256" in check:
                    family = run_path(str(HERE / "science.py"))["CYBERNETICS"]
                    model = "cybernetics.py" if check["skill"] in family else "interactions.py"
                    need(sha(read(HERE / model)) == check["model_sha256"], ref, "shared model changed. Repeat replay")
        if "origin" in row:
            run_path(str(HERE / "exchange.py"))["imported"](self.log, row["origin"], row)
        return route

    def eligible(self, goal):
        return [r for r in self.by_goal[goal] if r not in self.problems]

    def describe(self, ref):
        need(ref in self.log.evidence, ref, "unknown evidence. Find it in this project or restore the original bytes")
        row = self.log.evidence[ref]
        old = self.log.policies[row["policy"]]["goals"][row["goal"]]["claim"]
        transfer = row.get("origin", {}).get("permit")
        uses = [transfer["purpose"]] if transfer else C["TYPES"][old["kind"]]
        constraints = {k: transfer[k] for k in ("target", "license", "attribution", "expires", "issuer")} if transfer else {}
        return {**({"transfer": constraints} if transfer else {}), "evidence": ref, "goal": row["goal"], "claim": row["claim"], "spec": old,
                "route": row["route"], "using": row["using"], "method": row["method"],
                "origin": row["task"], "issuer": row["issuer"], "files": row["files"], "checker": row["checker"],
                "status": "open" if ref in self.problems else "available-for-replay",
                "unresolved": [self.problems[ref]] if ref in self.problems else [],
                "allowed_uses": uses if ref not in self.problems else []}

    def find(self, text="", goal=None, kind=None, discipline=None, units=None, claim=None):
        if claim is not None:
            digest(claim, "claim")
        if goal is not None:
            need(goal in self.goals, "goal", "request a registered project goal")
            need(not claim or self.claims[goal] == claim, "goal", "query one exact goal and claim")
        hits = []
        for ref, row in self.log.evidence.items():
            if "origin" in row and ref in self.problems:
                continue
            item = self.describe(ref)
            spec = item["spec"]
            if text.casefold() not in " ".join([row["goal"], spec["statement"], spec["scope"], *spec["variables"]]).casefold():
                continue
            if (kind and spec["kind"] != kind) or (discipline and spec["discipline"] != discipline):
                continue
            expected = claim or self.claims.get(goal)
            if units and units != spec["units"]:
                item["match"] = "translation-required"
            elif expected and expected != item["claim"]:
                item["match"] = "incompatible"
            else:
                item["match"] = "exact" if expected else "candidate"
            hits.append(item)
        return hits

    def replay(self, ref):
        if ref in self.replayed:
            return self.replayed[ref]
        item = self.describe(ref)
        need(ref not in self.problems, ref, str(item["unresolved"]))
        row = self.log.evidence[ref]
        route = self.current(ref, row)
        files = {k: resolve(self.log.objects, h) for k, h in row["files"].items()}
        providers = {k: self.replay(value) for k, value in row["using"].items()}
        result, imports = C["evaluate"](self.policy, item["spec"], route, files, providers, self.env, now())
        need(S["encode"](result) == S["encode"](row["result"]), ref, "replay changed. Preserve and investigate both observations")
        record = {"row": row, "files": files, "imports": imports}
        self.replayed[ref] = record
        return record

    def admit(self, goal, route, task, run, files, selected, origin=None):
        spec = self.goals.get(goal)
        need(spec and route in spec["routes"], goal, "use an enrolled goal and independently reviewed route")
        rule = spec["routes"][route]
        need(run not in self.log.runs, run, "run already observed. Inspect history before trying a new attempt")
        need(0 < len(files) <= 64 and sum(map(len, files.values())) <= S["MAX_TOTAL"], "input", "split the evidence set")
        need(selected.keys() <= rule["needs"].keys(), route, "use only the declared premises")
        providers, using = {}, {}
        for name, edge in sorted(rule["needs"].items()):
            candidates = [selected[name]] if name in selected else self.eligible(name)
            if name not in selected:
                candidates = [r for r in candidates if "origin" not in self.log.evidence[r]]
            if candidates and rule["method"] == "lean" and name not in selected:
                # Multiple proofs can establish one premise. Resolve the revision actually imported by this target.
                target = parse(files["target"])
                pinned_source = target["imports"][edge["module"]]["sha256"]
                candidates = [r for r in candidates if self.log.evidence[r]["files"].get("source") == pinned_source]
            need(candidates, name, f"missing verified prerequisite {edge['claim_sha256']}. Resolve this premise first")
            ref = candidates[0]
            need(ref in self.eligible(name), ref, f"match the available proof for {name}")
            need("origin" not in self.log.evidence[ref], ref, "obtain consent for derivation from a separate project")
            providers[name] = self.replay(ref)
            using[name] = ref
        method = rule["method"]
        result, _ = C["evaluate"](self.policy, spec["claim"], rule, files, providers, self.env, now())
        row = {"version": 1, "policy": self.log.policy_id, "goal": goal, "claim": self.claims[goal],
               "route": route, "route_sha256": C["route_id"](rule, self.policy), "using": using,
               "method": method, "issuer": rule["issuer"], "task": key(task), "run": key(run), "time": now(),
               "inputs": rule["pins"], "files": {k: sha(v) for k, v in files.items()}, "result": result,
               "checker": self.checker(method), "environment": self.tools[method]}
        tag = "evidence"
        if origin is not None:
            tag = "import"
            row.update(version=2, origin=origin)
            run_path(str(HERE / "exchange.py"))["imported"](self.log, origin, row)
        ref = identity(tag, row)
        need(not S["dependencies"](ref, row).intersection(self.log.revoked), goal,
             "this route uses withdrawn evidence. Collect fresh independent support")
        for raw in files.values():
            S["put"](self.log.objects, raw)

        def validate():
            for source in self.replayed:
                self.current(source, self.log.evidence[source])
            self.current(ref, row)

        ref = self.log.append(tag, row, validate)
        fresh = State(self.log)
        return {**fresh.describe(ref), "result": result}

    def use(self, request, expected=None, precommit=None):
        fields(request, "version request task goal claim purpose target stage generation plan_sha256 policy", "use")
        goal = request["goal"]
        need(type(request["version"]) is int and request["version"] == 1 and request["policy"] == self.log.policy_id,
             "use", "refresh the policy and submit a current version 1 use")
        for field in ("request", "task", "goal", "purpose", "stage"):
            key(request[field], field)
        S["short"](request["target"], "target")
        S["integer"](request["generation"], "generation")
        digest(request["plan_sha256"], "plan")
        need(goal in self.goals and self.claims[goal] == request["claim"], goal, "match the consumer's exact claim")
        spec = self.goals[goal]["claim"]
        need(request["purpose"] in C["TYPES"][spec["kind"]], "NYE-USE-01",
             f"{spec['kind']} supports only {C['TYPES'][spec['kind']]}. Obtain the missing kind of evidence")
        need(request["request"] not in self.log.requests, "request", "already recorded. Inspect history to recover the decision")
        for previous in self.log.uses.values():
            if (previous["target"], previous["stage"]) == (request["target"], request["stage"]):
                need(previous["generation"] < request["generation"] or
                     (previous["generation"] == request["generation"] and previous["plan_sha256"] == request["plan_sha256"]),
                     "plan", "retired generation or competing plan. Refresh the active assignment")
        options = [expected] if expected else self.eligible(goal)
        need(options, goal, "no current sufficient route. Use find and explain to identify open premises")
        ref = options[0]
        need(ref in self.eligible(goal), ref, "unavailable or incompatible evidence. Select another verified route")
        source = self.log.evidence[ref]
        params = self.goals[goal]["routes"][source["route"]]["params"]
        if "origin" in source:
            run_path(str(HERE / "exchange.py"))["purpose"](source, request["purpose"], request["target"])
        if source["method"] == "study":
            need(request["target"] == params["audience"], goal, "retain the approved diagnostic audience")
        if source["method"] == "review":
            need(request["target"] == params["purpose"], goal, "retain the signed review purpose")
        self.replay(ref)
        support, pending = set(), [ref]
        while pending:
            item = pending.pop()
            if item not in support:
                support.add(item)
                pending.extend(self.log.evidence[item]["using"].values())
        row = {**request, "evidence": ref, "support": sorted(support), "decided_at": now(),
               "assumptions": spec["assumptions"], "scope": spec["scope"], "decision": "allow-for-stated-purpose",
               "statement": spec["statement"], "kind": spec["kind"], "method": source["method"],
               "strength": source["result"]["strength"], "restrictions": {
                   k: source["result"][k] for k in ("limits", "unresolved", "wording", "expires", "review", "audience",
                             "outcome", "properties", "axioms", "source_sha256")
                   if k in source["result"]},
               "premises": {r: self.describe(r)["spec"] for r in sorted(support - {ref})}}

        if "origin" in source:
            row["transfer"] = self.describe(ref)["transfer"]

        def validate():
            for source in row["support"]:
                self.current(source, self.log.evidence[source])
            if precommit:
                precommit()

        use = self.log.append("use", row, validate)
        return {"use": use, "record": row, "unresolved": row["restrictions"].get("unresolved", [])}

    def history(self):
        records = []
        for name, row in self.log.uses.items():
            reasons = {r: self.problems[r] for r in row["support"] if r in self.problems}
            changed = row["policy"] != self.log.policy_id
            later = any((a["target"], a["stage"]) == (row["target"], row["stage"])
                        and a["generation"] > row["generation"] for a in self.log.uses.values())
            records.append({"id": name, "record": row, "historical_only": True, "open_support": reasons,
                            "new_policy": changed, "superseded": later})
        return records


def command(args):
    op = args.command
    if op == "restore":
        ledger = S["restore"](args.store, args.snapshot, args.expect_manifest, args.expect_tip)
    else:
        initial = None
        if op in ("init", "configure"):
            policy = pinned(args.policy, args.expect_policy)
            C["validate"](policy)
            if op == "init":
                initial = S["record"]("policy", policy)
        ledger = Ledger(args.store, initial)
    if hasattr(args, "expect"):
        need(ledger.token == digest(args.expect), "tip", "stale controller token. Reconcile status and history")
    if op == "configure":
        need(policy["project"] == ledger.policy["project"], "project", "keep a distinct store per project")
        ledger.append("policy", policy)
    state = State(ledger, vars(args))
    report = {}
    if op in ("init", "configure", "restore", "status"):
        report = {"authority": ledger.authority, "claims": state.claims, "evidence": len(ledger.evidence), "open": state.problems,
                  "decisions": len(ledger.uses), "withdrawals": ledger.revoked}
    elif op == "admit":
        files = pairs(args.file, read, "file")
        saved = pairs(args.blob, lambda value: resolve(ledger.objects, value), "blob")
        need(not saved.keys() & files.keys(), "files", "remove the repeated input")
        report = state.admit(args.goal, args.route, args.task, args.run, {**files, **saved},
                             pairs(args.using, digest, "using"))
    elif op == "find":
        report = {"matches": state.find(args.text, args.goal, args.kind, args.discipline, args.units, args.claim)}
    elif op in ("explain", "replay"):
        need(not ("origin" in ledger.evidence.get(args.evidence, {}) and args.evidence in state.problems),
             "transfer", "restore active consent and replay before accessing this imported observation")
        report = state.describe(args.evidence)
        report["observation"] = ledger.evidence[args.evidence]
        if op == "replay":
            state.replay(args.evidence)
            report.update(status="replayed", checked=sorted(state.replayed))
    elif op == "use":
        request = pinned(args.request, args.expect_request)

        def unchanged():
            need(pinned(args.request, args.expect_request) == request, "use", "replan on the changed request")

        report = state.use(request, args.evidence, unchanged)
    elif op == "history":
        report = {"decisions": state.history()}
    elif op in ("impact", "withdraw"):
        need(args.selector in ledger.reverse, "selector", "select a previously recorded dependency")
        report = ledger.impact(args.selector)
        if op == "withdraw":
            need(args.selector not in ledger.revoked, "selector", "already withdrawn. Inspect affected decisions")
            report["withdrawal"] = ledger.append("withdraw", {"selector": args.selector,
                                                         "reason": S["short"](args.reason, "reason"), "time": now()})
            after = State(ledger)
            report["alternatives"] = {n: after.eligible(n) for n in report["goals"] if n in after.goals}
    elif op == "backup":
        report = ledger.backup(args.directory)
    return {"version": 1, "project": ledger.policy["project"], "policy": ledger.policy_id, "token": ledger.token, **report}


def main():
    parser = PARSER(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    for op in ("init", "configure", "status", "admit", "find", "explain", "replay", "use", "history",
               "impact", "withdraw", "backup", "restore"):
        p = sub.add_parser(op, allow_abbrev=False)
        p.add_argument("--store", type=Path, required=True)
        if op in ("admit", "use", "withdraw", "configure", "backup"):
            p.add_argument("--expect", required=True, help="current authoritative history token")
        if op in ("init", "configure"):
            p.add_argument("--policy", type=Path, required=True)
            p.add_argument("--expect-policy", required=True, help="independently pinned SHA-256 of the policy bytes")
        if op in ("admit", "use", "replay"):
            p.add_argument("--lean", type=Path)
            p.add_argument("--jar", type=Path)
            mode = p.add_mutually_exclusive_group()
            mode.add_argument("--isolated", action="store_true")
            mode.add_argument("--trusted-local", action="store_true")
        if op == "admit":
            for name in ("goal", "route", "task", "run"):
                p.add_argument("--" + name, required=True)
            for name in ("file", "blob", "using"):
                p.add_argument("--" + name, action="append", default=[], metavar="ALIAS=VALUE")
        if op == "find":
            p.add_argument("--text", default="")
            for name in ("goal", "kind", "discipline", "units", "claim"):
                p.add_argument("--" + name)
        if op in ("replay", "explain", "use"):
            p.add_argument("--evidence", required=op != "use")
        if op == "use":
            p.add_argument("--request", type=Path, required=True)
            p.add_argument("--expect-request", required=True)
        if op in ("impact", "withdraw"):
            p.add_argument("--selector", required=True, help="evidence, claim, artifact, issuer, input, policy, checker or route followed by a colon and its ID")
        if op == "withdraw":
            p.add_argument("--reason", required=True)
        if op == "backup":
            p.add_argument("--directory", type=Path, required=True)
        if op == "restore":
            p.add_argument("--snapshot", type=Path, required=True)
            p.add_argument("--expect-manifest", required=True)
            p.add_argument("--expect-tip", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(command(args), sort_keys=True, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, RecursionError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"NYE-USE-01 {args.command} held at {args.store}. {exc}. "
                       "Inspect the project policy, status and exact inputs before retrying.\n")


if __name__ == "__main__":
    main()

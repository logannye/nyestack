"""Paired terminal questions with earned memory and matched interventions.

Only a trusted controller may call execute. It must launch each solver in a
fresh environment with exactly its view. The reader owns cold receiving checks,
failure logs, current permissions, dependency extraction and complete metering.
Python callbacks and content hashes alone cannot establish those conditions.
The JSON interface only freezes plans and audits untrusted transcripts.
"""

from copy import deepcopy
import json
from math import isqrt
import re

from engine_io import encode, key

SCHEMA = "nyestack.discovery.study/1"
ARMS = ("direct", "static", "one-generation", "growing")
PINS = ("solver", "model", "fallback", "environment", "imports", "tariff", "receiver",
        "verifier", "reader", "custodian", "selection", "split", "pilot", "power",
        "isolation", "negative_controls", "interventions")
COSTS = ("setup", "library", "model_tokens", "model_calls", "search", "heartbeats",
         "elapsed", "parallel", "failures", "memory", "communication", "verification",
         "readback", "correction", "recovery")
CLOSED = ("accepted", "refuted")
OPEN = ("failed", "timeout", "located", "applied", "conditional")
BRANCHES = ("hold", "drop", "control")


def example():
    """Disclosed questions. The independent answer material remains out of band."""
    questions = [
        "Given naturals x, y and z with x ≤ y and y ≤ z, establish x ≤ z.",
        "Given nested sets U ⊆ V ⊆ W, show every member of U belongs to W.",
        "Two policies only discard requests. Show the composed policy never adds a request.",
    ]
    tasks = [
        dict(question=q, target=key(["goal", i]), reference=key(["sealed", i]),
             field=key(["field", i]), controls=[key(["decoy", i, j]) for j in range(4)] if i < 2 else [])
        for i, q in enumerate(questions)
    ]
    unit = dict(family=key("family"), dependency=key("dependency"), template=key("template"),
                author=key("author"), tasks=tasks)
    plan = dict(schema=SCHEMA, exposure="development", budget=1000, seed=17,
                pins={k: key(k) for k in PINS}, catalog=[key("frozen library entry")], units=[unit])
    return dict(op="plan", plan=plan)


def _check(ok, at, repair):
    if not ok:
        raise ValueError(f"{at}: NYE-STUDY-02 inconsistent evidence. Comparison withheld. "
                         f"{repair} Recheck discovery study on the frozen inputs.")


def _fields(obj, names, at):
    _check(type(obj) is dict and set(obj) == set(names.split()), at, f"Supply exactly {names}.")


def _integer(value, at, minimum=0):
    _check(type(value) is int and minimum <= value < 2**63, at, f"Use an integer in [{minimum}, 2^63).")


def _pin(value, at):
    _check(type(value) is str and re.fullmatch("[0-9a-f]{64}", value), at, "Restore the SHA-256 digest.")


def _rows(values, at, low, high):
    _check(type(values) is list and low <= len(values) <= high, at, f"Provide {low} to {high} entries.")
    return values


def _pins(values, at, low=0, high=256):
    for i, value in enumerate(_rows(values, at, low, high)):
        _pin(value, f"{at}[{i}]")
    _check(len(values) == len(set(values)), at, "Remove duplicate identities.")
    return set(values)


def _validate(plan):
    _fields(plan, "schema exposure budget seed pins catalog units", "plan")
    _check(plan["schema"] == SCHEMA and plan["exposure"] in ("development", "prospective"),
           "plan.schema", "Select a supported study version and exposure.")
    _integer(plan["budget"], "plan.budget", 1)
    _integer(plan["seed"], "plan.seed")
    _fields(plan["pins"], " ".join(PINS), "plan.pins")
    identities = list(plan["pins"].values())
    identities.extend(_rows(plan["catalog"], "plan.catalog", 1, 2048))
    questions, domains = set(), set()
    for i, unit in enumerate(_rows(plan["units"], "plan.units", 1, 512)):
        at = f"plan.units[{i}]"
        _fields(unit, "family dependency template author tasks", at)
        identities.extend(unit[k] for k in ("family", "dependency", "template", "author"))
        fields = set()
        tasks = _rows(unit["tasks"], at + ".tasks", 3, 8)
        for j, task in enumerate(tasks):
            here = f"{at}.tasks[{j}]"
            _fields(task, "question target reference field controls", here)
            question = task["question"]
            _check(type(question) is str and 0 < len(question) <= 65536 and question.strip()
                   and not re.search(r"[0-9a-fA-F]{64}|[\x00\ud800-\udfff]", question)
                   and question.strip() not in questions, here + ".question",
                   "Provide a distinct question-only prompt without record IDs or invalid Unicode.")
            questions.add(question.strip())
            _pin(task["field"], here + ".field")
            fields.add(task["field"])
            identities.extend([task["target"], task["reference"]])
            terminal = j == len(tasks) - 1
            identities.extend(_rows(task["controls"], here + ".controls", 0 if terminal else 1,
                                    0 if terminal else 16))
        _check(len(fields) >= 3, at + ".tasks", "Enroll at least three distinct receiving domains.")
        domains.update(fields)
    identities.extend(sorted(domains))
    protected = _pins(identities, "plan.identities", 1, 100000)
    protected.add(key(plan))
    for unit in plan["units"]:
        protected.add(key(unit))
        for task in unit["tasks"]:
            protected.update((key(task), key(task["question"])))
    return protected


def _order(items, seed):
    return sorted(items, key=lambda item: key([seed, item]))


def _schedule(plan):
    for i, unit in enumerate(plan["units"]):
        yield i, unit, _order(ARMS, [plan["seed"], i])


def _policy(plan):
    return dict(schema=SCHEMA, plan=key(plan), exposure=plan["exposure"], grants_reuse=False,
                authority="none", unit="one terminal per independent family", arm_budget=plan["budget"],
                costs=list(COSTS), arms=[arms for _, _, arms in _schedule(plan)],
                horizon=[len(u["tasks"]) for u in plan["units"]], looks=1,
                interventions=list(BRANCHES))


def observation(ticket, view, submission, *, status, costs, receipt, used=(), hints=(), products=(),
                withdrawn=(), regenerated=(), failures=(), receiving_use=None):
    """Package one reader result. The first product is a proof, the rest are clues.

    Report every read clue, including methods, indexes and cached traces.
    Withdrawal names prior receipts. Regeneration names rediscovered products.
    Failure artifacts never become memory. Prices are disjoint frozen tariff
    charges, including any restart and the independent verifier. receiving_use
    identifies an actual project decision, distinct from a typed test.
    """
    return dict(ticket=key(ticket), view=key(view), submission=key(submission), receipt=receipt,
                costs=costs, status=status, used=list(used), hints=list(hints), products=list(products),
                withdrawn=list(withdrawn), regenerated=list(regenerated), receiving_use=receiving_use,
                failures=list(failures) or ([key(submission)] if status in ("failed", "timeout") else []))


def _live(rows, removed=()):
    """Rebuild support from the full correction history, including discovery edges."""
    inactive = set(removed)
    withdrawn = {r for row in rows for r in row["withdrawn"]}
    live = set()
    for j, row in enumerate(rows):
        parents = set(row["used"] + row["hints"]) - set(row["regenerated"])
        if row["receipt"] in withdrawn or inactive.intersection(parents | set(row["products"])):
            inactive.update(row["products"])
        elif row["status"] in CLOSED:
            live.add(j)
    return live, inactive


def _materials(rows, tasks):
    proofs, matched = {}, {}
    live, _ = _live(rows)
    for i in sorted(live):
        products = rows[i]["products"]
        proofs[products[0]] = i
        matched.update(zip(products, tasks[i]["controls"]))
    return proofs, matched


def _check_record(row, ticket, view, prior, proof_ids, removed, forbidden, at):
    _fields(row, "ticket view submission receipt costs status used hints products withdrawn regenerated failures "
                 "receiving_use", at)
    for name in ("receipt", "submission"):
        _pin(row[name], at + "." + name)
    _check(row["ticket"] == key(ticket) and row["view"] == key(view), at + ".ticket",
           "Recover the unique observation for this frozen task, branch, exposure and budget.")
    status = row["status"]
    _check(status in CLOSED + OPEN, at + ".status", "Record a supported receiving outcome or failure.")
    used = _rows(row["used"], at + ".used", 0, 256)
    for i, item in enumerate(used):
        _pin(item, f"{at}.used[{i}]")
    for name in ("hints", "withdrawn", "regenerated", "failures", "products"):
        _pins(row[name], at + "." + name)
    products = set(row["products"])
    artifacts = products | set(row["failures"])
    _check(row["receipt"] not in forbidden and row["receipt"] not in artifacts
           and artifacts.isdisjoint(forbidden), at + ".receipt",
           "Separate receipts, failures and products from each other and from protected study identities.")
    earlier = {p for r in prior for p in r["products"] + r["failures"]}
    _check(bool(products) == (status in CLOSED) and products.isdisjoint(earlier), at + ".products",
           "Issue fresh receiving proof and clue identities only for a closed result.")
    _check(products.isdisjoint(row["failures"]), at + ".failures",
           "Keep rejected artifacts outside the receiving products.")
    if row["receiving_use"] is not None:
        _pin(row["receiving_use"], at + ".receiving_use")
        _check(status in CLOSED, at + ".receiving_use", "Obtain a closed receiving result before project use.")
    visible = set(view["memory"] + view["catalog"])
    recovered = set(row["regenerated"])
    _check(recovered <= removed and set(row["hints"]) <= visible | recovered, at + ".hints",
           "Read only surviving material or separately paid rediscoveries.")
    _check(set(used) <= ((proof_ids | set(view["catalog"])) & (visible | recovered)), at + ".used",
           "Supply the visible proof parents. A clue cannot discharge a premise.")
    live, _ = _live(prior)
    current = {row["receipt"]} if status in CLOSED else set()
    _check(set(row["withdrawn"]) <= {prior[i]["receipt"] for i in live} | current,
           at + ".withdrawn", "Bind a correction to an active earlier receipt or this result.")
    costs = row["costs"]
    _fields(costs, " ".join(COSTS), at + ".costs")
    for name in COSTS:
        _integer(costs[name], at + ".costs." + name)
    _check(costs["search"] and costs["readback"] and (prior or costs["setup"]), at + ".costs",
           "Charge setup, every search and its independent readback.")
    _check(prior or not view["catalog"] or costs["library"], at + ".costs.library",
           "Charge creation and indexing of the retrieval library.")
    _check(not view["memory"] or costs["memory"], at + ".costs.memory",
           "Include the charge for accessing memory.")
    _check(status not in CLOSED or costs["verification"], at + ".costs.verification",
           "Charge independent receiving verification before closing.")
    _check(status not in ("failed", "timeout") or row["failures"], at + ".failures",
           "Bind the rejected submission or its failure record.")
    _check(not row["failures"] or costs["failures"],
           at + ".costs.failures", "Charge every failed attempt including timeout.")
    _check(not row["withdrawn"] or costs["correction"], at + ".costs.correction",
           "Retain the correction charge alongside the original work.")
    _check(not recovered or costs["recovery"], at + ".costs.recovery",
           "Charge discovery and reconstruction of removed material.")


def _submission(value, at):
    _check(type(value) is dict, at, "Supply a JSON object for the independent reader.")
    try:
        data = encode(value)
    except (TypeError, ValueError, RecursionError) as error:
        raise ValueError(f"{at}: invalid submission. Scoring withheld. Restore JSON and recheck.") from error
    _check(len(data) <= 1048576 and json.loads(data) == value, at, "Use a bounded JSON submission.")
    return deepcopy(value)


class _Study:
    def __init__(self, plan, forbidden, solve=None, read=None, events=None):
        self.plan = plan
        self.digest = key(plan)
        self.forbidden = forbidden
        self.solve = solve
        self.read = read
        self.source = events
        self.records = []
        self.receipts = set()
        self.decisions = set()
        self.evidence = set(forbidden)
        self.artifacts = set()
        self.exposures = []

    def _project_use(self, row, ticket, at):
        """Separate project decisions across every arm and both directions in time."""
        artifacts = {*ticket.values(), row["ticket"], row["submission"], row["receipt"],
                     *row["products"], *row["failures"]}
        _check(self.decisions.isdisjoint(artifacts), at + ".receiving_use",
               "Replace evidence that aliases an earlier project decision.")
        self.evidence.update(artifacts)
        decision = row["receiving_use"]
        if decision is not None:
            _check(decision not in self.decisions and decision not in self.evidence, at + ".receiving_use",
                   "Supply a fresh project decision distinct from all plan, evidence and submission identities.")
            self.decisions.add(decision)

    def _observe(self, ticket, view, at):
        if self.source is not None:
            pos = len(self.records)
            _check(pos < len(self.source), at, "Restore missing attempts, including failed controls.")
            return self.source[pos]
        submission = _submission(self.solve(deepcopy(view)), at + ".submission")
        row = self.read(deepcopy(ticket), deepcopy(view), deepcopy(submission))
        _check(type(row) is dict and row.get("submission") == key(submission), at + ".submission",
               "Bind independent readback to the exact solver submission.")
        return deepcopy(row)

    def _attempt(self, i, tasks, arm, prior, branch="main", donor=None, removed=()):
        j = len(prior)
        task = tasks[j]
        budget = self.plan["budget"] - _paid(prior)
        proofs, matched = _materials(prior, tasks)
        transfer = arm == "growing" or (arm == "one-generation" and j == len(tasks) - 1)
        visible = (set(matched) | set(matched.values())) - set(removed) if transfer else set()
        seed = self.plan["seed"]
        view = dict(question=task["question"], catalog=[] if arm == "direct" else self.plan["catalog"],
                    memory=_order(visible, seed), budget=budget, seed=seed)
        checkpoint = key(prior)
        ticket = dict(plan=self.digest, checkpoint=checkpoint, target=task["target"], reference=task["reference"],
                      nonce=key([self.digest, i, j, arm, branch, donor]), view=key(view))
        at = f"transcript.events[{len(self.records)}]"
        row = self._observe(ticket, view, at)
        _check_record(row, ticket, view, prior, set(proofs), set(removed), self.forbidden, at)
        self._project_use(row, ticket, at)
        artifacts = set(row["products"] + row["failures"])
        _check(row["receipt"] not in self.receipts and row["receipt"] not in self.artifacts
               and artifacts.isdisjoint(self.receipts), at + ".receipt",
               "Obtain a fresh independent receipt distinct from all prior products and failures.")
        self.artifacts.update(artifacts)
        _check(branch == "main" or row["costs"]["recovery"], at + ".costs.recovery",
               "Charge each fresh fork, including the unchanged control.")
        if arm in ("growing", "one-generation") and j < len(tasks) - 1 and row["products"]:
            _check(row["costs"]["memory"], at + ".costs.memory", "Charge maintenance of earned products.")
        _check(j == len(tasks) - 1 or len(row["products"]) <= len(task["controls"]),
               at + ".products", "Preallocate one matched irrelevant control per earned product.")
        self.receipts.add(row["receipt"])
        self.records.append(row)
        self.exposures.append(dict(unit=i, arm=arm, stage=j, branch=branch, donor=donor,
                                   memory=view["memory"], catalog=key(view["catalog"]), budget=budget,
                                   checkpoint=checkpoint, view=key(view)))
        return row

    def _cut(self, i, tasks, history, donor):
        prior = history[:-1]
        _, matched = _materials(prior, tasks)
        root = prior[donor]["products"][0]
        _, touched = _live(prior, [root])
        drop = set(matched).intersection(touched)
        unrelated = {matched[x] for x in drop}
        _, controls = _live(prior, unrelated)
        control = (set(matched) | set(matched.values())).intersection(controls)
        matched_control = control == unrelated and len(control) == len(drop)
        removals = {"hold": set(), "drop": drop, "control": control}
        branches = {}
        for label in _order(BRANCHES, [self.plan["seed"], i, donor]):
            removed = removals[label]
            row = self._attempt(i, tasks, "growing", prior, label, donor, removed)
            result = _outcome(prior + [row], tasks, self.plan["budget"], removed)
            branches[label] = dict(result, removed=sorted(removed), regenerated=row["regenerated"])
        eligible = all(not v["overrun"] for v in branches.values())
        return dict(parent=donor, checkpoint=key(prior), sunk=_paid(prior),
                    matched=matched_control, eligible=eligible, branches=branches)

    def unit(self, i, unit, order):
        start = len(self.records)
        tasks = unit["tasks"]
        results = {}
        for arm in order:
            rows = []
            while len(rows) < len(tasks) and _paid(rows) < self.plan["budget"]:
                rows.append(self._attempt(i, tasks, arm, rows))
            results[arm] = _outcome(rows, tasks, self.plan["budget"])
            if arm == "growing":
                history = rows
        growing = results["growing"]
        cuts = []
        if growing["accepted"] and growing["multigeneration"]:
            for parent in growing["parents"]:
                cuts.append(self._cut(i, tasks, history, parent))
        # Even a later fork can reveal that a purported control was informative.
        clues = {h for row in self.records[start:] for h in row["hints"] + row["regenerated"]}
        for cut in cuts:
            hold, lost, sham = [cut["branches"][k] for k in BRANCHES]
            cut["control_conflicts"] = sorted(clues.intersection(sham["removed"]))
            cut["matched"] = cut["matched"] and not cut["control_conflicts"]
            retained = all(v["accepted"] and v["multigeneration"] and v["parents"] == growing["parents"]
                           for v in (hold, sham))
            cut["loss"] = (cut["eligible"] and cut["matched"] and retained
                           and not lost["accepted"] and not lost["regenerated"])
        win = growing["accepted"] and all(not results[arm]["accepted"] for arm in ARMS[:-1])
        eligible = all(cut["eligible"] for cut in cuts) and not any(r["overrun"] for r in results.values())
        credit = eligible and win and bool(cuts) and all(cut["loss"] for cut in cuts)
        return dict(arms=results, cuts=cuts, eligible=eligible, unique_win=win, dependent_win=credit)


def _paid(rows):
    return sum(sum(r["costs"].values()) for r in rows)


def _outcome(rows, tasks, budget, removed=()):
    live, _ = _live(rows, removed)
    overrun = _paid(rows) > budget
    if overrun:
        live.discard(len(rows) - 1)
    end = len(tasks) - 1
    sources = {rows[j]["products"][0]: j for j in live}
    parents = set()

    def trace(j, fields):
        domains = fields | {tasks[j]["field"]}
        longest = len(domains)
        for item in set(rows[j]["used"]) - set(rows[j]["regenerated"]):
            if item in sources:
                parents.add(sources[item])
                longest = max(longest, trace(sources[item], domains))
        return longest

    fields = trace(end, set()) if end in live else 0
    return dict(accepted=end in live, live=sorted(live), parents=sorted(parents),
                multigeneration=fields >= 3, fields_on_path=fields, overrun=overrun,
                unattempted=len(tasks) - len(rows), paid=_paid(rows),
                costs={k: sum(r["costs"][k] for r in rows) for k in COSTS},
                statuses=[r["status"] for r in rows],
                receiving_uses=[j for j in sorted(live) if rows[j]["receiving_use"] is not None],
                corrections=sum(len(r["withdrawn"]) for r in rows))


def _contrast(values):
    # Three simultaneous two-sided Hoeffding bounds. 6 exp(-5) < .05.
    # Differences lie in [-1,1]. Round endpoints outward to millionths.
    n = len(values)
    radius = 1 + isqrt((10 * 10**12 - 1) // n)
    numerator = 10**6 * sum(values)
    interval = [max(-10**6, numerator // n - radius), min(10**6, -(-numerator // n) + radius)]
    return dict(wins=values.count(1), losses=values.count(-1), ties=values.count(0),
                delta=sum(values), paired=values, interval_ppm=interval)


def _primary(units, budget):
    counts = {arm: sum(u["arms"][arm]["accepted"] for u in units) for arm in ARMS}
    best = max(counts[a] for a in ARMS[:-1])
    pairs = {a: _contrast([u["arms"]["growing"]["accepted"] - u["arms"][a]["accepted"]
                           for u in units]) for a in ARMS[:-1]}
    half = {a: sum(u["arms"][a]["accepted"] and 2 * u["arms"][a]["paid"] <= budget
                   for u in units) for a in ARMS}
    return dict(units=len(units), accepted=counts, strongest=[a for a in ARMS[:-1] if counts[a] == best],
                delta=counts["growing"] - best, comparisons=pairs,
                dependent_wins=sum(u["dependent_win"] for u in units),
                all_within_budget=all(u["eligible"] for u in units),
                observed_by_half_budget=half,
                sensitivity_scope="Completed by the cutoff on recorded paths only. No policy rerun.",
                uncertainty="Simultaneous >=95% Hoeffding intervals for three paired mean differences "
                            "under independent families, fixed roster, one look and frozen policy.")


def _report(study, custody=None):
    units = [study.unit(*job) for job in _schedule(study.plan)]
    if study.source is not None:
        _check(len(study.records) == len(study.source), "transcript.events",
               "Remove undeclared retries and restore the exact roster.")
    primary = _primary(units, study.plan["budget"])
    observed = study.source is None
    score = primary["delta"] if observed and custody and primary["all_within_budget"] else None
    return dict(**_policy(study.plan), units=units, primary=primary, prospective_score=score,
                basis="reader-conditional" if observed else "untrusted-projection", custody=custody,
                transcript=dict(schema=SCHEMA, plan=study.digest, events=study.records),
                exposures=study.exposures, novelty=False, generalization=False,
                empirical_adequacy=None, independent_novelty_review=None,
                scope="Finite receiving outcomes only. Independent custody, solver isolation, "
                      "complete charging and cold acceptance remain external obligations.")


def execute(plan, solve, read, *, expected, authorize=None):
    """Run the frozen panel. Only trusted controllers may supply these callables.

    The external custodian must check the unseen split and fixed power, roster,
    horizon, matching and one-use permit before releasing a prospective panel.
    Keep sealed targets, reference facts and arm labels out of solve(view).
    Confirm the exact statement, cold acceptance, observed exposure and total
    charges via read(ticket, view, submission). Report known failures as data.
    An interrupted call has an unknown result. Reconcile before any retry.
    """
    forbidden = _validate(plan)
    _check(key(plan) == expected, "expected", "Recover the plan independently frozen before execution.")
    _check(callable(solve) and callable(read) and solve is not read, "read",
           "Supply separate solver and independent reader adapters.")
    study = _Study(deepcopy(plan), forbidden, solve, read)
    custody = None
    if plan["exposure"] == "prospective":
        _check(callable(authorize) and authorize is not solve and authorize is not read, "authorize",
               "Obtain independent one-use release of this exact prospective panel.")
        custody = deepcopy(authorize(expected))
        _fields(custody, "plan custodian reader receipt", "authorize")
        _pin(custody["receipt"], "authorize.receipt")
        _check(custody["plan"] == expected and all(custody[k] == study.plan["pins"][k]
                                                   for k in ("custodian", "reader")),
               "authorize", "Match the frozen plan, independent custodian and outcome reader.")
        _check(custody["receipt"] not in forbidden, "authorize.receipt",
               "Bind an independent one-time decision distinct from the frozen study.")
        study.evidence.add(custody["receipt"])
        study.forbidden.add(custody["receipt"])
    return _report(study, custody)


def run(request):
    """Validate a frozen design or audit the complete roster without granting credit."""
    _check(type(request) is dict and request.get("op") in ("plan", "assess"), "request.op",
           "Choose plan or assess.")
    planning = request["op"] == "plan"
    _fields(request, "op plan" if planning else "op plan transcript", "request")
    plan = request["plan"]
    forbidden = _validate(plan)
    if planning:
        return _policy(plan)
    log = request["transcript"]
    _fields(log, "schema plan events", "transcript")
    _check(log["schema"] == SCHEMA and log["plan"] == key(plan), "transcript.plan",
           "Restore the exact study version and plan.")
    events = _rows(log["events"], "transcript.events", 1, 53 * len(plan["units"]))
    return _report(_Study(plan, forbidden, events=events))

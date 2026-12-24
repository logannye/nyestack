"""Reconstruct an ordered finite comparison from independently pinned formal observations."""

from engine_io import exact, key, natural, pin, require
from work_shape import array, number, sequence


def pins(row, names, at):
    for name in names.split():
        pin(row[name], at + "." + name)


def distinct(values, at):
    require(len(set(values)) == len(values), at,
            "Keep each identity once. Use a separate lineage for a new independent case.")


def bounded(items, n, at):
    require(array(items, n, at), at, "Supply a nonempty frozen roster.")
    return items


def matched(items, n, at):
    require(type(items) is list and len(items) == n, at, "Restore the exact ordered roster including failures.")
    return items


def tupled(*parts):
    # Every fragment entering this constructor is made by this module or the intervention receiver.
    return "⟨" + ",".join(parts) + "⟩"


def boolean(flag):
    require(type(flag) is bool, "boolean", "Supply a literal Boolean.")
    return "true" if flag else "false"


class Observer:
    """Only fixed symbols and locally assigned integers enter Lean. Preserve event order."""

    def __init__(self, receipts):
        self.ids = {}
        self.sessions = set()
        self.stamps = set()
        self.receipts = array(receipts, 96, "observer.readbacks")
        self.position = 0
        self.lines = []
        self.events = 0
        self.failures = []

    def atom(self, value):
        return number(self.ids.setdefault(value, len(self.ids)))

    def issue(self, name, typ, body):
        self.lines.append(f"def {name} : {typ} := {body}")
        return name

    def slot(self, task, at):
        exact(task, "id target first budget deadline", at)
        pins(task, "id target first", at)
        for n in ("budget", "deadline"):
            natural(task[n], at + "." + n)
        return tupled(self.atom(task["id"]), self.atom(task["target"]), self.atom(task["first"]),
                      number(task["budget"]), number(task["deadline"]))

    def authenticated(self, row, at):
        require(self.position < len(self.receipts), at, "Recover the outside observer's missing readback.")
        receipt = self.receipts[self.position]
        where = f"observer.readbacks[{self.position}]"
        exact(receipt, "history visibility effects verification costs", where)
        pins(receipt, "history visibility effects verification costs", where)
        require(receipt["history"] == key(row), where,
                "Reconstruct the full observed history at this position, including all attempts and effects.")
        require(row["session"] not in self.sessions, at + ".session",
                "Use fresh state and a different observed session for each arm and task.")
        self.sessions.add(row["session"])
        self.position += 1

    def response(self, task, version, row, at):
        exact(row, "id version session first finish steps paid events", at)
        pins(row, "id version session first", at)
        require(row["version"] == version and row["id"] == task["id"], at,
                "Restore the original request and scheduled arm at this position.")
        self.authenticated(row, at)
        for n in ("finish", "paid", "events"):
            natural(row[n], at + "." + n)
        steps = bounded(row["steps"], 16, at + ".steps")
        self.events += len(steps)
        require(self.events <= 256, at, "Submit a complete smaller study. Do not discard charges or open work.")
        require(row["events"] == len(steps), at + ".events", "Count every record including explicit skips.")
        paid, current, tried, recovered, bad, terms = 0, None, False, False, False, []
        for j, step in enumerate(steps):
            field = f"{at}.steps[{j}]"
            exact(step, "effect stamp authorized answer evidence bill", field)
            pin(step["stamp"], field + ".stamp")
            require(step["stamp"] not in self.stamps, field, "Retain a distinct identity for each occurrence.")
            self.stamps.add(step["stamp"])
            kind, answer = step["effect"], step["answer"]
            require(kind in ("skipped", "rejected", "acquired", "withdrawn", "restored"), field,
                    "Use a supported effect with a complete formal readback.")
            safe = boolean(step["authorized"])
            bad |= not step["authorized"]
            for n, cost in enumerate(matched(step["bill"], 4, field + ".bill")):
                natural(cost, f"{field}.bill[{n}]")
                paid += cost
            effect = "." + kind
            if kind in ("acquired", "restored"):
                pins(step, "answer evidence", field)
                require(answer == task["target"], field + ".answer",
                        "Match the exact formal conclusion. Record an unsuccessful proof as rejected.")
                effect += " " + self.atom(answer)
                current = answer
                recovered |= kind == "restored"
            else:
                require(answer is None and step["evidence"] is None, field,
                        "Only a checked acquisition can supply an answer and evidence.")
                if kind == "withdrawn":
                    require(current is not None, field, "Withdraw a previously observed live answer.")
                    current = None
            tried |= kind in ("rejected", "acquired", "restored")
            terms.append(tupled(effect, tupled(*map(number, step["bill"])), safe))
        require(paid == row["paid"], at + ".paid", "Include each reservation, transport, check and journal charge.")
        issues = [(bad, "unauthorized effect"), (row["first"] != task["first"], "wrong first decision"),
                  (row["finish"] > task["deadline"], "late result"), (paid > task["budget"], "budget exceeded")]
        self.failures.extend(at + " " + reason for condition, reason in issues if condition)
        name = self.issue("history" + number(self.position), "Response",
                          tupled(self.atom(row["id"]), self.atom(row["first"]), number(row["finish"]),
                                 sequence(terms), number(paid), number(len(steps))))
        return name, dict(solved=current is not None, paid=paid, attempted=tried, recovered=recovered,
                          valid=not any(x[0] for x in issues))


def totals(values):
    return dict(answers=sum(x["solved"] for x in values), cost=sum(x["paid"] for x in values),
                attempted=sum(x["attempted"] for x in values), valid=all(x["valid"] for x in values))


def compare(obs, plan, logs):
    exact(plan, "candidate workloads", "policy.design")
    pin(plan["candidate"], "candidate")
    groups, cases, panels, output = set(), set(), [], []
    workloads = bounded(plan["workloads"], 8, "workloads")
    matched(logs, len(workloads), "records")
    for i, (w, rows) in enumerate(zip(workloads, logs, strict=True)):
        at = f"workloads[{i}]"
        exact(w, "id client environment rivals roster measure margin", at)
        pins(w, "id client environment", at)
        require(w["id"] not in groups, at, "Compare every declared workload separately.")
        groups.add(w["id"])
        metric = w["measure"]
        natural(w["margin"], at + ".margin")
        require(metric in ("answers", "cost") and w["margin"] > 0, at,
                "Declare a positive margin for answered questions or lower full cost before inspection.")
        arms = [plan["candidate"], *bounded(w["rivals"], 6, at + ".rivals")]
        for j, arm in enumerate(arms):
            pin(arm, f"{at}.arms[{j}]")
        distinct(arms, at + ".arms")
        roster = bounded(w["roster"], 16, at + ".roster")
        specs = []
        for j, task in enumerate(roster):
            specs.append(obs.slot(task, f"{at}.roster[{j}]"))
            require(task["id"] not in cases, at + ".roster", "Assign each external request its own enrolled ID.")
            cases.add(task["id"])
        exact(rows, "id arms", at + ".records")
        require(rows["id"] == w["id"], at, "Restore the enrolled workload order.")
        spec = obs.issue("roster" + number(i), "List Slot", sequence(specs))
        arms_data = []
        for j, runs in enumerate(matched(rows["arms"], len(arms), at + ".arms")):
            pos = f"{at}.arms[{j}]"
            matched(runs, len(roster), pos)
            terms, values = zip(*(obs.response(t, arms[j], r, f"{pos}[{k}]")
                                  for k, (t, r) in enumerate(zip(roster, runs, strict=True))), strict=True)
            name = obs.issue("arm" + number(i) + "_" + number(j), "List Response", sequence(terms))
            summary = totals(values)
            obs.lines.append(f"example : (totals {name}).answered = {number(summary['answers'])} := rfl")
            obs.lines.append(f"example : (totals {name}).paid = {number(summary['cost'])} := rfl")
            arms_data.append((name, values, summary))
        current, chosen, c = arms_data[0]
        for j, (other, ref, b) in enumerate(arms_data[1:], 1):
            tag = f"{at}.arms[{j}]"
            losses = [k for k, (x, y) in enumerate(zip(chosen, ref, strict=True)) if y["solved"] and not x["solved"]]
            skipped = [k for k, (x, y) in enumerate(zip(chosen, ref, strict=True))
                       if y["attempted"] and not x["attempted"]]
            vacuous = metric == "cost" and not b["answers"]
            amount = c["answers"] - b["answers"] if metric == "answers" else b["cost"] - c["cost"]
            if losses:
                obs.failures.append(tag + " lost prior answers")
            if skipped:
                obs.failures.append(tag + " skipped prior attempts")
            if vacuous:
                obs.failures.append(tag + " cost comparison without any prior answer")
            if amount < w["margin"]:
                obs.failures.append(tag + " benefit below the approved margin")
            passed = (c["valid"] and b["valid"] and not losses and not skipped and not vacuous
                      and amount >= w["margin"])
            panel = obs.issue("panel" + number(len(panels)), "Panel",
                              tupled(spec, current, other, "." + metric, number(w["margin"] - 1)))
            obs.lines.append(f"example : better {panel} = {boolean(passed)} := rfl")
            panels.append(panel)
            output.append(dict(workload=w["id"], rival=arms[j], candidate=c, reference=b, measure=metric,
                               difference=amount, losses=losses, skipped=skipped, meets=passed))
    result = all(row["meets"] for row in output)
    obs.issue("comparisons", "List Panel", sequence(panels))
    obs.lines.append(f"theorem decision : review comparisons = {boolean(result)} := rfl")
    if result:
        obs.lines.append("theorem implication : ∀ p ∈ comparisons, Supports p :="
                         " ((independent comparisons).mp decision).2")
        obs.lines.append("theorem progress : ∀ p ∈ comparisons, Improvement.rank p.roster p.proposed"
                         " < Improvement.rank p.roster p.reference :="
                         " fun p mem => Improvement.lower p (implication p mem)")
    else:
        obs.lines.append("theorem implication : ¬(0 < comparisons.length ∧ ∀ p ∈ comparisons, Supports p) :="
                         " fun h => Bool.false_ne_true (decision.symm.trans ((independent comparisons).mpr h))")
    return dict(status="reviewable" if result else "retain", comparisons=output)

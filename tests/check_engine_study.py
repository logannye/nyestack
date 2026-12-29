"""Exercise disclosed chemistry, carbon and controller obligations with fresh typed Lean receivers."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from textwrap import indent

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"
sys.path.insert(0, str(SCRIPTS))

import engine_study as study  # noqa: E402
from engine_io import Refusal, Replay, encode, key, sha, tools  # noqa: E402
from proof_catalog import Library, lookup  # noqa: E402
from proof_explore import explore  # noqa: E402
from proof_library import review  # noqa: E402

# Every arm receives these exact types. The shared statement contains no donor vocabulary.
CHEMISTRY = """theorem chemistry {I : Type} (ids : List I) (w x y p q : I → Nat)
    (bal : (ids.map fun i => w i * p i).sum = (ids.map fun i => w i * q i).sum)
    (step : ∀ i, x i + p i = y i + q i) :
    (ids.map fun i => w i * x i).sum = (ids.map fun i => w i * y i).sum := by
"""
CARBON = """theorem carbon (x y : Bool → Nat) (a b : Nat)
    (l : x false + a = y false + b) (r : x true + b = y true + a) :
    x false + x true = y false + y true := by
"""
SAFETY = """theorem safety (control : (Bool → Nat) → Nat × Nat) (x : Nat → Bool → Nat) (cap : Nat)
    (initial : x 0 false + x 0 true ≤ cap)
    (feedback : ∀ n, let f := control (x n)
      x n false + f.1 = x (n+1) false + f.2 ∧ x n true + f.2 = x (n+1) true + f.1) :
    ∀ n i, x n i ≤ cap := by
"""
OFFSET = """  have offset (u v k : Nat) (e : u + k = v + k) : u = v := by
    induction k with
    | zero => exact e
    | succ k ih => exact ih (Nat.succ.inj e)
"""
COUNT = OFFSET + """  have h : (ids.map fun i => w i * x i).sum + (ids.map fun i => w i * p i).sum =
      (ids.map fun i => w i * y i).sum + (ids.map fun i => w i * q i).sum := by
    clear bal
    induction ids with
    | nil => rfl
    | cons i ids ih =>
      simp only [List.map_cons, List.sum_cons]
      rw [Nat.add_add_add_comm, Nat.add_add_add_comm (w i * y i), ih,
          ← Nat.mul_add, ← Nat.mul_add, step i]
  rw [bal] at h
  exact offset _ _ _ h
"""
CANCEL = OFFSET + """  refine offset _ _ (a + b) ?_
  rw [Nat.add_add_add_comm, l, r, Nat.add_add_add_comm, Nat.add_comm b a]
"""
COLUMNS = """  have align (v : I → Nat) (js : List I) :
      (js.map fun i => w i * v i).sum = ColumnBalance.dot w v js := by
    induction js with
    | nil => rfl
    | cons i js ih => rw [List.map_cons, List.sum_cons, ColumnBalance.dot, ih]
  let s := fun (_ : Unit) => p
  let t := fun (_ : Unit) => q
  have ledger : ColumnBalance.Ledger s t [((),1)] x y (fun _ => 0) (fun _ => 0) := by
    intro i
    change x i + (1 * p i + 0) = y i + (1 * q i + 0)
    rw [Nat.one_mul, Nat.one_mul]
    exact step i
  rw [align, align]
  exact ColumnBalance.closed ids (fun (_ : Unit) => w) s t
    (fun _ _ => (align p ids).symm.trans (bal.trans (align q ids))) ledger ()
"""
PAIR = """  let p := fun i : Bool => if i then b else a
  let q := fun i : Bool => if i then a else b
  have step : ∀ i, x i + p i = y i + q i := by
    intro i
    cases i
    · exact l
    · exact r
"""
CARBON_SERIAL = PAIR + """  have balance : (1 * a + (1 * b + 0)) = 1 * b + (1 * a + 0) := Nat.add_comm _ _
  have h := chemistry [false,true] (fun _ => 1) x y p q balance step
  change 1 * x false + (1 * x true + 0) = 1 * y false + (1 * y true + 0) at h
  simp only [Nat.one_mul, Nat.add_zero] at h
  exact h
"""
CARBON_FROZEN = PAIR + """  have ledger : ColumnBalance.Ledger (fun (_ : Unit) => p) (fun _ => q)
      [((),1)] x y (fun _ => 0) (fun _ => 0) := by
    intro i
    change x i + (1 * p i + 0) = y i + (1 * q i + 0)
    rw [Nat.one_mul, Nat.one_mul]
    exact step i
  have h := ColumnBalance.closed [false,true] (fun (_ : Unit) _ => 1)
    (fun (_ : Unit) => p) (fun _ => q)
    (fun _ _ => Nat.add_comm (1 * a) (1 * b)) ledger ()
  simp only [ColumnBalance.dot, Nat.one_mul, Nat.add_zero] at h
  exact h
"""
STEP = """  let total := fun n => x n false + x n true
  have same (n : Nat) : total n = total (n+1) := by
    let a := (control (x n)).1
    let b := (control (x n)).2
    obtain ⟨l,r⟩ := feedback n
"""
INDUCTION = """  have holds (n : Nat) : total n ≤ cap := by
    induction n with
    | zero => exact initial
    | succ n ih => rw [← same]; exact ih
"""
SIMULATION = """  let time : InvariantTransfer.System Nat := ⟨fun n => n = 0, fun i j => j = i+1⟩
  let level : InvariantTransfer.System Nat := ⟨fun m => m ≤ cap, fun i j => i = j⟩
  have sim : InvariantTransfer.Simulation time level total := by
    constructor
    · intro i h
      change i = 0 at h
      cases h
      exact initial
    · intro i j h
      change j = i+1 at h
      cases h
      exact same i
  have reached (n : Nat) : InvariantTransfer.reachable time n := by
    induction n with
    | zero => exact InvariantTransfer.startReached time 0 rfl
    | succ n ih => exact InvariantTransfer.nextReached time _ _ ih rfl
  have holds (n : Nat) : total n ≤ cap := by
    apply InvariantTransfer.transport sim (fun z => z ≤ cap) (fun _ h => h) _ n (reached n)
    intro i j h e
    change i = j at e
    exact e ▸ h
"""
BOUND = """  intro n i
  cases i
  · exact Nat.le_trans (Nat.le_add_right _ _) (holds n)
  · exact Nat.le_trans (Nat.le_add_left _ _) (holds n)
"""
GOAL = STEP + """    change x n false + x n true = x (n+1) false + x (n+1) true
"""
LOCAL = GOAL + indent(CANCEL, "  ")
CHAIN = STEP + """    exact carbon _ _ a b l r
""" + INDUCTION + BOUND
DIRECT = [COUNT, CANCEL, LOCAL + INDUCTION + BOUND]
FROZEN = [COLUMNS, CARBON_FROZEN, LOCAL + SIMULATION + BOUND]
SERIAL = [COLUMNS, CARBON_SERIAL, CHAIN]
TARGETS = [CHEMISTRY, CARBON, SAFETY]
NAMES = ["chemistry", "carbon", "safety"]
LAWS = ["column-balance", "column-balance", "invariant-transfer"]
REFUTATIONS = [
    """  ¬ (∀ x y p q : Nat, x+p=y+q → 1*x=1*y) :=
  fun h => Nat.zero_ne_one (h 0 1 1 0 rfl)
""",
    """  ¬ (∀ x y u v a b : Nat, x+a=y+b → x+u=y+v) :=
  fun h => Nat.zero_ne_one (h 0 0 0 1 0 0 rfl)
""",
    """  ¬ (∀ x y a b u v : Nat, x≤1 → y≤1 → x+a=u+b → y+b=v+a → u≤1) :=
  fun h => Nat.not_succ_le_self 1 (h 1 1 1 0 2 0 (Nat.le_refl _) (Nat.le_refl _) rfl rfl)
"""
]
QUESTIONS = ["M96", "B85", "C68"]
QUERIES = ["weighted stock", "reservoir", "safety"]
LIMITS = ["One balanced batch, finite list, one element and a common unit.",
          "Two closed reservoirs, opposite transfers in one carbon unit.",
          "Discrete feedback, two counters and an initial bound on their sum."]
HINTS = [b"Specialize to two indices with both weights one.", b"Induct on time with the sum as an invariant."]
CONTROL = b"Compare an unrelated projection."
ALTERNATIVE = CANCEL.encode()
DONORS = [(TARGETS[i] + SERIAL[i]).encode() for i in (0, 1)]
TARIFF = ["one unit per constructed source", "per inspected candidate plus each query", "per material item",
          "per elaborated module", "per event", "per withdrawal", "per kernel replay"]


def check(ok, at):
    if not ok:
        raise ValueError(f"{at}: restore the disclosed comparison, full charges and exact receiver evidence.")


def challenge(index):
    return ("theorem challenge :\n" + REFUTATIONS[index] + "#print axioms challenge\n").encode()


def freeze(lib, lean):
    script = sha(Path(__file__).read_bytes())
    source = lib.table("research-questions.json")["questions"]
    tasks = []
    for i, name in enumerate(QUESTIONS):
        q = source[name]
        slot = dict(id=key([name, q["question"]]), target=sha(TARGETS[i].encode()),
                    first=sha(challenge(i)), budget=4096, deadline=4096)
        tasks.append(dict(field=key(q["subject"]), lineage=key(q["question"]), slot=slot,
                          scope=key([q["scope"], LIMITS[i]]), contribution=sha(DONORS[i]) if i < 2 else None,
                          hints=[sha(HINTS[i])] if i < 2 else []))
    return dict(schema=study.SCHEMA, exposure="disclosed-development", client=script, provider=lib.release,
                tools=tools(lean, lib.files), tariff=key(TARIFF), tasks=tasks,
                versions={k: key([script, k]) for k in study.ARMS}, catalog=sorted(map(key, lib.entries.values())),
                alternatives=[sha(ALTERNATIVE)], control=sha(CONTROL))


def select(lib, arm, index, material):
    """All solvers and pairings are disclosed. Selection from a table cannot demonstrate invention."""
    if arm == "direct":
        return DIRECT[index], None, None, None
    if arm in study.BRANCHES or (arm == "serial" and index):
        parent = sha(DONORS[index-1])
        found = dict(query=key(QUESTIONS[index]), candidates=list(material))
        if parent in material:
            return SERIAL[index], "column-balance", parent, found
        baseline = material[sha(ALTERNATIVE)].decode()
        alternative = GOAL + indent(baseline, "  ")
        return alternative + INDUCTION + BOUND, None, sha(ALTERNATIVE), found
    if arm == "ordinary":
        query = QUERIES[index]
        labels = list(lookup(lib.entries, query=query))
    else:
        query = QUESTIONS[index]
        labels = explore(lib, question=query)["law_order"]
    candidates = [key(lib.entries[k]) for k in labels]
    check(LAWS[index] in labels, (arm, query, labels))
    return FROZEN[index], LAWS[index], key(lib.entries[LAWS[index]]), dict(query=key(query), candidates=candidates)


def verify(lib, lean, index, law, declaration, material):
    """Replay only this arm's imports and check the actual dependence on each supplied theorem."""
    selected = lib.select([law]) if law else {}
    sources, _ = lib.inventory(selected)
    imports = "".join(f"import {name}\n" for name in sources)
    prefix = ""
    if law == "column-balance":
        for i in range(index):
            if sha(DONORS[i]) in material:
                prefix += material[sha(DONORS[i])].decode()
    source = (imports + "namespace NyeStack.Study\n" + prefix + declaration + "end NyeStack.Study\n").encode()
    root = "NyeStack.Study." + NAMES[index]
    if law:
        entry = selected[law]
        previous = entry["law"]["theorem"]
        for name in (NAMES[:index+1] if prefix else [NAMES[index]]):
            current = "NyeStack.Study." + name
            selected[name] = dict(application={"theorem": current}, law={"theorem": previous},
                                  challenge=entry["challenge"], related=[])
            previous = current
        review_source, expected, _ = review(selected, ["Receiver"])
    else:
        review_source = f"import Receiver\n#print axioms {root}\n".encode()
        expected = f"'{root}' does not depend on any axioms\n".encode()
    with TemporaryDirectory() as tmp:
        kernel = Replay(Path(tmp).resolve(), lean)
        checks = [kernel.check(m, data, b"") for m, data in sources.items()]
        checks.append(kernel.check("Receiver", source, b""))
        checks.append(kernel.check("Dependency", review_source, expected))
    return sha(source), checks


def observe(lib, lean, plan, arm, index, material, session, receipts):
    task = plan["tasks"][index]
    slot = task["slot"]
    events = []

    def log(effect, artifact, bill, use=None):
        events.append(dict(effect=effect, stamp=key([session, len(events)]), authorized=True,
                           bill=bill, artifact=artifact, use=use))

    # Deliberately remove one premise, then prove the proposed stronger transfer is false.
    bad = challenge(index)
    with TemporaryDirectory() as tmp:
        Replay(Path(tmp).resolve(), lean).check("Challenge", bad, b"'challenge' does not depend on any axioms\n")
    log("rejected", sha(bad), [1, 0, 0, 1, 1, 0, 1])
    body, law, parent, search = select(lib, arm, index, material)
    declaration = TARGETS[index] + body
    search_fee = 1 + len(search["candidates"]) if search else 0
    support = set()
    for effect in ("acquired", "restored"):
        application, checks = verify(lib, lean, index, law, declaration, material)
        receipt = key([session, effect, plan["tools"], checks])
        use = dict(scope=task["scope"], target=slot["target"], source=parent, basis=receipts.get(parent),
                   proof=sha(declaration.encode()), application=application, receipt=receipt)
        support.add(receipt)
        n = len(checks)
        log(effect, key(checks), [n, search_fee, len(material), n, 1, 0, n], use)
        if effect == "acquired":
            log("withdrawn", support.pop(), [0, 0, 0, 0, 1, 1, 0])
            check(not support, "stale local use")
            search_fee = 0
    version = plan["versions"][arm if arm in study.ARMS else "serial"]
    total = sum(sum(event["bill"]) for event in events)
    return dict(id=slot["id"], session=session, version=version, first=slot["first"], visible=list(material),
                finish=total, paid=total, steps=events, events=len(events), search=search,
                measures=dict(review_ms=None, external_cost=None, search_backlog=0, replay_backlog=0))


def collect(lib, lean, plan, run):
    arms = {name: [] for name in study.ARMS}
    receipts = {}
    for arm in study.ARMS:
        visible = {}
        for i in range(len(TARGETS)):
            row = observe(lib, lean, plan, arm, i, visible, key([run, arm, i]),
                          receipts if arm == "serial" else {})
            arms[arm].append(row)
            if arm == "serial" and i < len(DONORS):
                receipts[sha(DONORS[i])] = row["steps"][-1]["use"]["receipt"]
                for value in (DONORS[i], HINTS[i]):
                    visible[sha(value)] = value
    material = {sha(v): v for v in (*DONORS, *HINTS, ALTERNATIVE, CONTROL)}
    records = dict(schema=study.SCHEMA, plan=key(plan), arms=arms, cuts=[])
    for i, item in enumerate(DONORS):
        trial = dict(donor=sha(item))
        design = study.restart(plan, arms["serial"][:-1], trial["donor"])
        terminal = design["slot"]["target"]
        for branch in study.BRANCHES:
            session = key([run, branch, i])
            with TemporaryDirectory() as tmp:
                dst = Path(tmp).resolve() / "inputs"
                copy = study.isolate(design, branch, session, material, dst)
                files = {k: (dst / p).read_bytes() for k, p in zip(copy["retained"], copy["remapped"], strict=True)
                         if k != terminal}
                check({sha(p.read_bytes()) for p in dst.iterdir()} == set(files), "copy inventory")
                if branch == "drop":
                    expected = {sha(z) for z in (*DONORS[:i], *HINTS[:i], ALTERNATIVE, CONTROL)}
                    check(set(files) == expected, "downstream hint or missing independent alternative")
                retained = {k: v for k, v in receipts.items() if k in files}
                row = observe(lib, lean, plan, branch, 2, files, session, retained)
            scan, packet = len(design["nodes"]), len(files)
            total = design["sunk"] + scan + packet + row["paid"]
            trial[branch] = dict(copy, row=row, scan=scan, packet=packet, total=total, earlier=[],
                                 regenerated=[terminal] if branch == "drop" else [])
        records["cuts"].append(trial)
    check(all(sha(raw) == ident for ident, raw in material.items()), "original input changed")
    return records


def declines(plan, records, field):
    try:
        study.rehearse(plan, records)
    except Refusal as exc:
        check(field in exc.field, (field, exc.field))
        return
    check(False, field)


def controls(plan, data):
    for name in ("field", "lineage"):
        changed = deepcopy(plan)
        changed["tasks"][1][name] = changed["tasks"][0][name]
        declines(changed, data, name)
    for change, field in (
            (lambda r: r.update(autonomy=True), "records"),
            (lambda r: r.update(generalization=True), "records"),
            (lambda r: r["arms"]["ordinary"].pop(), "ordinary"),
            (lambda r: r["arms"]["checked"][0]["search"]["candidates"].append(sha(HINTS[1])), "candidates"),
            (lambda r: r["arms"]["direct"][1]["visible"].append(sha(DONORS[0])), "visible"),
            (lambda r: r["arms"]["serial"][0]["steps"][1].update(use=None), "use"),
            (lambda r: r["arms"]["serial"][0]["steps"][1]["use"].update(scope=key("other")), "use"),
            (lambda r: r["arms"]["serial"][1]["steps"][1]["use"].update(proof=sha(DONORS[0])), "proof"),
            (lambda r: r["arms"]["serial"][1]["steps"][1]["use"].update(source=sha(HINTS[0])), "source"),
            (lambda r: r["arms"]["serial"][1]["steps"][1]["use"].update(
                basis=data["arms"]["serial"][0]["steps"][1]["use"]["receipt"]), "basis"),
            (lambda r: r["arms"]["direct"][0]["steps"][2].update(artifact=key("other")), "steps"),
            (lambda r: r["arms"]["direct"][0]["steps"][0].update(bill=[0, 0, 0, 1, 1, 0, 1]), "paid"),
            (lambda r: r["arms"]["direct"][0]["steps"][3].update(bill=[2, 0, 0, 2, 1, 0, None]), "replay"),
            (lambda r: r["cuts"].pop(), "cuts"),
            (lambda r: r["cuts"][0]["drop"]["retained"].append(sha(HINTS[1])), "visible"),
            (lambda r: r["cuts"][0]["drop"]["remapped"].reverse(), "remapped"),
            (lambda r: r["cuts"][1]["control"].update(total=0), "total"),
            (lambda r: r["cuts"][1]["drop"]["row"]["search"]["candidates"].append(sha(HINTS[1])),
             "candidates")):
        changed = deepcopy(data)
        change(changed)
        declines(plan, changed, field)
    stale = deepcopy(data)
    stale["cuts"] = []
    row = stale["arms"]["serial"][1]
    row["paid"] -= sum(row["steps"].pop()["bill"])
    row["events"] -= 1
    stale["arms"]["serial"][2] = dict(deepcopy(data["arms"]["checked"][2]), version=plan["versions"]["serial"],
                                       session=key("fall back"), visible=[sha(DONORS[0]), sha(HINTS[0])])
    # A separate fallback session cannot inherit earlier attempt or replay identities.
    declines(plan, stale, "steps")
    stale["arms"]["serial"][2] = deepcopy(data["arms"]["serial"][2])
    tail = stale["arms"]["serial"][2]
    tail.update(visible=row["visible"], search=dict(query=key("empty"), candidates=[]))
    tail["steps"] = tail["steps"][:1]
    tail["steps"][0]["bill"][1] = 1
    tail.update(events=1, paid=sum(tail["steps"][0]["bill"]))
    result, _ = study.rehearse(plan, stale)
    check(not result["cuts"] and not result["prefix_available"] and
          result["observations"]["serial"][1]["withdrawn"], "unsupported chain")
    denied = deepcopy(data)
    denied["arms"]["checked"][2]["steps"][1]["authorized"] = False
    result, _ = study.rehearse(plan, denied)
    check(not result["comparison"]["comparisons"][-1]["reference"]["valid"] and
          result["observations"]["checked"][2]["live"] is None and
          result["accounting"]["checked"]["cost_per_live_use"] is None, "permission loss")
    queue = deepcopy(data)
    queue["arms"]["serial"][2]["measures"].update(search_backlog=3, replay_backlog=None)
    result, _ = study.rehearse(plan, queue)
    pending = result["accounting"]["serial"]["totals"]
    check(pending["search_backlog"] == 3 and pending["replay_backlog"] is None, "backlog lost")


def evaluate(folder, lean):
    lib = Library()
    root = folder.resolve()
    verifier = Replay(root, lean)
    verifier.version()
    plan = freeze(lib, lean)
    study.inventory(plan)
    (root / "plan").write_bytes(encode(plan))
    with TemporaryDirectory() as tmp:
        records = collect(lib, lean, plan, key([key(plan), tmp]))
    (root / "records").write_bytes(encode(records))
    lib.recheck()
    controls(plan, records)
    args = [sys.executable, "-IB", study.__file__, "--plan", root / "plan", "--pin", key(plan),
            "--records", root / "records", "--trusted-local", "--lean", lean, "--records-pin"]
    wrong = subprocess.run([*args, key("stale")], cwd=root, capture_output=True, timeout=30)
    check(wrong.returncode == 2 and not wrong.stdout and b"NYE-STUDY-01" in wrong.stderr, "stale pin")
    run = subprocess.run([*args, key(records)], cwd=root, capture_output=True, timeout=450)
    check(run.returncode == 0 and not run.stderr, run.stderr[:512])
    report = json.loads(run.stdout)
    (root / "report").write_bytes(encode(report))
    check(report["inputs"] == [key(plan), key(records)] and report["comparison"]["status"] == "retain" and
          report["linked"] and report["project_acceptances"] is None and report["authority"] == "none" and
          not any(report[k] for k in ("autonomy", "generalization", "advantage", "independent_observer", "novelty")),
          "unearned credit")
    for comparison in report["comparison"]["comparisons"]:
        check(comparison["candidate"]["answers"] == comparison["reference"]["answers"] == 3, "scope")
    for arm, rows in report["observations"].items():
        ledger = report["accounting"][arm]
        expected = sum(row["paid"] for row in records["arms"][arm])
        check(ledger["cost_per_live_use"] == [expected, 3] and ledger["totals"]["external_cost"] is None,
              "hidden or imputed cost")
        for item, run in zip(rows, records["arms"][arm], strict=True):
            check(item["restorations"] == item["rejections"] == 1 and item["measures"]["review_ms"] is None and
                  sum(item["costs"].values()) == run["paid"], (arm, "accounting"))
    for cut in report["cuts"]:
        check(cut["finite"]["status"] == "no-credit" and cut["finite"]["regenerated"] and
              cut["observations"]["drop"]["live"]["source"] == sha(ALTERNATIVE), "independent route lost")
    print(json.dumps(dict(plan=key(plan), records=key(records), report=key(report), provider=lib.release,
                          tasks=QUESTIONS, histories=report["comparison"]["records"], cuts=len(report["cuts"]),
                          exposure=plan["exposure"], authority="none"), sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lean", type=Path, required=True)
    parser.add_argument("--save", type=Path)
    args = parser.parse_args()
    if args.save:
        args.save.mkdir(mode=0o700)
        evaluate(args.save, args.lean)
    else:
        with TemporaryDirectory() as tmp:
            evaluate(Path(tmp), args.lean)


if __name__ == "__main__":
    main()

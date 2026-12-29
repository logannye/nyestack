"""Join structural search, Lean replay and project use on a local signal-safety proof.

The journals, method offers, grants, project and approvals are synthetic. Search
proposals and progress are advisory. Lean checks the proof and the receiving
application. The exercise confers no live authority or empirical fit.
"""

import argparse
import json
import os
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = run_path(str(ROOT / "tests/check_engine_use.py"))
FRAMES = FIXTURE["FRAMES"]
Project = FIXTURE["Project"]
digest, encode, require = (FIXTURE[k] for k in ("digest", "encode", "require"))
sha = FRAMES["digest"]

# The receiving project names neither the supplier's system nor its least fixed point.
ENDPOINT = """namespace Endpoint
abbrev State := Bool × Bool × Bool
def start (p : State) := p.1 = false ∧ p.2.1 = false
def move (p q : State) :=
  (q.1 = p.1 ∧ q.2.1 = p.2.1) ∨ q.2.1 = (p.1 && q.1)
def reached (p : State) :=
  ∀ region : State → Prop, (∀ y, start y ∨ (∃ x, region x ∧ move x y) → region y) → region p
def Input := ∀ p, reached p → p.2.1 = true → p.1 = true
def Result := ∀ trace : Nat → State, start (trace 0) →
  (∀ k, move (trace k) (trace (k + 1))) →
  ∀ k, (trace k).1 = false → (trace k).2.1 ≠ true
theorem transfer (safety : Input) : Result := by
  intro trace first legal
  have visits : ∀ k, reached (trace k) := by
    intro k region closed
    induction k with
    | zero => exact closed _ (.inl first)
    | succ k ih => exact closed _ (.inr ⟨_, ih, legal k⟩)
  exact fun k off on => Bool.false_ne_true (Eq.trans off.symm (safety _ (visits k) on))
end Endpoint
""".encode()

HEADER = """import Transfer
open NyeStack.InvariantTransfer NyeStack.Transfer
namespace Round
"""
CLAIMS = {
    "simulation": "Simulation signal screen visible",
    "initial": "∀ y, screen.start y → y.2 = true → y.1 = true",
    "closed": "∀ y z, (y.2 = true → y.1 = true) → screen.move y z → z.2 = true → z.1 = true",
    "safe": "∀ x, reachable signal x → x.2.1 = true → x.1 = true",
    "expanded": "(∀ x, reachable expanded x → x.2.1 = true → x.1 = true)",
}
INITIAL = "fun _ h on => (Bool.false_ne_true (Eq.trans h.symm on)).elim"
CLOSED = """by
  intro p q before step
  cases step with
  | inl k => exact fun t => Eq.trans k.1 (before (Eq.trans k.2.symm t))
  | inr k => exact k"""
DIRECT = """by
  intro x hit
  apply hit (fun p => p.2.1 = true → p.1 = true)
  intro q step on
  cases step with
  | inl start => exact (Bool.false_ne_true (Eq.trans start.2.symm on)).elim
  | inr moved =>
    obtain ⟨p, before, edge⟩ := moved
    cases edge with
    | inl h => exact Eq.trans h.1 (before (Eq.trans h.2.symm on))
    | inr h =>
      have both := Eq.trans h.symm on
      cases off : p.1 with
      | false => rw [off] at both; exact (Bool.false_ne_true both).elim
      | true => rw [off] at both; exact both"""
NEGATIVE = "fun h => Bool.false_ne_true (h _ extra.1 rfl)"


# Reviewed elaborated statements and definition bodies from Observer.lean on Lean 4.37.1.
SHAPES = {
    "Input": "52e602d0317979ab60fd5de501eea4ed894a957a17057fd7e383a0447daf7256",
    "Result": "1bdf40a9e28bc8ca5736f0e224bcec3df9dbfb96681f07499656a0b0756cac3a",
    "State": "547c8452fd6eb7d6fbb2a008aa3311af7b9f0b78a3be2bec15977e02d8c51505",
    "move": "6e57e0d3d14c5f4ef0a0f051f5780508ae213659f74b9b567655f6a4a45a2bc6",
    "reached": "41075297287f8eb21f1183f6f005b3a7e741332ecb2a024ceda61344d0a2ae57",
    "start": "9f52c9ea514b064dfb6944719aee644580280f57f6821a34a3bdbc23fb1c1725",
    "transfer": "21243590715211d1505162e0dda96ddb4545672407f781b106d97cf872b75507",
}
TARGET = {"imports": {}, "exports": {
    "Endpoint." + name: dict(kind="theorem" if name == "transfer" else "definition", shape=shape, axioms=[])
    for name, shape in SHAPES.items()
}}
SOURCES = {
    "FixedPoints": "d52b1cd9b05b069ded7075de715862325a72a5b5b30fceb5363712ee8e902597",
    "Abstraction": "1582d104651ff631cac2ccdc372993c2e5c61ebee24687f436cd3a9557667198",
    "InvariantTransfer": "86f3512677099a5c1de53bcc445fc5972185b86655326557cf02c3428124911f",
    "Transfer": "85930512bd3565138cc48d7780c5fce2e14d5db91566a7fcd36b10962dd50a21",
}


def compile_imports(root, lean):
    """Approve source files before elaboration. The read policy pins the resulting object bytes."""
    sys.path.insert(0, str(ROOT / "skills/engineering-mode/scripts"))
    from engine_io import Replay

    kernel = Replay(root, lean)
    require(kernel.version() == "4.37.1", "receiver toolchain")
    imports = {}
    for name, approved in SOURCES.items():
        folder = "examples/verification/foundations" if name == "Transfer" else "skills/engineering-mode/references"
        raw = (ROOT / folder / (name + ".lean")).read_bytes()
        require(sha(raw) == approved, f"{name}.lean changed. Review the law and the consuming trace first")
        kernel.check(name, raw, b"")
        imports[name] = (root / (name + ".olean")).read_bytes()
    return imports


def journal(cut):
    """Construct a prefix, specifying the expected live set independently of the reader."""
    questions = [[label] for label in CLAIMS]
    events = [dict(op="ask", wave=0, q=q, request=digest([0, q])) for q in questions]
    rows, blocks = {}, {}

    def proof():
        return HEADER + "".join(blocks.values()) + "".join("#print axioms " + n + "\n" for n in rows) + "end Round\n"

    def batch(label, *entries):
        for name, question, term, needs, origin in entries:
            yes = question != "expanded"
            signed = ("" if yes else "¬ ") + CLAIMS[question]
            blocks[name] = FRAMES["theorem"](name, signed, term)
            rows[name] = dict(id=name, q=[question], yes=yes, how="transport" if needs else "direct",
                              data=[], needs=needs, origin=origin or name)
        out = "".join(f"'Round.{n}' does not depend on any axioms\n" for n in rows)
        text = proof()
        events.append(dict(op="verify", file=label, source=digest(text), output=digest(out),
                           cost=len(text.encode()) + len(out)))
        events.extend(dict(op="prove", row=rows[entry[0]]) for entry in entries)

    def point(label, live, simulation, safety):
        events.append(dict(op="point", stage=label, live=live.split(),
                           answers=[simulation, "proved", "proved", safety, "refuted"]))

    def route(name, premise):
        term = f"transport {premise} (fun y => y.2 = true → y.1 = true) v1 v2"
        return name, "safe", term, [premise, "v1", "v2"], "v3"

    batch("wave0", ("v0", "simulation", "signals", [], None),
          ("v1", "initial", INITIAL, [], None), ("v2", "closed", CLOSED, [], None), route("v3", "v0"),
          ("v4", "safe", DIRECT, [], None), ("v5", "expanded", NEGATIVE, [], None))
    point("both", "v0 v1 v2 v3 v4 v5", "proved", "proved")
    if cut != "both":
        events.append(dict(op="withdraw", name="v0"))
        point("direct", "v1 v2 v4 v5", "open", "proved")
    if cut in ("open", "waiting", "restored"):
        events.append(dict(op="withdraw", name="v4"))
        point("open", "v1 v2 v5", "open", "open")
    if cut in ("waiting", "restored"):
        batch("newroot", ("v6", "simulation", "signals", [], None))
        point("waiting", "v1 v2 v5 v6", "proved", "open")
    if cut == "restored":
        batch("restore7", route("v7", "v6"))
        point("restored", "v1 v2 v5 v6 v7", "proved", "proved")
        batch("cold")
    require([e["stage"] for e in events if e["op"] == "point"][-1] == cut, "requested checkpoint")
    return questions, events, rows, proof().encode()


class SignalCut(FRAMES["Example"]):
    """Use the same signed-proposition protocol and public CLI as the arithmetic regression."""

    def __init__(self, project, imports, cut, version):
        self.skills, self.lean = project.skills, project.reader
        self.locate(project.root / (cut + "-" + version))
        self.view.mkdir(parents=True)
        self.trusted.mkdir()
        questions, self.events, rows, self.source = journal(cut)
        self.packet = encode(dict(arm="signal", waves=[questions], budget=1000000)) + b"\n"
        self.raw, head = FRAMES["chain"](self.events)
        selected = rows[version]
        question = selected["q"]
        self.intent = dict(external=digest(["trace", question]), request=digest([0, question]),
                           question=digest(question), goal=sha(CLAIMS[question[0]].encode()), version=version,
                           yes=selected["yes"], origin=selected["origin"], needs=selected["needs"])
        for module, data in imports.items():
            (self.trusted / (module + ".olean")).write_bytes(data)
        tools = {n: sha(self.lean.with_name(n).read_bytes()) for n in ("lean", "leanchecker")}
        self.policy = dict(schema="nyestack.engine-read/1", codec="lean-journal/1",
                           provider=sha((self.skills / FRAMES["INDEX"]).read_bytes()), engine=digest(SOURCES),
                           run=digest("signal-run"), consumer=digest("probe"), purpose=digest("read"), epoch=1,
                           acquisition=sha(self.packet), head=head, allow=True, intent=digest(self.intent),
                           environment=dict(proof=sha(self.source), imports={k: sha(v) for k, v in imports.items()},
                                            tools=tools))
        self.stage()

    def locate(self, root):
        self.root, self.view, self.trusted = root, root / "snapshot", root / "reviewed"

    def restart(self):
        """Rebuild the initial batch under a fresh acquisition and replay all later edits."""
        before = next(i for i, e in enumerate(self.events) if e["op"] == "verify")
        original = self.events[before]
        end = next(i for i, e in enumerate(self.events) if e["op"] == "withdraw")
        kept = [e["row"] for e in self.events[:end] if e["op"] == "prove"]
        questions = [[key] for key in CLAIMS]
        prefix = dict(start=1, attempts=0, fresh=len(kept), sunk=original["cost"], scan=0,
                      requests=questions, kept=kept)
        start = dict(op="restart", start=1, attempts=0, prior=digest(prefix),
                     cost=prefix["sunk"] + len(encode(prefix)))
        self.events = [start, dict(original, file="rebuilt"), *self.events[before + 1:]]
        self.raw, head = FRAMES["chain"](self.events)
        self.packet = encode(dict(arm="signal", waves=[], budget=1000000, prefix=prefix)) + b"\n"
        i = questions.index(["safe"])
        self.intent["request"] = digest(["kept", digest(prefix), i, questions[i]])
        self.policy.update(intent=digest(self.intent), head=head, acquisition=sha(self.packet))
        self.stage()


def signatures(p, cut, proof):
    """Read each telescope from precisely this journal prefix after replaying its zero-axiom proof."""
    from engine_io import Replay
    from proof_shapes import PROBE

    kernel = Replay(p.root / "providers", p.lean)
    module = "Signal" + str(len(proof.names))
    names = ["Round." + name for name in proof.names]
    output = "".join(f"'{n}' does not depend on any axioms\n" for n in names)
    kernel.check(module, cut.source, output.encode())
    probe = kernel.root / "SignalProbe.lean"
    probe.write_text(f"import Lean\nimport {module}\n" + PROBE.replace("@NAMES@", encode(names).decode()))
    rows = kernel.invoke("signatures", p.lean, "-j1", "-DwarningAsError=true", probe.name)
    records = [json.loads(line) for line in rows.splitlines()]
    require([r["name"] for r in records] == names, "B21 ordered declarations")
    # Pin the declaration bytes separately from the growing file and its fixed import environment.
    return {row["name"]: dict(source=sha(proof.blocks[name][1].encode()), signature=row)
            for name, row in zip(proof.names, records)}


def ref(name):
    return dict(name="Round." + name, part="statement")


def proposal(cut, book, external):
    """Select the signed input and the ordered transfer premises independently. Neither proves the goal."""
    policy, intent = cut.policy, cut.intent
    view = dict(schema="nyestack.method-work/1", run=policy["run"], consumer=policy["consumer"],
                purpose=policy["purpose"], theory=policy["engine"], provider=policy["provider"],
                tools=policy["environment"]["tools"], previous=None)
    reader = digest([view[k] for k in ("run", "consumer", "purpose", "theory")])
    profile = dict(observable=intent["goal"], units=digest("Boolean states and one specified update relation"),
                   assumptions=SOURCES["Transfer"], domain=digest("B21"), direction="exact", error=0)
    ids = {n: digest(row) for n, row in book.rows.items()}
    evidence, library = [], []
    for name, row in book.rows.items():
        body = dict(version=ids[name], origin=ids[row["origin"]], goal=ref(name), profile=profile,
                    state="withdrawn" if row["origin"] in book.dead else "usable",
                    answer=external["Round." + name]["source"], earlier=[ids[n] for n in row["needs"]])
        evidence.append(dict(reader=reader, body=body))
        # Search the actual declarations, including the refutation of the enlarged system as a nonmatch.
        library.append(dict(reader=reader, version=digest(["supplier", ids[name]]), origin=ids[row["origin"]],
                            profile=profile, pattern=ref(name), premises=[ref(n) for n in row["needs"]],
                            state="usable", requires=[ids[name]]))
    # v3 fixes the safety statement even after its proof loses support.
    methods, choices = [], []
    transfer = "v7" if "v7" in ids else "v3"
    for label, record, ports, selection in (
            ("input", sha(ENDPOINT), ["v3"], [intent["version"]]),
            ("transport", SOURCES["InvariantTransfer"], book.rows["v3"]["needs"], book.rows[transfer]["needs"])):
        # The input slot asks for a particular proof of safety before applying Endpoint.transfer.
        methods.append(dict(reader=reader, body=dict(version=digest(label), record=record,
                            guide="verify-computational-models", state="usable", profile=profile,
                            conclusion=ref("v3"), ports=[ref(n) for n in ports], cost=1)))
        choices.append(dict(method=digest(label), request=intent["request"], pins=[ids[n] for n in selection],
                            arguments=[]))
    client = dict(external=intent["external"], goal=ref("v3"), profile=profile, choices=choices,
                  attempts=[], budget=10, deadline=20)
    gate = dict(scope=reader, required=["verify-theorem-correspondence"], facts=[],
                task="Check the Boolean signal invariant under every allowed update.")
    view["current"] = dict(head=policy["head"], acquisition=policy["acquisition"], epoch=policy["epoch"],
                           at=policy["epoch"], clients=[client], gate=gate, methods=methods, evidence=evidence)
    note = dict(context=digest([policy["engine"], intent["goal"]]), answer_type=digest("affirmative theorem"),
                acceptance=digest(TARGET), domains=["Boolean signal networks", "reachability"])
    dispatch = dict(workers={"local": dict(host="test", slots=1)}, capacity=1, per_host=1, lease_seconds=120,
                    max_attempts=2, credits=20, chunk=16)
    manifest = dict(schema="nyestack.frontier/1", view=view, questions={intent["external"]: note},
                    library=library, dispatch=dispatch)
    return dict(schema="nyestack.lean-frontier/1", manifest=manifest, external=external, operations=[])


def search(p, db, status):
    """Send anonymous jobs to the ordinary solver. Retain the pre-work revision for a stale-read test."""
    def wire(action, data, *args):
        result = subprocess.run([sys.executable, "-IB", p.scripts / "frontier.py", action, *args],
                                input=encode(data) + b"\n", cwd=p.root, timeout=120, capture_output=True)
        require(not result.returncode and not result.stderr, ("B21", action, result.stderr[-320:]))
        return json.loads(result.stdout)

    name = status["cut"]
    for i in range(status["jobs"]):
        request = p.call("frontier", "request", "--cut", name, "--intent", digest([name, i]))
        ticket = wire("relay", request, "--db", db, "--worker", "local")
        require(ticket["state"] == "assigned" and not any(s in encode(ticket) for s in
                (b"Round.", b"signal", b"Endpoint", b"NyeStack")), "B21 anonymous assignment")
        result = wire("relay", wire("solve", ticket), "--db", db, "--worker", "local")
        require(result["state"] == "recorded" and result["authority"] == "none", "B21 search receipt")
    audit = p.call("frontier", "reconcile", "--db", db, "--cut", name)
    require(audit["state"] == "reproduced" and audit["attempts"] == status["jobs"] > 0
            and audit["revision"] > status["revision"], "B21 independent replay and charges")
    inspected = p.call("frontier", "inspect", "--db", db, "--cut", name,
                       "--revision", str(audit["revision"]), "--audit")
    require(inspected["next"] is None and all(row["audit"] == "matched" for row in inspected["rows"]),
            "B21 complete search page")
    leads = {}
    for row in inspected["rows"]:
        for hit in row["leads"]:
            version = hit["version"]
            require(not hit["arguments"] and not hit["renames"] and version not in leads, "B21 rigid match")
            leads[version] = inspected["plan"]["groups"][row["target"]]["goal"]
    return audit, leads


class SignalProgress:
    """One pinned frontier per consumer. Join only explicit project links, never infer authority."""

    def __init__(self, p):
        self.p = p
        self.shapes = {}
        self.receipts = {}
        self.trail = {}

    def advance(self, cut, routes, simulation, parent=None):
        from engine_journal import Book, Proof

        p, policy, intent = self.p, cut.policy, cut.intent
        proof = Proof(cut.source)
        book = Book(json.loads(cut.packet), proof).project(cut.raw, policy["head"])
        require(book.claims[intent["version"]] == CLAIMS["safe"] and intent["yes"]
                and intent["goal"] == sha(CLAIMS["safe"].encode())
                and book.requests[intent["question"]] == intent["request"]
                and sha(cut.source) == policy["environment"]["proof"]
                and [n for n in book.rows if n in book.live and book.claims[n] == CLAIMS["safe"]] == routes,
                "B21 engine support and signed goal")
        environment = digest(policy["environment"])
        if environment not in self.shapes:
            self.shapes[environment] = signatures(p, cut, proof)
        task = proposal(cut, book, self.shapes[environment])
        path = p.root / "approved-search"
        path.write_bytes(encode(task))
        data = p.call("proof_library", "handoff", "--task", path, "--pin", digest(task))["handoff"]
        manifest, name = data["manifest"], data["manifest_digest"]
        require(data["source"] == digest(task) and data["authority"] == "none" and name == digest(manifest),
                "B21 approved handoff and projection")
        self.db = p.root / (policy["consumer"] + ".db")
        path.write_bytes(encode(manifest))
        before = ("--expect", parent) if parent else ()
        status = p.call("frontier", "load", "--db", self.db, "--input", path, "--pin", name, *before)
        require(status["cut"] == name and status["jobs"] == data["proposal_jobs"], "B21 stored plan")
        self.audit, leads = search(p, self.db, status)
        view = p.call("frontier", "view", "--db", self.db, "--cut", name, "--with-parent")
        path.write_bytes(encode(view))
        work = p.call("method_work", "--view", path, "--pin", digest(view), "--lean", p.lean, "--trusted-local")
        require(work["authority"] == "none" and work["state"] == "proposals-only"
                and bool(work["wake"]) == bool(parent), "B21 method replay and cut changes")
        client = work["projection"]["clients"][intent["external"]]
        offers = {o["method"]: o for o in client["offers"]}
        chosen, transport = offers[digest("input")], offers[digest("transport")]
        selected = intent["version"]
        versions = {n: digest(r) for n, r in book.rows.items()}
        alternatives = [n for n in routes if n != selected]
        port = chosen["ports"][0]
        require(chosen["ready"] == (selected in routes) and chosen["request"] == intent["request"]
                and port["selected"] == versions[selected] and port["goal"] == client["goal"]
                and port["alternatives"] == [versions[n] for n in alternatives],
                "B21 exact selection and independent alternatives")
        needed = ["v6" if "v7" in versions else "v0", "v1", "v2"]
        ports = transport["ports"]
        replacements = ["v6"] if simulation == "v6" and "v7" not in versions else []
        require([i["selected"] for i in ports] == [versions[n] for n in needed]
                and [i["live"] for i in ports] == [simulation == needed[0], True, True]
                and ports[0]["alternatives"] == [versions[n] for n in replacements]
                and transport["ready"] == (simulation == needed[0]), "B21 ordered transport and explicit reissue")
        # v6 matches the missing simulation. v3 stays tied to v0. Only the reissue v7 uses v6.
        expected = {digest(["supplier", versions[n]]): client["goal"] for n in routes}
        expected.update({digest(["supplier", versions[n]]): ports[0]["goal"] for n in replacements})
        require(leads == expected and self.audit["hits"] == len(expected), "B21 supplier and waiting target")
        self.intent, self.client, self.versions = intent, client, versions
        self.purpose = policy["purpose"]
        self.search_pin = digest([client["goal"], manifest["questions"][intent["external"]]])
        self.pre_work = status["revision"]
        self.record = dict(source=sha(cut.source), environment=environment, handoff=data["source"],
                           cut=name, revision=self.audit["revision"],
                           selected=selected, ready=chosen["ready"], alternatives=alternatives, versions=versions,
                           needs=intent["needs"], transport_premises=needed, transport=transport["ready"],
                           certificate=work["verified"]["certificate"], consumer=policy["consumer"],
                           head=policy["head"], epoch=policy["epoch"], request=intent["request"],
                           acquisition=policy["acquisition"], hits=self.audit["hits"], leads=routes + replacements)

    def read(self, doc, error=None):
        path = self.p.root / "joined.json"
        path.write_bytes(encode(doc))
        args = ("progress", "--trusted-local", "--db", self.db, "--store", self.p.store,
                "--task", path, "--pin", digest(doc))
        if not error:
            return self.p.call("proof_library", *args)["progress"]
        result = subprocess.run([sys.executable, "-IB", self.p.scripts / "proof_library.py", *args],
                                cwd=self.p.root, capture_output=True, text=True, timeout=120)
        require(result.returncode == 1 and not result.stdout and result.stderr.startswith(error + ": NYE-READ-01")
                and result.stderr.endswith("Rerun proof_library.py progress.\n") and "engine_read.py" not in result.stderr,
                ("B21 stale progress pin", error, result.stderr[-400:]))

    def observe(self, stage, current=None, receipt=None):
        p, intent = self.p, self.intent
        if receipt is not None:
            require(receipt["derivation"] == self.versions[intent["version"]] and receipt["version"] == intent["version"]
                    and receipt["environment"] == self.record["environment"] and self.record["ready"]
                    and all(receipt[k] == intent[k] for k in ("request", "origin", "needs", "external", "goal")),
                    stage + " selected use")
            self.receipts[stage] = receipt
        state = p.invoke("status")
        links = [dict(operation=op, path=p.file, entry=digest(app), request=app["request"])
                 for op, app in self.receipts.items()]
        targets = {intent["external"]: dict(questions=["B21"], investigation=digest("signal"),
                   goal=intent["goal"], request=intent["request"], kind="theorem", search=self.search_pin)}
        frontier = dict(cut=self.record["cut"], revision=self.audit["revision"])
        doc = dict(schema="nyestack.proof-progress/1", provider=self.receipts["transfer"]["provider"],
                   targets=targets, frontier=frontier, replay=dict(slots=1, pending=0),
                   project=dict(token=state["token"], policy=state["policy"], links=links))
        if stage == "transfer":
            # Refuse an earlier search revision even at the same cut, and a different projected target.
            self.read(dict(doc, frontier=dict(frontier, revision=self.pre_work)), "revision")
            other = dict(targets[intent["external"]], search=digest("unrelated projection"))
            self.read(dict(doc, targets={intent["external"]: other}), intent["external"])
        if stage in ("retired", "revoked"):
            self.read(self.previous, "project")
        progress = self.read(doc)
        target = progress["targets"][intent["external"]]
        entries = target["history"]
        require(progress["authority"] == "none" and progress["project_tip"] == state["token"]
                and progress["source"] == digest(doc) and "B21" in target["questions"]
                and progress["frontier"]["verification"] == self.audit
                and target["proposals"]["offers"] == self.client["offers"]
                and len(entries) == len(links), stage + " pinned search and application history")
        actions = {}
        # A cut change and a withdrawal of project authority are independent events.
        active = {"withdrawn": "transfer", "retired": None}.get(stage, current)
        for (op, app), item in zip(self.receipts.items(), entries):
            action = "fresh-read-required" if op == current and receipt is not None else "reopen"
            lost = stage in ("revoked", "recovered", "restart") and op in ("transfer", "reissued")
            require(item["historical_only"] and item["same_snapshot"] == (op == current)
                    and item["support_open"] == lost and item["retired"] == (op != active)
                    and item["same_request"] == (intent["request"] == app["request"])
                    and item["action"] == action and item["entry"] == digest(app)
                    and all(item[key] == app[key] for key in ("derivation", "version", "origin", "needs", "request")),
                    (stage, op, "B21 history, freshness and pinned dependencies"))
            actions[op] = item["action"]
        self.previous = doc
        aligned = next((op for op, t in zip(actions, entries) if t["same_snapshot"]), None)
        opened = [op for op, t in zip(actions, entries) if t["support_open"]]
        retired = [op for op, t in zip(actions, entries) if t["retired"]]
        self.trail[stage] = dict(self.record, progress=progress["digest"], project=state["token"],
                                 authority=progress["authority"], actions=actions, aligned=aligned,
                                 support_open=opened, retired=retired)


def recover(p):
    """Reopen from a pinned snapshot. Only the restored store receives subsequent writes."""
    expected, events = p.invoke("status"), p.publications()
    snapshot = p.root / "snapshot"
    backup = p.call("knowledge", "backup", "--store", p.store, "--expect", p.token, "--directory", snapshot)
    require(backup["tip"] == p.token and backup["manifest_sha256"] == sha((snapshot / "manifest.json").read_bytes()),
            "pinned backup")
    p.store = p.root / "recovered"
    restored = p.call("knowledge", "restore", "--store", p.store, "--snapshot", snapshot,
                      "--expect-manifest", backup["manifest_sha256"], "--expect-tip", p.token)
    require(restored["token"] == p.token and p.invoke("status") == expected and p.publications() == events,
            "restored history, receipts, authority and open uses")


def run(p, imports):
    joined = SignalProgress(p)

    def checkpoint(cut, version):
        return SignalCut(p, imports, cut, version)

    def unavailable(stage, cut, routes, simulation):
        # Advance the existing consumer's discovery view. Its old approval remains pinned to the old cut.
        before = joined.record
        cut.policy.update(consumer=before["consumer"], purpose=joined.purpose, epoch=before["epoch"] + 1)
        cut.stage()
        cut.run("intent.version")
        joined.advance(cut, routes, simulation, before["cut"])
        joined.observe(stage)

    def deliver(op, cut, selection, needs, routes, simulation):
        p.selection[p.file] = selection
        p.enroll(cut, evidence=selection)
        cut.locate(p.home)
        joined.advance(cut, routes, simulation)
        p.assign(op)
        if op == "transfer":
            p.selection[p.file] = p.original
            p.invoke("publish", op, error="exact approved evidence")
            p.selection[p.file] = selection
        receipt = p.publish(op)
        require(p.read(op) == receipt and receipt["artifact"] == sha(ENDPOINT) and receipt["needs"] == needs
                and receipt["affirmative"] and receipt["goal"] == sha(CLAIMS["safe"].encode())
                and receipt["head"] == cut.policy["head"] and receipt["evidence"] == selection, op)
        joined.observe(op, op, receipt)
        return receipt

    first = checkpoint("both", "v3")
    transfer = deliver("transfer", first, p.second, ["v0", "v1", "v2"], ["v3", "v4"], "v0")
    unavailable("withdrawn", checkpoint("direct", "v3"), ["v4"], None)
    p.invoke("retire")
    p.invoke("read", "transfer", error="active enforced plan")
    historical = first.run()
    require(historical["evidence"]["application"] == transfer["application"], "retired proof remains checkable")

    direct = deliver("direct", checkpoint("direct", "v4"), p.original, [], ["v4"], None)
    require(direct["origin"] == "v4" and direct["derivation"] != transfer["derivation"], "independent route")
    p.invoke("retire")
    p.invoke("read", "direct", error="active enforced plan")
    joined.observe("retired", "direct")
    checkpoint("open", "v3").run("intent.version")
    unavailable("open", checkpoint("open", "v4"), [], None)
    negative = checkpoint("open", "v5")
    refutation = negative.run()
    require(refutation["evidence"]["affirmative"] is False, "unsafe added update")
    p.enroll(negative, evidence=p.original, probe=False)
    p.assign("wrong")
    p.invoke("publish", "wrong", error="Applied")
    require(p.invoke("lookup", "wrong")["outcome"] == "absent", "no write for the wrong signed input")
    p.invoke("retire")

    unavailable("waiting", checkpoint("waiting", "v3"), [], "v6")
    reissued = deliver("reissued", checkpoint("restored", "v7"), p.second, ["v6", "v1", "v2"], ["v7"], "v6")
    require(transfer["origin"] == reissued["origin"] == "v3" and reissued["version"] == "v7"
            and transfer["derivation"] != reissued["derivation"], "fresh typed reissue")

    selector = ("--store", p.store, "--selector", "evidence:" + p.second)
    impact = p.call("knowledge", "impact", *selector)
    revoked = p.call("knowledge", "withdraw", *selector, "--expect", p.token, "--reason", "withdraw local replay")
    p.token = revoked["token"]
    require(impact["publications"] == revoked["publications"] == {"transfer": "result", "reissued": "result"}
            and revoked["alternatives"]["application"] == [p.original], "affected recipients and local alternative")
    p.invoke("read", "reissued", error="withdrawn support")
    p.selection[p.file] = p.original
    p.invoke("check", error="exact approved evidence")
    joined.observe("revoked", "reissued")
    recover(p)
    p.invoke("read", "reissued", error="withdrawn support")
    joined.observe("recovered", "reissued")
    require(joined.trail["recovered"] == joined.trail["revoked"], "preserve support and search across restore")
    p.invoke("retire")

    restart = checkpoint("restored", "v7")
    restart.restart()
    fresh = deliver("restart", restart, p.original, ["v6", "v1", "v2"], ["v7"], "v6")
    require(all(fresh[k] == reissued[k] for k in ("goal", "derivation", "version", "origin", "external"))
            and all(fresh[k] != reissued[k] for k in ("acquisition", "request", "evidence", "consumer", "head")),
            "new receiving decision and replayed history")
    status = p.invoke("status")
    history = status["applications"]
    require(set(history) == {"transfer", "direct", "reissued", "restart"} and len(p.publications()) == 4
            and {k for k, v in history.items() if v["open_support"]} == {"transfer", "reissued"}
            and {k for k, v in history.items() if not v["retired"]} == {"restart"}, "recovered authority")
    # Read only the explicitly selected part of the receiving history.
    selected = {op: history[op]["applications"][p.file] for op in ("transfer", "reissued", "restart")}
    links = [dict(operation=op, path=p.file, entry=digest(app), request=app["request"])
             for op, app in selected.items()]
    targets = {fresh["external"]: dict(questions=["B21"], investigation=digest("signal"),
                goal=fresh["goal"], request=fresh["request"], kind="theorem", search=None)}
    doc = dict(schema="nyestack.proof-progress/1", provider=fresh["provider"], targets=targets, frontier=None,
               project=dict(token=status["token"], policy=status["policy"], links=links),
               replay=dict(slots=1, pending=0))
    path = p.root / "progress.json"
    path.write_bytes(encode(doc))
    progress = p.call("proof_library", "progress", "--trusted-local", "--store", p.store,
                      "--task", path, "--pin", digest(doc))["progress"]
    trace = progress["targets"][fresh["external"]]["history"]
    require(progress["digest"] == digest({k: v for k, v in progress.items() if k != "digest"})
            and progress["authority"] == "none" and len(trace) == 3 and all(t["historical_only"] for t in trace)
            and [t["same_request"] for t in trace] == [False, False, True]
            and [t["request"] for t in trace] == [a["request"] for a in selected.values()]
            and [t["action"] for t in trace] == ["reopen", "reopen", "fresh-read-required"]
            and [t["needs"] for t in trace] == [a["needs"] for a in selected.values()]
            and digest(direct).encode() not in encode(progress), "project disclosure and remaining uses")
    return dict(progress=progress["digest"], joined=joined.trail, authority="synthetic private registry only",
                imports=SOURCES, endpoint=sha(ENDPOINT),
                target=digest(TARGET), refutation=refutation["evidence"], actions=p.events,
                receipts=dict(transfer=transfer, direct=direct, reissued=reissued, restart=fresh))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lean", type=Path, required=True)
    parser.add_argument("--skills", type=Path, default=ROOT / "skills")
    args = parser.parse_args()
    skills, lean = args.skills.resolve(strict=True), args.lean.resolve(strict=True)
    if os.pathsep in str(lean.parent):
        parser.error(f"--lean: move the toolchain to a directory without {os.pathsep!r} and rerun.")
    FRAMES["startup"](skills)
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        build = root / "providers"
        build.mkdir()
        imports = compile_imports(build, lean)
        # Handoff subprocesses discover both tools by name. Use the pair that checked the imports.
        os.environ["PATH"] = str(lean.parent) + os.pathsep + os.environ.get("PATH", os.defpath)
        result = run(Project(root, skills, lean, endpoint=(ENDPOINT, TARGET)), imports)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()

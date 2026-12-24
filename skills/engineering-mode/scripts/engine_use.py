"""Check a project-owned Lean continuation against one live, interpreted Engine answer."""

from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
S = run_path(str(HERE / "knowledge_store.py"))
need, digest, fields, identity = (S[n] for n in ("need", "digest", "fields", "identity"))


def validate(plan):
    """Version two is deliberately narrow. Every output requires a formal application."""
    uses = plan["applications"]
    need(type(uses) is dict and 0 < len(uses) <= 16 and uses.keys() == plan["outputs"].keys(),
         "applications", "bind one proof per output, with at most 16 local applications")
    for path, use in uses.items():
        fields(use, "policy evidence form seal", path)
        digest(use["policy"], path)
        digest(use["evidence"], path)
        if plan["mode"] == "enforced" or use["seal"] is not None:
            digest(use["seal"], f"{path}.seal")
        need(use["form"] in ("exact", "uniform"), path, "select an exact or uniform Lean continuation")
        binding = plan["outputs"][path]
        need(binding["method"] == "lean" and binding["purpose"] in ("premise", "report"), path,
             "bind a Lean proof for a formal premise or report. Keep nonformal decisions separate")


def context(plan, path):
    """These two identities are computed before the owner pins the read policy."""
    use = plan["applications"][path]
    target = {k: plan[k] for k in ("project", "destination", "base", "candidate", "generation", "policy")}
    return {"consumer": identity("engine-consumer-1", [target, path, plan["outputs"][path],
                                                      use["evidence"], use["form"]]),
            "purpose": identity("engine-purpose-1", plan["outputs"][path]["purpose"])}


def operation(active, destination, worker, attempt, lease, name, selection):
    return identity("project-operation-1", [digest(active), S["key"](destination), S["key"](worker),
                                            S["key"](attempt), digest(lease), S["key"](name), selection])


def seal(plan, path, entry):
    """The owner pins the complete replay from shadow mode before activating an application."""
    approved = plan["applications"][path]["seal"]
    value = identity("engine-application-1", entry)
    need(approved == value or (approved is None and plan["mode"] != "enforced"), path,
         "review the entire changed application in shadow mode and pin its seal before use")
    return value


def reconcile(plan, row):
    """Check the receipt links during every reconstruction. This does not admit a proof."""
    items = row["applications"]
    need(type(items) is dict and items.keys() == plan["applications"].keys(), "applications",
         "recover the complete set of Engine applications")
    for path, entry in items.items():
        use, requested = plan["applications"][path], context(plan, path)
        fields(entry, "policy engine provider run head acquisition consumer purpose epoch environment "
                      "intent external request goal affirmative version origin needs derivation "
                      "application adapter artifact evidence", path)
        for k in entry.keys() - {"epoch", "affirmative", "version", "origin", "needs"}:
            digest(entry[k], path)
        need(type(entry["epoch"]) is int and entry["epoch"] >= 0 and type(entry["affirmative"]) is bool,
             path, "restore the read epoch and proof polarity")
        need(type(entry["needs"]) is list and
             all(type(x) is str and 1 < len(x) <= 21 and x.startswith("v") and x[1:].isascii() and x[1:].isdigit()
                 and x == f"v{int(x[1:])}" for x in [entry["origin"], entry["version"], *entry["needs"]]),
             path, "recover each ordered version occurrence")
        need(entry["artifact"] == row["artifacts"][path] and entry["policy"] == use["policy"] and
             entry["evidence"] == row["selection"][path] == use["evidence"] and
             all(entry[k] == v for k, v in requested.items()), path,
             "restore the selected evidence, output, policy and consumer without substitution")
        seal(plan, path, entry)
    need(row["support"] == sorted(set(row["selection"].values())), "support",
         "retain exactly the standalone local evidence for each Engine application")


# The receiver selects the code and both terms. No text from a request becomes Lean syntax.
HEADER = """import Checked
import EngineEndpoint
namespace NyeStack.Applied
open LocalRead EngineRead
set_option maxRecDepth 4096
set_option maxHeartbeats 5000000
abbrev Answer := Statement meaning want.row
"""
FORMS = {
    "exact": """theorem domain : Answer = Endpoint.Input := rfl
theorem delivered : Eligible want seen granted dead rows ∧ Endpoint.Result :=
  consume checked.2 (fun h => Endpoint.transfer h)
#print axioms domain
""",
    "uniform": """theorem delivered : Eligible want seen granted dead rows ∧ Continuation.Result Answer :=
  consume checked.2 (fun h => Continuation.transfer Answer h)
""",
}
FOOTER = """#print axioms delivered
end NyeStack.Applied
"""


class Continuation:
    def __init__(self, path, source, form, context_pins):
        self.path, self.source, self.form = path, source, form
        self.context = context_pins

    def check(self, replay, files, policy, intent):
        need(all(policy[k] == v for k, v in self.context.items()), self.path,
             "obtain a read policy for this precise project, generation, purpose and evidence")
        for name in ("EngineEndpoint", "Applied"):
            need(not (replay.root / f"{name}.olean").exists(), self.path,
                 f"reserve module {name} for the receiver application")
        replay.check("EngineEndpoint", self.source, b"")
        target = (HEADER + FORMS[self.form] + FOOTER).encode()
        roots = ["domain", "delivered"] if self.form == "exact" else ["delivered"]
        expected = "".join(f"'NyeStack.Applied.{n}' does not depend on any axioms\n" for n in roots)
        self.files = files
        self.selected = {k: intent[k] for k in ("version", "origin", "needs")}
        return replay.check("Applied", target, expected.encode())


def apply(args, plan, log, files, selection):
    """All replay happens before the transaction. Recheck immutable inputs at the fence."""
    need(args.trusted_local and args.engine_inputs and args.engine_lean, "applications",
         "use reviewed local code with --trusted-local, --engine-inputs and --engine-lean")
    reader = run_path(str(HERE / "engine_read.py"))
    status = reader["provider"](reader["SKILLS"])
    pending, observations = [], {}
    for path, use in plan["applications"].items():
        ref = digest(selection[path], path)
        need(ref == use["evidence"], path, "select the exact approved evidence, even if another proof is active")
        proof = log.evidence[ref]
        theorem = "Endpoint.transfer" if use["form"] == "exact" else "Continuation.transfer"
        need("origin" not in proof and not proof["using"] and proof["method"] == "lean" and
             proof["result"]["declaration"] == theorem and not proof["result"]["axioms"], path,
             f"admit the standalone axiom-free {theorem} theorem in this project")
        home = args.engine_inputs / use["policy"]
        request = SimpleNamespace(pin=use["policy"], intent=home / "intent.json", policy=home / "policy.json",
                                  snapshot=home / "snapshot", trusted=home / "reviewed", lean=args.engine_lean)
        destination = Continuation(path, files[path], use["form"], context(plan, path))
        receipt = reader["read"](request, {}, consumer=destination)
        pending.append(destination)
        evidence = receipt["evidence"]
        entry = {k: receipt[k] for k in ("policy", "engine", "provider", "run", "head", "acquisition", "consumer",
                                         "purpose", "epoch", "environment", "intent", "external", "request")}
        entry.update({k: evidence[k] for k in ("goal", "affirmative", "derivation", "application")})
        entry.update(destination.selected, adapter=evidence["destination"], evidence=ref,
                     artifact=S["sha"](files[path]))
        observations[path] = entry

    def recheck():
        for destination in pending:
            destination.files.recheck()
        need(reader["provider"](reader["SKILLS"]) == status, "provider", "replay under the current installation")

    return observations, recheck

"""Independent consumers of checked scientific, diagnostic, operational and judgment records."""

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "skills/engineering-mode/scripts"
K = S / "knowledge.py"
SCI = S.parent / "examples"
PILOT = ROOT / "examples/verification/knowledge"
API = run_path(str(K))
C = API["C"]


def digest(data):
    return sha256(data).hexdigest()


def blob(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")


def load(name):
    return (SCI / (name + ".json")).read_bytes()


def goal(kind, subject, statement, method, pins, params, issuer="controller", needs=None):
    claim = {"kind": kind, "discipline": method, "scope": "Only the enrolled fixture and stated conditions",
             "statement": statement, "subject_sha256": digest(subject), "context_sha256": digest(blob({k: digest(v) for k, v in pins.items()})),
             "variables": [], "units": "as specified in the question", "assumptions": ["Trusted local controller"]}
    return {"claim": claim, "routes": {"check": {"method": method, "issuer": issuer, "params": params,
            "pins": {k: digest(v) for k, v in pins.items()}, "needs": needs or {}}}}


class Project(unittest.TestCase):
    project = "sample"

    def setUp(self):
        data = tempfile.TemporaryDirectory()
        self.addCleanup(data.cleanup)
        self.root = Path(data.name)
        self.store = self.root / "store"
        self.goals = {}
        self.reviewers = {}
        self.counter = 0

    def write(self, tag, data):
        path = self.root / tag
        path.write_bytes(data)
        return path

    def call(self, op, *args, fail=None):
        flags = [] if op in ("status", "init", "find", "history", "replay") else ["--expect", self.token]
        p = subprocess.run([sys.executable, "-IB", K, op, "--store", self.store, *flags, *args],
                           cwd=self.root, text=True, capture_output=True, timeout=30)
        if fail:
            self.assertEqual(p.returncode, 2, p.stdout[:300])
            self.assertNotIn("Traceback", p.stderr)
            self.assertIn(fail, p.stderr)
            return
        self.assertEqual(p.returncode, 0, p.stderr)
        result = json.loads(p.stdout)
        self.token = result["token"]
        self.policy = result["policy"]
        return result

    def configure(self):
        raw = blob({"version": 1, "project": self.project, "goals": self.goals, "reviewers": self.reviewers, "conflicts": []})
        return self.call("configure" if self.store.exists() else "init", "--policy", self.write("policy", raw),
                         "--expect-policy", digest(raw))

    def admit(self, name, files, fail=None):
        self.counter += 1
        pairs = [t for k, v in files.items() for t in ("--file", f"{k}={self.write(k, v)}")]
        return self.call("admit", "--goal", name, "--route", "check", "--task", "producer",
                         "--run", f"producer-{self.counter}", *pairs, fail=fail)

    def use(self, item, purpose, fail=None, target="reader"):
        self.counter += 1
        raw = blob({"version": 1, "request": f"request-{self.counter}", "task": "second",
                    "goal": item["goal"], "claim": item["claim"], "purpose": purpose, "target": target,
                    "stage": "independent", "generation": self.counter, "plan_sha256": digest(b"consumer plan"),
                    "policy": self.policy})
        return self.call("use", "--request", self.write("request", raw), "--expect-request", digest(raw),
                         "--evidence", item["evidence"], fail=fail)


class Models(Project):
    def question(self, name, plan, witness, question):
        mode = json.loads(question)["mode"]
        pinned = {"plan": plan, "goal": question}
        self.goals[name] = goal("finite", question, "Verify the listed cases and event relations for " + name,
                                "science", pinned, {"mode": mode})
        return {**pinned, "witness": witness}

    def test_original_problem_and_partial_scope_survive_a_broken_relation(self):
        triangle = self.question("triangle", load("triangle"), load("witnesses"), load("triangle-goal"))
        full = self.question("network", load("network"), load("observations"), load("network-goal"))
        q = json.loads(full["goal"])
        partial = self.question("adjacent", full["plan"], full["witness"],
                                blob(dict(q, checks={"adjacent": q["checks"]["adjacent"]}, relations=[])))
        self.configure()
        tri = self.admit("triangle", triangle)
        self.assertEqual(tri["result"]["result"]["relations"][-1]["result"]["proper_two_colorings"], 0)
        net = self.admit("network", full)
        local = self.admit("adjacent", partial)
        self.use(tri, "premise", "finite supports only")
        self.use(net, "bounded")
        self.use(local, "bounded")
        # Direct path enumeration without the transition or quotient builders.
        for event, initial, expected in (("adjacent", 12, "1/8"), ("alternating", 10, "1/4")):
            hits = 0
            for path in product(range(4), repeat=2):
                word = list(f"{initial:04b}")
                for site in path:
                    word[site] = word[(site + 1) % 4]
                hits += len(set(word)) == 1
            self.assertEqual(str(Fraction(hits, 16)), expected)
            relation = next(v for v in net["result"]["result"]["relations"] if v["need"]["to"] == event)
            self.assertEqual(relation["result"]["reduced"]["details"]["hit"], expected)
        original = deepcopy(self.goals["network"])
        changed = json.loads(full["plan"])
        changed["checks"][3]["claim"]["partition"] = [0] * 16
        q["checks"]["view"]["problem_sha256"] = digest(blob({"system": changed["system"],
                                                       "claim": changed["checks"][3]["claim"]}))
        bad = self.question("network", blob(changed), full["witness"], blob(q))
        self.assertEqual(set(self.configure()["open"]), {net["evidence"]})
        self.admit("network", bad, "splits a block")
        self.use(net, "bounded", "match the consumer")
        self.use(local, "bounded")
        self.use(tri, "report")
        self.goals["network"] = original
        self.assertEqual(self.configure()["open"], {})
        self.use(net, "bounded")
        self.call("withdraw", "--selector", "artifact:" + digest(full["goal"]), "--reason", "Retired one question")
        self.use(net, "bounded", "unavailable or incompatible")
        self.use(local, "bounded")
        self.assertTrue(self.call("history")["decisions"][0]["open_support"])

    def test_invalid_encoding_cannot_be_accepted_on_its_own_terms(self):
        p = json.loads(load("triangle"))
        p["checks"][2]["problem"] = {"variables": 3, "clauses": [[1], [-1]], "claim": "unsat"}
        data = self.question("triangle", blob(p), load("witnesses"), load("triangle-goal"))
        self.configure()
        self.admit("triangle", data, "problem or checker differs")
        self.assertEqual(self.call("status")["evidence"], 0)


class Diagnostic(Project):
    project = "synthetic-loss"

    def setUp(self):
        super().setUp()
        source = ROOT / "skills/audit-paper-claims/examples"
        self.inputs = {"study": (source / "transfer.json").read_bytes(), "data": (source / "losses.json").read_bytes(),
                       "protocol": (source / "transfer.md").read_bytes(), "custody": (PILOT / "study-custody.json").read_bytes()}
        self.exhibit = (PILOT / "study-exhibit.json").read_bytes()
        self.register(self.inputs)

    def register(self, inputs):
        self.goals["loss"] = goal("diagnostic", inputs["study"], "Report the case-weighted diagnostic with its subgroup guard.",
                                  "study", inputs, {"audience": "local-review"})
        return self.configure()

    def test_negative_result_supports_the_correct_claim_and_nothing_stronger(self):
        entry = self.admit("loss", {**self.inputs, "exhibit": self.exhibit})
        result = entry["result"]
        self.assertEqual(result["analysis"]["criterion"], "missed")
        self.assertEqual(result["analysis"]["regressions"], ["B"])
        self.assertEqual(result["analysis"]["candidate"], "19/20")
        self.assertEqual(result["analysis"]["group"], "0")
        self.assertEqual(result["uncertainty"]["delete_one_case_delta"]["a"], "-1/30")
        self.assertEqual(result["uncertainty"]["delete_one_case_delta"]["d"], "-1/10")
        self.assertEqual(result["group_sizes"], {"A": 3, "B": 1})
        self.assertEqual(result["rows"][3]["cells"], ["/attempts/0/outcome/d", "/attempts/1/outcome/d"])
        self.assertEqual(result["rows"][3]["delta"], "1/10")
        self.use(entry, "descriptive", target="local-review")
        self.use(entry, "report", "audience")
        for purpose in ("confirm", "adopt", "cause", "premise"):
            self.use(entry, purpose, "supports only", target="local-review")
        fake = json.loads(self.exhibit)
        fake["analysis"]["criterion"] = "met"
        self.admit("loss", {**self.inputs, "exhibit": blob(fake)}, "rebuild the table")
        for name, edit, error in (
                ("study", lambda d: d["claims"]["decision"].update(text="The revision is confirmed."), "wording"),
                ("custody", lambda d: d["permission"].update(audience="external"), "approval"),
                ("custody", lambda d: d["split"]["evaluation"].reverse(), "source roster"),
                ("custody", lambda d: d["looks"].clear(), "exposure"),
                ("custody", lambda d: d["attempts"].pop(), "every assignment"),
                ("custody", lambda d: d.update(window=[10, 13]), "in-window"),
                ("data", lambda d: d["attempts"][1]["outcome"].pop("d"), "roster"),
                ("data", lambda d: d["attempts"][1]["outcome"].update(d="1.00"), "wording")):
            with self.subTest(field=name, reason=error):
                body = json.loads(self.inputs[name])
                edit(body)
                changed = {**self.inputs, name: blob(body)}
                self.assertIn(entry["evidence"], self.register(changed)["open"])
                self.admit("loss", {**changed, "exhibit": self.exhibit}, error)
        self.assertEqual(self.register(self.inputs)["open"], {})
        self.use(entry, "report", target="local-review")
        self.assertEqual(self.call("status")["decisions"], 2)


class Judgment(Project):
    def setUp(self):
        super().setUp()
        self.start = int(time.time())
        self.files = {"window": blob({"start": self.start, "end": self.start + 600, "environment": "local-synthetic"}),
                      "build": (S / "reservations.py").read_bytes()}
        self.goals["journey"] = goal("observation", self.files["build"], "Observe the six synthetic reservation tasks.",
                                     "journey", self.files, {})
        self.configure()

    def key(self, label):
        key = self.root / label
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-C", "fixture", "-N", "", "-f", key],
                       timeout=15, check=True)
        self.reviewers["editor"] = key.with_suffix(".pub").read_text().split()[1]
        return key

    def sign(self, key, row):
        return subprocess.run(["ssh-keygen", "-Y", "sign", "-n", "nyestack-review-v1", "-f", key],
                              input=blob(row) + b"\n", capture_output=True, timeout=15, check=True).stdout

    def test_operational_window_dissent_basis_and_key_rotation(self):
        observation = self.admit("journey", self.files)
        self.assertEqual(observation["result"]["effects"]["retry_writes"], 0)
        self.use(observation, "observed")
        self.use(observation, "health", "supports only")
        key = self.key("one")
        support = {"journey": {"claim_sha256": observation["claim"], "module": None, "relation": "exact"}}
        basis = {"type": "nyestack-review-basis-v1", "question": "Is retry feedback clear enough for the internal brief?",
                 "evidence": {"journey": observation["evidence"]}}
        review = self.goals["brief"] = goal("review", blob(basis), basis["question"], "review", {},
                                           {"purpose": "internal-brief"}, "editor", support)
        self.configure()
        row = {"type": "nyestack-judgment-v1", "claim": C["claim_id"](review["claim"]), "subject": digest(blob(basis)),
               "purpose": "internal-brief", "reviewer": "editor", "decision": "Include the retry limitation",
               "basis": "A repeated operation recovers its prior receipt", "dissent": ["Still needs a user study"],
               "limitations": "Local synthetic task. No evidence of end-user preference.", "expires": self.start + 1200}
        pack = {"review": blob(row), "signature": self.sign(key, row), "subject": blob(basis)}
        self.admit("brief", {**pack, "review": blob(dict(row, dissent=[]))}, "signature mismatch")
        self.admit("brief", {**pack, "subject": blob(dict(basis, evidence={}))}, "independently replayed evidence")
        old = dict(row, expires=self.start)
        self.admit("brief", {**pack, "review": blob(old), "signature": self.sign(key, old)}, "current review")
        signed = self.admit("brief", pack)
        self.assertEqual(signed["result"]["review"]["dissent"], row["dissent"])
        self.use(signed, "review", target="internal-brief")
        self.use(signed, "review", "purpose")
        for purpose in ("execute", "premise", "observed", "launch"):
            self.use(signed, purpose, "supports only")
        with patch("time.time", return_value=self.start + 601):
            state = API["State"](API["Ledger"](self.store))
            self.assertIn("expired", state.problems[observation["evidence"]])
            self.assertIn("Premise", state.problems[signed["evidence"]])
            self.assertTrue(state.history()[-1]["open_support"])
        fresh = self.key("two")
        self.assertEqual(list(self.configure()["open"]), [signed["evidence"]])
        self.admit("brief", pack, "signature mismatch")
        corrected = self.admit("brief", {**pack, "signature": self.sign(fresh, row)})
        self.use(corrected, "review", target="internal-brief")
        self.assertEqual(self.call("status")["decisions"], 3)


class Binding(Project):
    def test_exact_new_cases_are_transferable_but_changed_bytes_or_wrong_skill_are_held(self):
        name = "prove-extremal-bounds"
        examples = S / "instance_checks.py"
        outputs = S / "outputs.py"

        def cli(tool, *args, fail=None):
            p = subprocess.run([sys.executable, "-IB", tool, *args], cwd=self.root, text=True,
                               capture_output=True, timeout=20)
            if fail:
                self.assertEqual(p.returncode, 2, p.stdout[:200])
                self.assertIn(fail, p.stderr)
                return
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)

        original = cli(examples, "example", name)
        request = dict(original["instances"], inputs=[[3], [7], [9]])
        # Independent enumeration of legal bit masks, including the closing edge.
        expected = []
        for n, in request["inputs"]:
            valid = [bits for bits in product((0, 1), repeat=n)
                     if all(not (bits[i] and bits[i-1]) for i in range(n))]
            best = max(map(sum, valid))
            expected.append({"n": n, "fractional": str(Fraction(n, 2)), "upper": n // 2, "optimum": best,
                             "construction": list(range(0, best * 2, 2)), "legal": True, "all_even_legal": False})
        files = {"instances": blob(request), "answers": blob(expected)}
        base = ["check", name, "--instances", self.write("instances", files["instances"]), "--expect",
                digest(files["instances"]), "--answers", self.write("answers", files["answers"])]
        self.assertEqual(cli(examples, *base)["count"], 3)
        self.write("answers", blob(expected[::-1]))
        cli(examples, *base, fail="answers[0]")
        self.goals["cycles"] = goal("finite", files["instances"], "For the named odd cycles return the enumerated maximum.",
                                    "instances", {"instances": files["instances"]}, {"skill": name})
        self.configure()
        self.admit("cycles", dict(files, answers=blob(expected[::-1])), "answers[0]")
        entry = self.admit("cycles", files)
        self.use(entry, "bounded")
        common = ["--store", self.store, "--expect-policy", self.policy, "--evidence", entry["evidence"]]
        draft = cli(outputs, "propose", *common, "--skill", name, "--purpose", "bounded")
        cli(outputs, "propose", *common, "--skill", "compare-algebraic-structures", "--purpose", "bounded",
            fail="registered route")
        cli(outputs, "propose", *common, "--skill", name, "--purpose", "premise", fail="authorized use")
        policy = blob(draft["binding"])
        check = ["verify", *common, "--binding", self.write("approved", policy), "--expect-binding", digest(policy),
                 "--artifact", self.root / "answers", "--target", "independent"]
        self.assertEqual(cli(outputs, *check)["result"], "replayed")
        self.write("answers", files["answers"] + b"\n")
        cli(outputs, *check, fail="exact bytes")
        self.write("approved", policy + b" ")
        cli(outputs, *check, fail="pinned controller bytes")
        self.assertEqual(self.call("status")["decisions"], 1)

    def test_wrong_specialist_outcome_or_wrong_shard_is_not_a_positive_fact(self):
        for name, method in (("check-field-reconstruction", "specialist"), ("design-algorithms", "system")):
            if method == "system":
                contract, safe, bad = run_path(str(ROOT / "skills" / name / "scripts/check.py"))["example"]()
                files = {"contract": blob(contract), "facts": blob(safe)}
                wrong = {**files, "facts": blob(bad)}
                subject = "contract"
                role, purpose = "finite", "bounded"
            else:
                problem = (ROOT / "skills" / name / "examples/example.json").read_bytes()
                report, _ = run_path(str(S / "tool_replay.py"))["compute"](name, problem)
                self.assertEqual(report["result"], "violated")
                files = {"problem": problem, "report": blob(report)}
                wrong = {**files, "report": blob(dict(report, result="passed"))}
                subject = "problem"
                role, purpose = "observation", "report"
            self.goals[name] = goal(role, files[subject], f"Record the actual check for {name}.", method,
                                    {subject: files[subject]}, {"skill": name})
            self.configure()
            self.admit(name, wrong, fail="NYE-USE-01")
            accepted = self.admit(name, files)
            self.use(accepted, "premise", fail="supports only")
            result = self.use(accepted, purpose)
            if role == "observation":
                self.assertEqual(result["record"]["restrictions"]["outcome"]["result"], "violated")

    def test_site_reweighting_changes_the_sign_and_degenerate_designs_are_refused(self):
        f = run_path(str(ROOT / "skills/stress-test-generalization/scripts/example.py"))["evaluate"]
        observed = f()
        self.assertEqual(observed["tie_at_B"], "1/4")
        self.assertEqual(observed["observed_excess"], "-3/50")
        self.assertEqual(observed["balanced_excess"], "1/10")
        self.assertEqual(f([(30, 6, 3), (10, 1, 4)])["observed_excess"], "0")
        self.assertEqual(f([(10, 2, 1), (10, 1, 4)])["observed_excess"], "1/10")
        for invalid in ([(10, 2, 1), (10, 2, 1)], [(0, 0, 1), (10, 1, 4)], [(3, True, 2), (2, 1, 0)]):
            with self.assertRaises(ValueError):
                f(invalid)

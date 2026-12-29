"""Structural discovery never substitutes a proposal for proof, permission or a receiving use."""

from copy import deepcopy
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/engineering-mode/scripts"
sys.path[:0] = [str(SCRIPTS), str(ROOT / "tests")]

import check_science_frontier as science  # noqa: E402
from engine_io import Refusal, decode, encode, key, sha  # noqa: E402
import frontier_plan  # noqa: E402
import proof_clients  # noqa: E402
import proof_explore  # noqa: E402
import proof_optional  # noqa: E402
import proof_shapes  # noqa: E402
import proof_structures  # noqa: E402
from proof_catalog import Library  # noqa: E402
from test_frontier import structural_tools, submit  # noqa: E402


class IndexedQuestions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = Library()
        cls.data = cls.lib.table("research-questions.json")
        cls.optional = proof_explore.optional_index(cls.lib)

    @classmethod
    def tearDownClass(cls):
        cls.lib.recheck()

    def explore(self, **kwargs):
        return proof_explore.explore(self.lib, **kwargs)

    def test_projection_reconciles_repeated_roots_and_preserves_bytes(self):
        laws, rows, edges = proof_shapes.load_projection(self.lib)
        roots = {k: proof_shapes.body(v) for k, v in rows.items()}
        name = laws["trace-compilation"]["name"]
        full = dict(declarations=roots, dependencies=edges)
        extra = dict(declarations={name: deepcopy(roots[name])}, dependencies={name: edges[name]})
        index = proof_shapes.projection(self.lib, [full, extra])
        expected = self.lib.asset("skills/engineering-mode/references/proof-shapes.json")
        self.assertEqual(proof_shapes.render(index), expected)
        with self.assertRaisesRegex(ValueError, "declarations"):
            proof_shapes.projection(self.lib, [extra])
        extra["declarations"][name]["conclusion"] = "False"
        with self.assertRaisesRegex(ValueError, name):
            proof_shapes.projection(self.lib, [full, extra])
        extra["declarations"][name] = roots[name]
        extra["dependencies"][name] = [name]
        with self.assertRaisesRegex(ValueError, name):
            proof_shapes.projection(self.lib, [full, extra])
        with self.assertRaisesRegex(ValueError, name):
            proof_shapes.projection(self.lib, [dict(full, dependencies={**edges, name: [name]})])

    def test_rebuild_requires_approval_before_writing_any_rows(self):
        command = [sys.executable, "-IB", str(SCRIPTS / "proof_library.py"), "rebuild-signatures",
                   "--lean", "missing", "--pin", self.lib.release, "--tool-pin", "0" * 64]
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 1)
        self.assertIn("trust", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_changed_declaration_metadata_holds_lookup(self):
        lib = Library()
        name = "NyeStack.TraceCompilation.iffTrace"
        old = lib.table
        for mode in ("missing", "altered"):
            def replace(asset, change=mode):
                data = old(asset)
                if asset == "proof-shapes.json":
                    roots = data["declarations"]
                    if change == "altered":
                        roots[name]["shape"] = "0" * 64
                    else:
                        del roots[name]
                return data

            lib.table = replace
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, name + ".*NYE-LIB-01"):
                proof_explore.explore(lib, theorem=name)
        lib.recheck()

    def test_direct_reference_traversal_and_filters(self):
        theorem = "NyeStack.TraceCompilation.iffTrace"
        dep = "NyeStack.TraceCompilation.compiled"
        source = self.explore(theorem=theorem)["laws"]["trace-compilation"]
        self.assertIn(dep, source["references"][theorem]["uses"])
        target = self.explore(theorem=dep)["laws"]["trace-compilation"]
        self.assertIn(theorem, target["references"][dep]["used_by"])
        uses = self.explore(uses=dep, theorem=theorem)["laws"]["trace-compilation"]
        self.assertEqual(uses["consumers"], [source["matched"]])
        self.assertFalse(self.explore(uses=theorem, theorem=dep)["laws"])
        self.assertFalse(self.explore(uses="NyeStack.DoesNotExist", theorem=theorem)["laws"])

    def test_exact_related_term_owns_its_binder_filters(self):
        name = "NyeStack.TraceCompilation.iffTrace"
        view = self.explore(theorem=name)
        hit = view["laws"]["trace-compilation"]["matched"]
        self.assertEqual(hit["role"], "related")
        head = proof_shapes.head(hit["signature"]["term"])
        self.assertEqual(self.explore(theorem=name, conclusion=head)["laws"], view["laws"])
        self.assertFalse(self.explore(theorem=name, conclusion=head + "Wrong")["laws"])
        self.assertEqual(self.explore(query=name)["laws"], view["laws"])

    def test_source_identity_precedes_inferred_operations(self):
        rows = self.data["questions"]
        for i, row in rows.items():
            for prefix in ("", row["subject"] + ". "):
                raw = prefix + row["question"]
                with self.subTest(question=i, heading=bool(prefix)):
                    scores = proof_explore.question_scores(raw, proof_explore.searchable(raw), rows)
                    self.assertEqual(scores.get(i), 1000, "Keep the original question ahead of inferred topics.")
                    if prefix:
                        self.assertEqual(list(scores), [i])
        for i in ("B91", "P61", "M27", "M58"):
            row = rows[i]
            self.assertEqual(self.explore(query=row["subject"] + ". " + row["question"])["question_order"], [i])

    def test_require_model_units_and_expose_cross_module_uses(self):
        data = self.lib.table("research-questions.json")
        entries = proof_explore.optional_index(self.lib)
        target = "NyeStack.Adjustment.adjustment"
        adapter = "NyeStack.FiniteClient.recover"
        self.assertIn(adapter, entries[target]["used_by"])
        self.assertIn(target, entries[adapter]["requires"])
        self.assertIn("NyeStack.Conditioning.adjustment", entries[adapter]["excludes"])
        self.assertEqual(entries[adapter]["clients"]["Adjustment"], entries[target]["source"])
        for label in ("C68", "P15", "B37"):
            sample = deepcopy(data)
            del sample["questions"][label]["units"]
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, label + ".*units"):
                proof_explore.validate(self.lib, sample)

    def test_changed_related_proofs_invalidate_search_with_unchanged_law_type(self):
        lib = Library()
        before = proof_shapes.load_signatures(lib)["trace-compilation"]
        lib.entries["trace-compilation"]["related"] = []
        source = lib.entries["trace-compilation"]["law"]["path"]
        self.assertEqual(before["shape"], lib.modules[source]["exports"][before["name"]]["shape"])
        with self.assertRaisesRegex(ValueError, r"proof-shapes\.json\.laws\.trace-compilation: NYE-LIB-01 "
                                    r".*replay trace-compilation --signatures.*explore --overview"):
            proof_shapes.load_signatures(lib)
        lib.recheck()

    def test_preserved_source_and_anchor_links(self):
        anchors = proof_explore.validate(self.lib, self.data)
        questions = self.data["questions"]
        self.assertEqual(len(questions), 320)
        self.assertEqual(len({row["question"] for row in questions.values()}), 319)
        self.assertEqual(len(anchors), 40)
        clients = {i for c in self.optional.values() if c["role"] in ("law", "application") for i in c["questions"]}
        self.assertFalse({i for i in anchors if not questions[i]["links"]} - clients)
        changed = deepcopy(self.data)
        changed["questions"]["M30"]["question"] += " with a finite carrier"
        with self.assertRaisesRegex(ValueError, "restore|Restore"):
            proof_explore.validate(self.lib, changed)
        changed = deepcopy(self.data)
        changed["questions"]["M30"]["structures"].append("unregistered")
        with self.assertRaisesRegex(ValueError, "M30"):
            proof_explore.validate(self.lib, changed)

    def test_model_assessments_keep_the_user_obligation_open(self):
        summary = self.explore(summary=True)
        self.assertEqual(summary["model_reviews"], {"exact_model": 32, "restricted_case": 8})
        for i, status in [("M07", "exact_model"), ("C22", "restricted_case"), ("M68", "restricted_case")]:
            view = self.explore(question=i)
            self.assertEqual(view["status"], "open")
            review = view["questions"][i]["review"]
            self.assertEqual(review["status"], status)
            self.assertTrue(review["residual"] and review["declarations"])
        other = self.data["questions"]["M07"]["review"]["declarations"][0]
        for field, bad in [("status", "admitted"), ("residual", " "), ("declarations", []),
                           ("declarations", [other]), ("declarations", [other, other])]:
            changed = deepcopy(self.data)
            changed["questions"]["M68"]["review"][field] = bad
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, r"M68\.review.*NYE-MAP-01"):
                proof_explore.validate(self.lib, changed, self.optional)
        changed = deepcopy(self.data)
        del changed["questions"]["M07"]["review"]
        with self.assertRaisesRegex(ValueError, "M07.*assessment"):
            proof_explore.validate(self.lib, changed, self.optional)

    def test_asking_is_not_a_receipt(self):
        result = self.explore(query=self.data["questions"]["M30"]["question"], have=["monotone-map"])
        self.assertEqual(result["status"], "open")
        self.assertEqual(result["question_order"], ["M30"])
        law = result["laws"]["arbitrary-meets"]
        self.assertIn("arbitrary-meets", law["unreported"])
        self.assertNotIn("monotone-map", law["unreported"])
        self.assertIn("monotone-map", law["requires"])
        self.assertEqual(law["status"], "requires-replay-and-application")
        self.assertIn("M30", law["waiting"])
        self.assertNotIn("receipt", result)
        both = self.explore(query=self.data["questions"]["M07"]["question"])
        self.assertEqual(set(both["question_order"]), {"M07", "C19"})
        self.assertNotEqual(both["questions"]["M07"]["reference"], both["questions"]["C19"]["reference"])

    def test_ordered_heads_multiplicity_and_structure(self):
        head = "NyeStack.Sequents.LK"
        good = self.explore(conclusion=head, binder=["1=" + head], symbol=[head, head])
        self.assertIn("cut-elimination", good["laws"])
        self.assertIn("M05", good["question_order"])
        self.assertEqual(self.explore(conclusion=head, binder=["0=" + head])["law_count"], 0)
        self.assertEqual(self.explore(conclusion=head, symbol=[head] * 3)["law_count"], 0)
        with self.assertRaisesRegex(ValueError, "binder"):
            self.explore(binder=["-1=Eq"])
        forward = self.explore(structure="invariant", law="invariant-transfer", limit=32)
        self.assertIn("C22", forward["questions"])
        self.assertIn("B21", forward["questions"])
        self.assertIn("loss", forward["structures"]["invariant"])

    def test_optional_route_distinguishes_the_proof_used(self):
        by_lemma = self.explore(uses=science.RATIO)
        self.assertIn(science.TRANSFER, by_lemma["clients"])
        self.assertNotIn(science.DIRECT, by_lemma["clients"])
        direct = self.explore(theorem=science.DIRECT)["clients"][science.DIRECT]
        self.assertIn(science.RATIO, direct["excludes"])
        self.assertIn(science.ENERGY, direct["requires"])
        self.assertEqual(direct["status"], "requires-separate-provider-and-application")

    def test_unapproved_profile_and_source_fail_closed(self):
        spec = proof_optional.profile(self.lib)["modules"]["AffineTent"]
        code = self.lib.asset("skills/engineering-mode/references/advanced-affinetent.md")
        with self.assertRaisesRegex(ValueError, "NYE-OPTION"):
            proof_optional.unpack(code + b"\x60\x60\x60", spec, "AffineTent")
        with self.assertRaisesRegex(ValueError, "NYE-OPTION"):
            proof_optional.unpack(code, dict(spec, sha256=key("changed")), "AffineTent")
        with self.assertRaisesRegex(ValueError, "NYE-OPTION"):
            proof_optional.unpack(code, dict(spec, imports=[]), "AffineTent")
        rejected = subprocess.run([sys.executable, "-IB", SCRIPTS / "proof_optional.py", "replay",
                                   "--root", ROOT, "--lean", sys.executable, "--pin", key("wrong"),
                                   "--tool-pin", key("none"), "--objects-pin", key("absent")],
                                  capture_output=True, timeout=30)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn(b"permission", rejected.stderr)
        self.assertNotIn(b"Traceback", rejected.stderr)

    def test_dependent_types_reject_future_indices(self):
        shape = deepcopy(self.optional[science.ENERGY]["signature"])
        shape["arguments"][0]["term"] = 1
        with self.assertRaisesRegex(ValueError, "arguments"):
            proof_shapes.validate(shape, science.ENERGY, "provider")


class Abstraction(unittest.TestCase):
    def setUp(self):
        self.lib = Library()
        self.addCleanup(self.lib.recheck)
        sig = [dict(result=0, args=[]) for _ in range(4)]
        sig += [dict(result=1, args=[0, 0]), dict(result=1, args=[0]), dict(result=1, args=[])]
        self.document = dict(schema=proof_structures.SCHEMA, provider=self.lib.release, signature=sig,
                             examples=[self.case("one", 0), self.case("two", 1)],
                             probes=[self.case("independent", 2), self.case("failed", 2, 3), self.case("table", 0)])

    def case(self, name, index, second=None):
        spec = dict(observable=key("reachable"), units=key("steps"), domain=key("machine"),
                    assumptions=key("fixed transition"), direction="forward", error=0)
        return dict(reference=key(name), profile=spec, goal=[4, [index], [index]],
                    ports=[[5, [index]], [5, [second if second is not None else index]]])

    def test_shared_witness_and_lookup_table(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp).resolve() / "examples.json"
            data = encode(self.document)
            path.write_bytes(data)
            cmd = [sys.executable, "-IB", SCRIPTS / "proof_library.py", "generalize", "--task", path, "--pin", sha(data)]
            result = decode(subprocess.check_output(cmd, timeout=60), "reader")
            self.assertEqual(result["state"], "inventory")
            path.write_bytes(data + b" ")
            stale = subprocess.run(cmd, capture_output=True, timeout=60)
            self.assertNotEqual(stale.returncode, 0)
            self.assertNotIn(b"Traceback", stale.stderr)
        plan = result["abstraction"]
        self.assertEqual(plan["source"], key(self.document))
        self.assertEqual(plan["state"], "proposal")
        self.assertEqual(plan["reason"], "requires-proof")
        self.assertNotIn("receipt", plan)
        self.assertTrue(all(len(row["arguments"]) == 1 for row in plan["recovery"]))
        ok, bad, table = plan["probes"]
        self.assertTrue(ok["matches"] and not ok["repeats_input"])
        self.assertFalse(bad["matches"])
        self.assertEqual(bad["mismatch"], "port[1]")
        self.assertTrue(table["matches"] and table["repeats_input"])
        self.assertGreater(plan["symbols"]["bindings"], 0)

    def test_no_witness_inference_from_an_existential_or_unbounded_claim_from_a_bound(self):
        draft = self.document
        for row in draft["examples"]:
            row["goal"] = [6]
        result = proof_structures.propose(draft, self.lib.release)
        self.assertEqual(result["reason"], "constant-goal")
        self.assertEqual(result["missing_arguments"], [0])
        draft["examples"][0]["profile"]["assumptions"] = key("finite horizon only")
        result = proof_structures.propose(draft, self.lib.release)
        self.assertEqual(result["reason"], "context-adapter")
        self.assertEqual(result["probes"][0]["context_changes"], ["assumptions"])
        draft["examples"][0]["goal"] = [2]
        with self.assertRaisesRegex(Refusal, "sort"):
            proof_structures.propose(draft, self.lib.release)

    def test_same_goal_new_witness_and_repeated_probe(self):
        draft = self.document
        draft["examples"][1]["ports"][1] = [5, [2]]
        draft["probes"] = [self.case("change", 0, 2), self.case("repeat", 0, 2), self.case("held", 2)]
        result = proof_structures.propose(draft, self.lib.release)
        self.assertEqual(result["missing_arguments"], [1])
        self.assertTrue(all(row["matches"] and not row["repeats_input"] for row in result["probes"]))
        self.assertEqual([row["repeats_goal"] for row in result["probes"]], [True, True, False])
        self.assertEqual([row["repeats_probe"] for row in result["probes"]], [False, True, False])

    def test_repeated_false_sharing_and_types(self):
        draft = self.document
        draft["examples"][1]["ports"][1] = [5, [2]]
        result = proof_structures.propose(draft, self.lib.release)
        self.assertEqual(result["reason"], "extra-bindings")
        self.assertEqual(result["missing_arguments"], [1])
        draft["probes"][1]["reference"] = draft["examples"][0]["reference"]
        with self.assertRaisesRegex(Refusal, "reference"):
            proof_structures.propose(draft, self.lib.release)
        draft["examples"][1]["ports"] = []
        with self.assertRaisesRegex(Refusal, "ports"):
            proof_structures.propose(draft, self.lib.release)


class LeanHandoff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lib = Library()
        cls.row = proof_explore.optional_index(cls.lib)[science.TRANSFER]["signature"]

    @classmethod
    def tearDownClass(cls):
        cls.lib.recheck()

    def setUp(self):
        structural_tools(self)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.root.chmod(0o700)

    def request(self, epoch=2):
        tools = {tool: key(["fixture", tool]) for tool in ("lean", "leanchecker")}
        return science.fixture(self.lib.release, tools, epoch,
                               {science.ENERGY, science.MASS, science.BRIDGE, science.RATIO, science.TRANSFER},
                               science.TRANSFER)

    def compile(self, request):
        result = proof_clients.compile_requests(self.lib, request)
        self.assertEqual(result["authority"], "none")
        self.assertEqual(result["source"], key(request))
        self.assertEqual(result["manifest_digest"], key(result["manifest"]))
        return result["manifest"]

    def offer(self, task):
        doc = self.compile(task)
        plan, _, _ = frontier_plan.prepare(doc, self.lib.release)
        orders = plan["projection"]["clients"][key(["request", science.TRANSFER])]
        return next(row for row in orders["offers"] if row["method"] == key("selected"))

    def test_distinct_binders_of_the_same_scalar_type(self):
        task = self.request()
        rows = task["manifest"]["view"]["current"]
        rows["methods"][2]["body"]["ports"] = [dict(name=science.ENERGY, part=0)]
        same = rows["evidence"][4]["body"]
        same["goal"] = dict(name=science.ENERGY, part=0)
        self.assertTrue(self.offer(task)["ready"])
        same["goal"]["part"] = 3
        self.assertFalse(self.offer(task)["ports"][0]["live"])
        same["goal"]["part"] = True
        with self.assertRaisesRegex(Refusal, "binder"):
            self.compile(task)

    def test_local_signatures_respect_nested_scope_and_reserved_exports(self):
        def project(name, term):
            source = dict(name=name, arguments=[], universes=[], conclusion="local", term=term)
            task = self.request()
            task["external"][name] = dict(source=key("local"), signature=source)
            task["manifest"]["view"]["current"]["clients"][1]["goal"] = science.ref(name)
            return self.compile(task)

        good = ["∀explicit", "Nat", ["let", "Nat", "$0", ["Eq", "Nat", "$0", "$1"]]]
        project("Receiver.Local", good)
        with self.assertRaisesRegex(Refusal, "provider declarations"):
            project("NyeStack.Deduction.valid", good)
        for bad in ("$4", ["∀explicit", "$0", "$0"], ["let", "Nat", "$0", "$0"],
                    ["λimplicit", "Nat", "$1"], ["λexplicit", "Nat", "$00"], ["∀explicit", "$0"]):
            with self.subTest(term=bad), self.assertRaisesRegex(ValueError, "binder|bound variable"):
                project("Receiver.Bad", bad)

    def test_source_change_requires_a_new_identity(self):
        def local(group, epoch, version):
            task = self.request(epoch)
            manifest = task["manifest"]
            raw = manifest["view"]["current"]
            name = "Receiver.NewProof"
            task["external"][name] = dict(source=key(["source", version]), signature=dict(self.row, name=name))
            where = {"method": (raw["methods"][2]["body"], "conclusion"),
                     "evidence": (raw["evidence"][4]["body"], "goal"),
                     "client": (raw["clients"][1], "goal"), "supplier": (manifest["library"][0], "pattern")}
            row, part = where[group]
            row[part] = science.ref(name)
            doc = self.compile(task)
            self.assertEqual(doc["view"]["current"]["methods"][2]["body"]["record"],
                             raw["methods"][2]["body"]["record"])
            return doc

        for role in ("client", "evidence", "supplier", "method"):
            with self.subTest(role=role):
                db = self.root / role
                before = local(role, 2, 1)
                parent = submit(db, before)["cut"]
                new = local(role, 3, 2)
                self.assertNotEqual(key(before), key(local(role, 2, 2)))
                with self.assertRaisesRegex(Refusal, "version|questions.context"):
                    submit(db, new, parent)
                self.assertNotEqual(submit(db, local(role, 3, 1), parent)["cut"], parent)

    def test_unavailable_premise_unsupported_cycle_and_revocation(self):
        task = self.request()
        snapshot = task["manifest"]["view"]["current"]
        item = snapshot["evidence"][2]["body"]
        self.assertTrue(self.offer(task)["ready"])
        item["state"] = "withdrawn"
        self.assertFalse(self.offer(task)["ready"])
        item["earlier"] = [snapshot["evidence"][4]["body"]["version"]]
        with self.assertRaisesRegex(Refusal, "before"):
            self.compile(task)
        item["earlier"] = []
        snapshot["methods"][0]["reader"] = key("revoked")
        with self.assertRaisesRegex(Refusal, "unauthorized"):
            self.compile(task)

    def test_counts_bounds_and_existence_stay_separate(self):
        for change in (dict(observable=key("path count")), dict(assumptions=key("through ten")),
                       dict(observable=key("a usable witness")), dict(direction="reverse")):
            task = self.request()
            receiver = task["manifest"]["view"]["current"]["clients"][1]
            receiver["profile"] = dict(receiver["profile"], **change)
            self.assertEqual(self.offer(task)["reason"], "different-receiver-contract")
        task = self.request()
        task["manifest"]["view"]["current"]["clients"][1]["budget"] = 0
        self.assertFalse(self.offer(task)["ready"])

    def progress_request(self, *, same_context=False, **dispatch):
        task = self.request(epoch=1)
        doc = task["manifest"]
        view = doc["view"]
        # A separately bound question depends on the same operation. Retain
        # both sets of uses and a single method per plan, even for equal goals.
        different = key("second investigation")
        other = deepcopy(view["current"]["clients"][1])
        other["external"] = different
        view["current"]["clients"].append(other)
        doc["questions"][different] = deepcopy(doc["questions"][view["current"]["clients"][1]["external"]])
        if not same_context:
            doc["questions"][different]["context"] = key("new context")
        doc["dispatch"].update(dispatch)
        held = self.compile(task)
        db = self.root / "search.db"
        saved = submit(db, held)
        targets = {}
        for client in held["view"]["current"]["clients"]:
            n = client["external"]
            targets[n] = dict(questions=["M48", "M56"], investigation=key([n, "owner"]), kind="conditional",
                              request=key([n, "request"]), goal=key([n, "claim"]),
                              search=key([client["goal"], held["questions"][n]]))
        request = dict(schema="nyestack.proof-progress/1", provider=self.lib.release, targets=targets,
                       frontier={k: saved[k] for k in ("cut", "revision")}, project=None, replay=dict(slots=2, pending=0))
        return db, request

    def test_shared_context_does_not_require_translation(self):
        import proof_progress
        db, request = self.progress_request(same_context=True)
        result = proof_progress.progress(self.lib, request, db, None)["frontier"]
        self.assertTrue(any(g["reported_investigations"] == 2 for g in result["waiting"].values()))
        self.assertEqual(result["opportunities"], [])

    def test_assignable_leases_follow_the_relay(self):
        from unittest.mock import patch
        import frontier
        import frontier_store
        import proof_progress

        grants = {actor: dict(host="one", slots=2) for actor in ("local", "other")}
        db, request = self.progress_request(workers=grants, capacity=12, per_host=1, max_attempts=1)
        snap = request["frontier"]

        def estimate():
            return proof_progress.progress(self.lib, request, db, None)["replay"]["suggested_additional_leases"]

        def pull(worker, index):
            message = frontier.request(snap["cut"], key([worker, index]), self.lib.release)
            return frontier_store.exchange(db, worker, message, self.lib.release)["state"]

        with frontier_store.transaction(db) as conn:
            stats = frontier_store.summary(conn)
            now = frontier_store.current(conn)["clock"]
        self.assertGreater(stats["jobs"], 1)
        with patch("frontier_store.time.time") as clock:
            for i in range(stats["jobs"]):
                clock.return_value = now
                self.assertEqual(estimate(), 1)
                self.assertEqual(pull("local", i), "assigned")
                snap["revision"] += 1
                if i == 0:
                    self.assertEqual(estimate(), 0)
                    self.assertEqual(pull("other", i), "busy")
                with frontier_store.transaction(db) as conn:
                    now = frontier_store.one(conn, "SELECT max(expires) FROM reservations")[0]
            clock.return_value = now
            self.assertEqual(estimate(), 0)
            self.assertEqual(pull("local", "expired"), "incomplete")

    def test_history_reopens_changed_snapshot_with_identical_request(self):
        from unittest.mock import patch
        import destination
        import proof_progress

        # Exercise only history presentation. The project ledger checks are separate.
        view = self.request()["manifest"]["view"]
        external = view["current"]["clients"][0]["external"]
        app = {k: view[k] for k in ("run", "consumer", "purpose", "provider")}
        app.update({k: view["current"][k] for k in ("head", "epoch", "acquisition")})
        app.update(engine=view["theory"], external=external, goal=key("goal"), request=key("request"),
                   origin="v1", version="v3", needs=["v1", "v1"], affirmative=False, evidence=key("evidence"),
                   artifact=key("artifact"), application=key("application"), derivation=key("derivation"))
        status = dict(applications={"path": app}, retired=False, open_support={})
        links = [dict(operation="op", path="path", entry=key(app), request=app["request"])]
        source = dict(token=key("tip"), policy=key("policy"), links=links)

        def present(snapshot):
            row = dict(goal=app["goal"], request=app["request"], history=[])
            with patch.object(proof_progress, "project_tip"), patch.object(
                    destination, "report", return_value={"applications": {"op": status}}):
                proof_progress.applications(None, source, {external: row}, self.lib.release, snapshot)
            return row["history"][0]

        self.assertEqual(present(view)["action"], "fresh-read-required")
        self.assertEqual(present(None)["action"], "fresh-read-required")
        for field in ("run", "consumer", "purpose", "theory", "epoch", "head", "acquisition"):
            changed = deepcopy(view)
            owner = changed if field in changed else changed["current"]
            owner[field] = 3 if field == "epoch" else key("changed")
            record = present(changed)
            self.assertTrue(record["same_request"] and record["historical_only"])
            self.assertFalse(record["same_snapshot"] or record["affirmative"])
            self.assertEqual(record["needs"], ["v1", "v1"])
            self.assertEqual(record["action"], "reopen", field)

    def test_roster_limits_each_worker_even_with_spare_global_capacity(self):
        import frontier
        import frontier_store
        import proof_progress

        grants = {worker: dict(host=worker, slots=1) for worker in ("left", "right")}
        db, request = self.progress_request(workers=grants, capacity=12, per_host=12)
        request["replay"]["slots"] = 12
        snap = request["frontier"]
        for i, (worker, expected, state) in enumerate(
                [("left", 2, "assigned"), ("left", 1, "busy"), ("right", 1, "assigned"), ("right", 0, "busy")]):
            report = proof_progress.progress(self.lib, request, db, None)
            self.assertEqual(report["replay"]["suggested_additional_leases"], expected)
            msg = frontier.request(snap["cut"], key([worker, i]), self.lib.release)
            self.assertEqual(frontier_store.exchange(db, worker, msg, self.lib.release)["state"], state)
            if state == "assigned":
                snap["revision"] += 1

    def test_waiting_uses_capacity_and_recovery(self):
        import proof_progress
        db, request = self.progress_request()
        result = proof_progress.progress(self.lib, request, db, None)
        self.assertEqual(result["authority"], "none")
        self.assertEqual(result, proof_progress.progress(self.lib, request, db, None))
        discovery = result["frontier"]
        self.assertEqual(discovery["verification"]["state"], "incomplete")
        self.assertEqual(result["replay"]["suggested_additional_leases"], 1)
        self.assertTrue(discovery["opportunities"])
        for item in discovery["opportunities"]:
            self.assertTrue(item["requires_translation"])
            self.assertEqual(item["reported_investigations"], 2)
            self.assertEqual(len(item["distinct_groups"]), 2)
        request["replay"]["pending"] = 2
        self.assertEqual(proof_progress.progress(self.lib, request, db, None)["replay"]["suggested_additional_leases"], 0)
        wrong = deepcopy(request)
        next(iter(wrong["targets"].values()))["search"] = key("different interpretation")
        with self.assertRaisesRegex(Refusal, "projected goal"):
            proof_progress.progress(self.lib, wrong, db, None)
        request["frontier"]["revision"] += 1
        with self.assertRaisesRegex(Refusal, "revision"):
            proof_progress.progress(self.lib, request, db, None)

    def test_private_labels_are_outside_worker_payloads(self):
        task = self.request()
        request = deepcopy(task)
        note = next(iter(request["manifest"]["questions"].values()))
        note["domains"] = ["owner-only domain"]
        first = self.compile(task)
        second = self.compile(request)
        self.assertNotEqual(first, second)
        before = frontier_plan.prepare(first, self.lib.release)[2]
        after = frontier_plan.prepare(second, self.lib.release)[2]
        self.assertEqual(before, after)
        task["manifest"]["library"][0]["pattern"] = science.ref(science.ENERGY)
        public = frontier_plan.prepare(self.compile(task), self.lib.release)[2]
        self.assertNotEqual(before, public)


class CatalogHandoff(unittest.TestCase):
    """Pin the statement used for search separately from a law's role in each entry."""

    @classmethod
    def setUpClass(cls):
        cls.lib = Library()
        cls.data = cls.lib.table("research-questions.json")
        cls.optional = proof_explore.optional_index(cls.lib)
        cls.index = cls.lib.table("proof-shapes.json")
        cls.known = proof_clients.declarations(cls.lib, {})
        cls.reviews = {i: q["review"]["declarations"] for i, q in cls.data["questions"].items() if "review" in q}
        cls.names = sorted({name for group in cls.reviews.values() for name in group})
        cls.roles = {}
        for label, entry in cls.lib.entries.items():
            for role in ("law", "application", "challenge", "related"):
                for ref in entry[role] if role == "related" else [entry[role]]:
                    cls.roles.setdefault(ref["theorem"], {})[label] = role

    @classmethod
    def tearDownClass(cls):
        cls.lib.recheck()

    @classmethod
    def expected(cls, name):
        if name in cls.optional:
            item = cls.optional[name]
            return item["signature"], key([cls.lib.release, item["policy"], name])
        for label, role in cls.roles[name].items():
            if role == "law":
                law = cls.index["laws"][label]
                body = {k: v for k, v in law.items() if k not in ("entry", "shape")}
                return body, key([cls.lib.release, label, law])
        row = {k: v for k, v in cls.index["declarations"][name].items() if k != "shape"}
        return row, key([cls.lib.release, name, row])

    def test_every_core_root_has_one_exact_provider(self):
        self.assertEqual(len(self.roles), 953)
        self.assertEqual(sum(map(len, self.roles.values())), 963)
        self.assertEqual(sorted(self.roles.keys() - self.known.keys())[:8], [])
        self.assertEqual(self.index["version"], 2)
        laws, rows = proof_shapes.load_catalog(self.lib)
        self.assertEqual(laws, self.index["laws"])
        self.assertEqual(rows.keys(), self.roles.keys())
        self.assertEqual(self.index["declarations"].keys(), self.roles.keys() - {r["name"] for r in laws.values()})
        pinned = {r["name"]: r for r in laws.values()} | self.index["declarations"]
        for name, labels in self.roles.items():
            with self.subTest(name=name):
                row, origin = self.expected(name)
                self.assertEqual(row["name"], name)
                self.assertEqual(rows[name], row)
                self.assertEqual(self.known[name], (row, origin))
                for label, role in labels.items():
                    entry = self.lib.entries[label]
                    self.assertEqual(laws[label]["entry"], key(entry))
                    refs = entry[role] if role == "related" else [entry[role]]
                    path = next(r["path"] for r in refs if r["theorem"] == name)
                    source = self.lib.modules[path]["exports"][name]
                    self.assertEqual(pinned[name]["shape"], source["shape"])

    def test_exact_lookup_preserves_each_role_and_original_law(self):
        for name in ("NyeStack.TraceCompilation.compiled", "NyeStack.TraceCompilation.defined",
                     "NyeStack.TraceCompilation.iffTrace", "NyeStack.TraceCompilation.wrongOrder",
                     "NyeStack.Weighted.expectationMix", "NyeStack.Balances.carnot"):
            with self.subTest(name=name):
                view = proof_explore.explore(self.lib, theorem=name)
                labels = self.roles.get(name, {})
                self.assertEqual(view["laws"].keys(), labels.keys())
                self.assertEqual(set(view["clients"]), set() if labels else {name})
                row, _ = self.expected(name)
                for label, role in labels.items():
                    item = view["laws"][label]
                    self.assertEqual(item["signature"], self.index["laws"][label])
                    self.assertEqual(item["matched"], dict(role=role, signature=row))
                if not labels:
                    self.assertEqual(view["clients"][name]["signature"], row)

    def test_challenge_alone_does_not_establish_a_model(self):
        self.assertIn("P09", proof_explore.validate(self.lib, self.data, self.optional))
        challenge = "NyeStack.Balances.ignoringExhaust"
        self.assertEqual(self.optional[challenge]["role"], "challenge")
        self.assertIn("P09", self.optional[challenge]["questions"])
        for label, name in (("P09", challenge), ("C20", "NyeStack.TraceCompilation.wrongOrder")):
            changed = deepcopy(self.data)
            changed["questions"][label]["review"]["declarations"] = [name]
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, label + r"\.review.*NYE-MAP-01"):
                proof_explore.validate(self.lib, changed, self.optional)

    def test_swapping_roles_invalidates_the_law(self):
        lib = Library()
        entry = lib.entries["trace-compilation"]
        entry["application"], entry["challenge"] = entry["challenge"], entry["application"]
        with self.assertRaisesRegex(ValueError, "trace-compilation.*NYE-LIB-01"):
            proof_clients.declarations(lib, {})
        lib.recheck()

    def test_disputed_native_import_is_held(self):
        from unittest.mock import patch

        policy = proof_optional.profile(self.lib)
        imported = proof_optional.suppliers(self.lib, policy)
        name = science.RATIO
        row = imported[name]["signature"]
        display = deepcopy(imported)
        display[name]["signature"]["conclusion"] += " "
        with self.subTest(field="display"), patch.object(proof_optional, "suppliers", return_value=display):
            self.assertEqual(proof_clients.declarations(self.lib, {})[name], self.known[name])
        altered = deepcopy(row)
        altered["arguments"][0]["mode"] = "implicit"
        for field, value in (("arguments", altered["arguments"]), ("term", ["Not", row["term"]])):
            changed = deepcopy(imported)
            changed[name]["signature"][field] = value
            proof_shapes.validate(changed[name]["signature"], name, name)
            with self.subTest(field=field), patch.object(proof_optional, "suppliers", return_value=changed):
                with self.assertRaisesRegex(ValueError, name):
                    proof_clients.declarations(self.lib, {})

    @classmethod
    def task(cls, names):
        # These are requests only. No offers, synthetic approvals or runnable proof jobs.
        tools = {tool: key(["fixture", tool]) for tool in ("lean", "leanchecker")}
        task = science.fixture(cls.lib.release, tools, 1, set(), science.TRANSFER)
        doc = task["manifest"]
        current = doc["view"]["current"]
        template = current["clients"][0]
        note = doc["questions"][template["external"]]
        current.update(evidence=[], methods=[], clients=[])
        doc.update(questions={}, library=[])
        for name in names:
            external = key(["request", name])
            current["clients"].append(dict(template, external=external, goal=science.ref(name)))
            doc["questions"][external] = dict(note, context=key(["context", name]), acceptance=key(["use", name]))
        return task

    def check_handoff(self, task, names, result):
        self.assertEqual(result["authority"], "none")
        self.assertEqual(result["provider"], self.lib.release)
        self.assertEqual(result["source"], key(task))
        self.assertEqual(result["manifest_digest"], key(result["manifest"]))
        self.assertEqual(result["proposal_jobs"], 0)
        self.assertEqual(set(result["records"]), {key(science.ref(n)) for n in names})
        for name in names:
            with self.subTest(name=name):
                ref = science.ref(name)
                row, origin = self.expected(name)
                self.assertEqual(self.known[name], (row, origin))
                pattern = proof_clients.pattern(row, "statement", result["operations"])
                binders = [dict(position=i, name=b["name"], mode=b["mode"], type=b["type"])
                           for i, b in enumerate(row["arguments"])]
                record = dict(reference=ref, origin=origin, signature=key(row), pattern=key(pattern), binders=binders)
                self.assertEqual(result["records"][key(ref)], record)
                external = key(["request", name])
                self.assertEqual(result["manifest"]["questions"][external]["context"],
                                 key([key(["context", name]), [record]]))

    def test_all_reviewed_declarations_reach_handoff(self):
        structural_tools(self)
        self.assertEqual((len(self.reviews), len(self.names)), (40, 53))
        self.assertEqual(len(self.roles.keys() & set(self.names)), 10)
        self.assertEqual(len(self.optional.keys() & set(self.names)), 43)
        for offset in range(0, len(self.names), 12):
            batch = self.names[offset:offset + 12]
            with self.subTest(first=batch[0]):
                task = self.task(batch)
                result = proof_clients.compile_requests(self.lib, task)
                self.check_handoff(task, batch, result)

    def test_public_handoff_with_core_and_optional_roots(self):
        structural_tools(self)
        names = ["NyeStack.Deduction.sound", "NyeStack.Deduction.valid", "NyeStack.TraceCompilation.iffTrace",
                 "NyeStack.TraceCompilation.wrongOrder", "NyeStack.Balances.carnot"]
        task = self.task(names)
        with TemporaryDirectory() as tmp:
            path = Path(tmp).resolve() / "request"
            path.write_bytes(encode(task))
            result = science.call("proof_library", "handoff", "--task", path, "--pin", sha(path.read_bytes()))
        self.assertEqual(result["provider"], self.lib.release)
        self.check_handoff(task, names, result["handoff"])


if __name__ == "__main__":
    unittest.main()

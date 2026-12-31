"""Exercise the Actions checkout and scope decision on real local merge commits without downloading tools."""

import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/formal-examples.yml").read_text()
# Run the workflow's actual shell so a test double cannot drift away from the hosted decision.
SCRIPT = textwrap.dedent(WORKFLOW.split("        id: scope\n", 1)[1]
                        .split("        run: |\n", 1)[1].split("      - name: ", 1)[0])


class FormalPolicyTests(unittest.TestCase):
    """Bind skip decisions to the exact candidate and preserve the expensive proof checks on changes."""

    def checkout(self, path, remove=False):
        """Create a merge with one unrelated, changed or deleted formal input on the second parent."""
        local = tempfile.TemporaryDirectory()
        self.addCleanup(local.cleanup)
        wd = Path(local.name)
        env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}

        def git(*args):
            """Use a fixed local Git author and make no changes outside the disposable repository."""
            return subprocess.check_output(["git", "-c", "user.name=fixture", "-c",
                                            "user.email=fixture@localhost", *args], cwd=wd, env=env, text=True).strip()

        git("init", "-q")
        file = wd / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("initial\n")
        git("add", ".")
        git("commit", "-qm", "base")
        base = git("rev-parse", "HEAD")
        if remove:
            file.unlink()
        else:
            file.write_text("different\n")
        git("commit", "-qam", "head")
        head = git("rev-parse", "HEAD")
        git("checkout", "-q", "--detach", base)
        git("merge", "--no-ff", "-qm", "merge", head)
        candidate = git("rev-parse", "HEAD")
        return wd, {**env, "GITHUB_SHA": candidate, "HEAD_SHA": head, "BASE_SHA": base, "EVENT": "pull_request"}

    def decide(self, wd, env):
        """Capture the decision file as the workflow would and distinguish absence from a clean skip."""
        receipt = wd / "scope.out"
        if receipt.exists():
            receipt.unlink()
        result = subprocess.run(["bash", "-c", SCRIPT], cwd=wd, env={**env, "GITHUB_OUTPUT": str(receipt)},
                                capture_output=True, text=True)
        return result.returncode, receipt.read_text().strip() if receipt.exists() else ""

    def test_scope_distinguishes_real_formal_inputs(self):
        """Deleting or editing any published input selects the proofs; a near-match outside the skill does not."""
        cases = [("skills/verify-contracts/examples/Proof.lean", False, True),
                 ("skills/new-family/references/Proof.lean", False, True),
                 ("unregistered/Other.tla", True, True),
                 ("skills/new-family/references/settings.cfg", True, True),
                 ("skills/new-family/references/Proof.lean.md", False, False),
                 ("skills/engineering-mode/scripts/engine_methods.py", True, True),
                 ("skills/engineering-mode/scripts/method_work.py", False, True),
                 ("skills/engineering-mode/scripts/work_shape.py", True, True),
                 ("skills/engineering-mode/scripts/ranked_search.py", False, True),
                 ("skills/engineering-mode/scripts/ranked_certificate.py", True, True),
                 ("skills/engineering-mode/scripts/work_shape.py.md", False, False),
                 ("tests/check_engine_methods.py", False, True),
                 ("tests/check_method_work.py", True, True),
                 ("tests/check_ranked_search.py", True, True),
                 ("tests/check_observation_cut.py", True, True),
                 ("tests/check_observation_bounds.py", False, True),
                 ("tests/check_formal_comparison.py", True, True),
                 ("tests/check_formal_comparison.py.txt", False, False),
                 ("tests/check_engine_study.py", True, True),
                 ("tests/check_engine_study.py.txt", False, False),
                 ("tests/check_science.py", True, True),
                 ("tests/check_science_frontier.py", False, True),
                 ("tests/check_science_use.py", True, True),
                 ("tests/check_foundation_provider.py", False, True),
                 ("tests/test_foundations.py", True, True),
                 ("tests/test_discovery_ranking.py", False, True),
                 ("tests/test_discovery_study.py", True, True),
                 ("tests/check_discovery.py", True, True),
                 ("skills/engineering-mode/scripts/discovery_probe.py", False, True),
                 ("skills/engineering-mode/references/discovery-lattice.md", False, True),
                 ("tests/test_foundation_docs.py", False, True),
                 ("tests/test_optional_replay.py", False, True),
                 ("skills/engineering-mode/scripts/route.py", True, True),
                 ("skills/engineering-mode/scripts/frontierinputs.py", False, True),
                 ("skills/engineering-mode/references/advanced-inputs.md", True, True),
                 ("skills/engineering-mode/references/advanced-inputs.json", False, True),
                 ("skills/engineering-mode/references/research-questions.json", True, True),
                 ("skills/engineering-mode/references/advanced-demo.md.bak", True, False),
                 ("tests/check_science_use.py.txt", False, False),
                 ("tests/check_foundations.py", True, True),
                 ("tests/check_discrete.py", True, True),
                 ("tests/check_discrete.py.txt", False, False),
                 ("tests/proof_cases.py", False, True),
                 ("tests/proof_cases.py.txt", True, False),
                 ("tests/check_systems.py", True, True),
                 ("tests/check_systems.py.txt", False, False),
                 ("skills/engineering-mode/references/proof-systems.json", True, True),
                 ("skills/engineering-mode/references/proof-systems.json.txt", False, False),
                 ("skills/model-agent-interactions/scripts/check.py", True, True),
                 ("skills/analyze-interaction-networks/scripts/check.py", True, True),
                 ("skills/identify-system-dynamics/scripts/check.py", True, True),
                 ("skills/design-feedback-control/scripts/check.py", True, True),
                 ("skills/verify-robust-control/scripts/check.py", True, True),
                 ("skills/control-statistical-error/scripts/check.py", True, True),
                 ("skills/prove-probabilistic-bounds/scripts/example.py", True, True),
                 ("skills/trace-cascades/examples/problem.json", True, True),
                 ("skills/compose-dynamical-systems/examples/problem.json", True, True),
                 ("tests/check_models.py", True, True),
                 ("tests/check_models.py.txt", False, False),
                 ("skills/engineering-mode/references/proof-models.json", True, True),
                 ("skills/engineering-mode/references/proof-models.json.txt", False, False),
                 ("skills/analyze-dynamical-systems/scripts/check.py", True, True),
                 ("skills/compare-algebraic-structures/scripts/example.py", True, True),
                 ("skills/decompose-representations/scripts/example.py", True, True),
                 ("skills/justify-symmetry-reductions/scripts/example.py", True, True),
                 ("skills/validate-ensemble-sampling/scripts/example.py", True, True),
                 ("skills/validate-equations-of-state/scripts/example.py", True, True),
                 ("skills/validate-rare-event-rates/scripts/example.py", True, True),
                 ("skills/validate-scientific-ml/scripts/balance.py", True, True),
                 ("skills/verify-conservative-discretizations/scripts/example.py", True, True),
                 ("skills/verify-radiative-transfer/scripts/example.py", True, True),
                 ("skills/analyze-stochastic-dynamics/examples/problem.json", True, True),
                 ("tests/check_inference.py", True, True),
                 ("tests/check_inference.py.txt", False, False),
                 ("skills/engineering-mode/references/proof-inference.json", True, True),
                 ("skills/engineering-mode/references/proof-inference.json.txt", False, False),
                 ("skills/identify-causal-effects/scripts/example.py", True, True),
                 ("skills/evaluate-sequential-decisions/scripts/example.py", True, True),
                 ("skills/stress-test-generalization/scripts/example.py", True, True),
                 ("skills/study-generative-models/scripts/example.py", True, True),
                 ("skills/study-data-value/scripts/example.py", True, True),
                 ("skills/study-post-training/scripts/example.py", True, True),
                 ("skills/analyze-orbits-and-recurrence/scripts/example.py", True, True),
                 ("skills/certify-geometric-realizations/scripts/example.py", True, True),
                 ("skills/trace-homological-arguments/scripts/example.py", True, True),
                 ("skills/analyze-geometric-fibers/scripts/example.py", True, True),
                 ("skills/verify-topological-invariants/scripts/example.py", True, True),
                 ("skills/prove-uniform-bounds/scripts/bounds.py", True, True),
                 ("skills/justify-analytic-transforms/scripts/example.py", True, True),
                 ("skills/prove-nonlinear-existence/scripts/example.py", True, True),
                 ("skills/prove-regularity-estimates/scripts/example.py", True, True),
                 ("tests/check_arithmetic.py", True, True),
                 ("tests/check_arithmetic.py.txt", False, False),
                 ("skills/engineering-mode/references/proof-arithmetic.json", True, True),
                 ("skills/engineering-mode/references/proof-arithmetic.json.txt", False, False),
                 ("skills/bound-arithmetic-sums/scripts/example.py", True, True),
                 ("skills/bound-diophantine-approximation/scripts/example.py", True, True),
                 ("skills/audit-sieve-arguments/scripts/example.py", True, True),
                 ("skills/analyze-local-global-obstructions/scripts/example.py", True, True),
                 ("skills/derive-graph-decompositions/scripts/example.py", True, True),
                 ("skills/prove-extremal-bounds/scripts/example.py", True, True),
                 ("skills/prove-communication-bounds/scripts/example.py", True, True),
                 ("skills/prove-circuit-lower-bounds/scripts/example.py", True, True),
                 ("skills/audit-proof-barriers/scripts/example.py", True, True),
                 ("skills/construct-derandomizations/scripts/example.py", True, True),
                 ("tests/check_transfer.py", True, True),
                 ("tests/check_transfer.py.txt", False, False),
                 ("skills/engineering-mode/scripts/proof_schedule.py", True, True),
                 ("skills/engineering-mode/references/proof-transfer.json", True, True),
                 ("skills/engineering-mode/references/proof-transfer.json.txt", False, False),
                 ("skills/engineering-mode/scripts/lint_source.py", True, True),
                 ("skills/verify-atomics/scripts/check.py", False, True),
                 ("skills/verify-memory-safety/scripts/check.py", True, True),
                 ("skills/engineering-mode/references/proof-discrete.json", True, True),
                 ("skills/engineering-mode/references/formal-part-science.json", True, True),
                 ("skills/engineering-mode/references/formal-part-traces.json", False, True),
                 ("skills/engineering-mode/references/formal-part-a.json.txt", False, False),
                 ("skills/engineering-mode/scripts/successor.py", True, True),
                 ("tests/test_target_replay.py", False, True),
                 ("skills/engineering-mode/scripts/proof_library.py", False, True),
                 ("skills/engineering-mode/scripts/proof_catalog.py", True, True),
                 ("skills/engineering-mode/scripts/proof_pack.py", True, True),
                 ("skills/engineering-mode/references/proof-sources.json", False, True),
                 ("skills/engineering-mode/references/proof-foundations.json", True, True),
                 ("skills/engineering-mode/references/proof-foundations.json.bak", False, False),
                 ("skills/engineering-mode/scripts/engine_qualify.py", False, True),
                 ("skills/engineering-mode/scripts/engine_study.py", False, True),
                 ("skills/engineering-mode/scripts/engine_score.py", True, True),
                 ("skills/engineering-mode/scripts/engine_removal.py", False, True),
                 ("skills/engineering-mode/scripts/engine_checkpoint.py", False, True),
                 ("skills/engineering-mode/scripts/engine_cut.py", True, True),
                 ("skills/engineering-mode/scripts/engine_bounds.py", False, True),
                 ("skills/build-with-system-one/formal/Policy.lean", True, True),
                 ("skills/build-with-system-one/formal/Delivery.tla", False, True),
                 ("skills/build-with-system-one/formal/Delivery.cfg", True, True),
                 ("skills/build-with-system-one/scripts/policy.py", False, True),
                 ("skills/build-with-system-one-notes/SKILL.md", False, False),
                 ("tests/check_system_one_proofs.py", False, True),
                 ("tests/test_system_one_proofs.py", True, True),
                 ("tests/test_system_one_enrollment.py", False, True),
                 ("skills/verify-protocol/examples/Fence.cfg", True, True),
                 ("skills/compose-guarantees/references/Startup.lean", True, True),
                 ("skills/compose-guarantees/scripts/predicates.py", False, True),
                 ("skills/design-algorithms/scripts/check.py", False, True),
                 ("skills/design-algorithms/references/Selection.lean", True, True),
                 ("tests/check_selection.py", False, True),
                 ("skills/discover-conjectures/references/Square.lean", True, True),
                 ("skills/discover-conjectures/examples/challenge.json", False, True),
                 ("skills/lift-computational-certificates/references/Ramsey33.lean", True, True),
                 ("tests/check_math_proofs.py", False, True),
                 ("skills/analyze-automata-and-words/references/ResetRoutes.lean", True, True),
                 ("skills/derive-amortized-bounds/references/Sumset.lean", False, True),
                 ("tests/check_tcs_proofs.py", False, True),
                 ("tests/lean_contract.py", False, True),
                 ("skills/bound-inverse-problems/references/Survey.lean", True, True),
                 ("skills/validate-kinetic-closures/references/Kinetic.lean", False, True),
                 ("tests/check_physics_proofs.py", False, True),
                 ("skills/validate-kinetic-closures-notes/SKILL.md", False, False),
                 ("skills/analyze-automata-and-words-notes/SKILL.md", False, False),
                 ("skills/search-formal-proofs/scripts/search.py", False, True),
                 ("skills/prove-arithmetic-reductions/references/Even.lean", True, True),
                 ("tests/check_even_proof.py", False, True),
                 ("skills/verify-relative-consistency/references/Section.lean", True, True),
                 ("tests/check_section_proof.py", False, True),
                 ("tests/check_conjectures.py", False, True),
                 ("tests/check_physics_limits.py", False, True),
                 ("skills/control-renormalization-flows/references/Flow.lean", True, True),
                 ("skills/formalize-mathematics/scripts/export_lean.py", False, True),
                 ("skills/engineering-mode/scripts/science.py", True, True),
                 ("tests/check_science_proofs.py", False, True),
                 ("skills/verify-system-viability/references/Viability.lean", True, True),
                 ("skills/engineering-mode/scripts/resilience.py", True, True),
                 ("skills/compose-dynamical-systems/scripts/check.py", True, True),
                 ("skills/analyze-stochastic-dynamics/scripts/check.py", True, True),
                 ("skills/trace-cascades/scripts/check.py", True, True),
                 ("skills/engineering-mode/examples/resilience.json", True, True),
                 ("skills/engineering-mode/examples/recompute.json", True, True),
                 ("tests/check_viability.py", False, True),
                 ("skills/measure-predictive-complexity/scripts/check.py", True, True),
                 ("skills/test-emergent-mechanisms/scripts/check.py", True, True),
                 ("skills/test-critical-phenomena/scripts/check.py", True, True),
                 ("skills/analyze-nonequilibrium-systems/scripts/check.py", True, True),
                 ("skills/engineering-mode/scripts/organization.py", True, True),
                 ("skills/engineering-mode/examples/organization.json", True, True),
                 ("skills/engineering-mode/examples/sweeps.json", True, True),
                 ("tests/check_currents.py", False, True),
                 ("skills/analyze-nonequilibrium-systems/references/Currents.lean", True, True),
                 ("skills/study-adaptive-systems/scripts/check.py", True, True),
                 ("skills/study-evolutionary-dynamics/scripts/check.py", True, True),
                 ("skills/analyze-strategic-interactions/scripts/check.py", True, True),
                 ("skills/study-observer-effects/scripts/check.py", True, True),
                 ("skills/engineering-mode/scripts/adaptation.py", True, True),
                 ("skills/engineering-mode/examples/adaptation.json", True, True),
                 ("skills/engineering-mode/examples/outcomes.json", True, True),
                 ("tests/check_attribution.py", False, True),
                 ("skills/study-evolutionary-dynamics/references/Attribution.lean", True, True),
                 ("skills/analyze-collective-dynamics/scripts/check.py", True, True),
                 ("skills/verify-coarse-graining/references/Projection.lean", True, True),
                 ("skills/engineering-mode/scripts/interactions.py", True, True),
                 ("tests/check_projection.py", False, True),
                 ("skills/verify-regulation/references/Regulation.lean", True, True),
                 ("skills/engineering-mode/scripts/cybernetics.py", True, True),
                 ("tests/check_regulation.py", False, True),
                 ("skills/establish-continuum-limits/references/Tail.lean", False, True),
                 ("skills/test-emergent-geometry/references/Metric.lean", True, True),
                 ("skills/test-emergent-geometry-extra/SKILL.md", False, False),
                 ("skills/discover-conjectures-notes/SKILL.md", False, False),
                 ("tests/check_replay.py", True, True),
                 ("skills/verify-incremental-computation/scripts/check.py", False, True),
                 ("skills/verify-incremental-computation/references/Replay.lean", True, True),
                 ("skills/compose-guarantees-notes/SKILL.md", False, False),
                 ("tests/check_composition_proofs.py", False, True),
                 ("tests/test_composition.py", True, True),
                 ("tests/test_formal_policy.py", False, True),
                 ("tests/check_formal_examples.py", False, True),
                 ("examples/verification/formal/Plan.cfg", True, True),
                 ("examples/verification/model/plan_epoch.py", False, True),
                 ("skills/engineering-mode/scripts/gate_arguments.py", False, True),
                 ("skills/engineering-mode/scripts/verification_gate.py", False, True),
                 ("examples/verification/assurance/observations.json", True, True),
                 ("examples/verification/assurance/check.py", False, True),
                 ("examples/verification/capability/Interop.md", False, True),
                 ("skills/engineering-mode/scripts/assurance.py", True, True),
                 ("skills/engineering-mode/references/assurance.json", False, True),
                 ("examples/verification/runtime/README.md", False, False),
                 (".github/workflows/formal-examples.yml", False, True),
                 ("skills/verify-protocol-notes/SKILL.md", False, False)]
        for path, remove, expected in cases:
            with self.subTest(path=path):
                wd, env = self.checkout(path, remove)
                self.assertEqual(self.decide(wd, env), (0, f"required={str(expected).lower()}"))

    def test_composition_proofs_run_in_unprivileged_formal_job(self):
        """Cover both push path filters and the Lean invocation in the required PR job."""
        push = WORKFLOW.split("  push:", 1)[1].split("permissions:", 1)[0]
        for path in ("examples/verification/assurance/**", "examples/verification/capability/**",
                     "skills/engineering-mode/scripts/assurance.py", "skills/engineering-mode/references/assurance.json",
                     "skills/verify-incremental-computation/**", "tests/check_replay.py",
                     "skills/build-with-system-one/**", "tests/check_system_one_proofs.py",
                     "tests/test_system_one_proofs.py", "tests/test_system_one_enrollment.py",
                     "skills/formalize-mathematics/**", "skills/engineering-mode/scripts/science.py",
                     "tests/check_science_proofs.py",
                     "skills/search-formal-proofs/**", "skills/lift-computational-certificates/**",
                     "skills/analyze-automata-and-words/**", "skills/derive-amortized-bounds/**", "tests/check_tcs_proofs.py",
                     "skills/verify-relative-consistency/**", "skills/prove-arithmetic-reductions/**",
                     "tests/check_math_proofs.py", "tests/check_section_proof.py", "tests/check_even_proof.py",
                     "skills/measure-predictive-complexity/**", "skills/test-emergent-mechanisms/**",
                     "skills/test-critical-phenomena/**", "skills/analyze-nonequilibrium-systems/**",
                     "skills/engineering-mode/scripts/organization.py", "skills/engineering-mode/examples/organization.json",
                     "skills/engineering-mode/examples/sweeps.json", "tests/check_currents.py",
                     "skills/study-adaptive-systems/**", "skills/study-evolutionary-dynamics/**",
                     "skills/analyze-strategic-interactions/**", "skills/study-observer-effects/**",
                     "skills/engineering-mode/scripts/adaptation.py", "skills/engineering-mode/examples/adaptation.json",
                     "skills/engineering-mode/examples/outcomes.json", "tests/check_attribution.py",
                     "skills/compose-dynamical-systems/scripts/check.py",
                     "skills/analyze-stochastic-dynamics/scripts/check.py",
                     "skills/trace-cascades/scripts/check.py",
                     "skills/engineering-mode/examples/resilience.json",
                     "skills/engineering-mode/examples/recompute.json",
                     "skills/verify-system-viability/**", "tests/check_viability.py", "skills/engineering-mode/scripts/resilience.py",
                     "skills/verify-coarse-graining/**", "skills/analyze-collective-dynamics/**", "tests/check_projection.py", "skills/engineering-mode/scripts/interactions.py",
                     "skills/verify-regulation/**", "tests/check_regulation.py", "skills/engineering-mode/scripts/cybernetics.py",
                     "skills/discover-conjectures/**", "tests/check_conjectures.py",
                     "skills/control-renormalization-flows/**", "skills/establish-continuum-limits/**",
                     "skills/test-emergent-geometry/**", "tests/check_physics_limits.py",
                     "skills/design-algorithms/**", "tests/check_selection.py", "skills/compose-guarantees/**", "tests/check_composition_proofs.py",
                     "tests/check_science.py",
                     "tests/check_science_frontier.py",
                     "tests/check_science_use.py",
                     "tests/check_foundation_provider.py",
                     "tests/test_foundations.py",
                     "tests/test_discovery*.py", "tests/check_discovery.py",
                     "skills/engineering-mode/scripts/discovery*.py",
                     "skills/engineering-mode/references/discovery-lattice.md",
                     "tests/test_foundation_docs.py",
                     "tests/test_optional_replay.py",
                     "skills/engineering-mode/scripts/route.py",
                     "skills/engineering-mode/scripts/frontier*.py",
                     "skills/engineering-mode/references/advanced-*.md",
                     "skills/engineering-mode/references/advanced-*.json",
                     "skills/engineering-mode/references/research-questions.json",
                     "tests/check_engine_study.py", "skills/engineering-mode/scripts/engine_*.py",
                     "tests/test_composition.py", "tests/test_formal_policy.py"):
            self.assertIn(f"      - '{path}'", push.splitlines())
        self.assertIn("permissions:\n  contents: read\n\njobs:", WORKFLOW)
        run = WORKFLOW.rsplit("if: steps.scope.outputs.required == 'true'", 1)[1]
        self.assertIn('          python3 -B tests/check_system_one_proofs.py --lean "$lean" '
                      '--tla-jar "$RUNNER_TEMP/tla2tools.jar"', run.splitlines())
        self.assertIn('          python3 -IB tests/check_discovery.py --lean "$lean"', run.splitlines())
        self.assertIn("          python3 -IB -m unittest discover -s tests -p 'test_discovery*.py'", run.splitlines())
        for name in ("math_proofs", "section_proof", "even_proof", "tcs_proofs"):
            self.assertIn(f'          python3 -B tests/check_{name}.py --lean "$lean"', run.splitlines())
        for name in ("test_system_one_proofs.py", "test_system_one_enrollment.py"):
            self.assertIn(f"          python3 -B -m unittest discover -s tests -p {name}", run.splitlines())
        self.assertIn('          python3 -B tests/check_composition_proofs.py --lean "$lean"', run.splitlines())
        self.assertIn('          python3 -B tests/check_selection.py --lean "$lean"', run.splitlines())
        self.assertIn('          python3 -IB examples/verification/assurance/check.py --lean "$lean"', run.splitlines())
        self.assertIn('          python3 -B tests/check_science_proofs.py --lean "$lean"', run.splitlines())
        self.assertIn('          python3 -B tests/check_regulation.py --lean "$lean"', run.splitlines())
        self.assertIn('          python3 -B tests/check_projection.py --lean "$lean"', run.splitlines())
        self.assertIn('          python3 -B tests/check_viability.py --lean "$lean"', run.splitlines())
        self.assertIn('          python3 -B tests/check_attribution.py --lean "$lean"', run.splitlines())
        self.assertIn('          python3 -B tests/check_currents.py --lean "$lean"', run.splitlines())
        self.assertIn('          python3 -B tests/check_conjectures.py --lean "$lean"', run.splitlines())
        self.assertIn('          python3 -B tests/check_physics_limits.py --lean "$lean"', run.splitlines())
        self.assertIn('          python3 -B tests/check_replay.py --lean "$lean"', run.splitlines())
        self.assertIn('          python3 -IB tests/check_engine_study.py --lean "$lean" &', run.splitlines())
        self.assertIn('          wait "$study_pid" || failed=1', run.splitlines())
        for job in ("science", "provider", "handoff", "receiving"):
            self.assertIn(f'          wait "${job}_pid" || failed=1', run.splitlines())
        for program in ("check_science", "check_science_use", "check_science_frontier", "check_foundation_provider"):
            self.assertIn(f"python3 -IB tests/{program}.py ", run)

    def test_unrelated_skip_requires_all_three_exact_ids(self):
        """A stale head, stale base or swapped checkout must fail before any skip receipt is emitted."""
        wd, env = self.checkout("README.md")
        self.assertEqual(self.decide(wd, env), (0, "required=false"))
        for field in ("HEAD_SHA", "BASE_SHA", "GITHUB_SHA"):
            with self.subTest(field=field):
                status, receipt = self.decide(wd, {**env, field: "0" * 40})
                self.assertNotEqual(status, 0)
                self.assertEqual(receipt, "")
        self.assertEqual(self.decide(wd, {**env, "EVENT": "push"}), (0, "required=true"))

    def test_pr_has_a_required_always_reported_name(self):
        """The protected PR context must run even on unrelated changes; both expensive steps share its result."""
        self.assertRegex(WORKFLOW, r"(?m)^  pull_request:\s*\n  push:")
        match = re.search(r"github.event_name == 'pull_request' && '([^']+)' \|\| 'examples'", WORKFLOW)
        self.assertIsNotNone(match)
        ruleset = json.loads((ROOT / ".github/nyestack-main-ruleset.json").read_text())
        required = next(r["parameters"]["required_status_checks"] for r in ruleset["rules"]
                        if r["type"] == "required_status_checks")
        self.assertIn({"context": match[1], "integration_id": 15368}, required)
        self.assertEqual(WORKFLOW.count("if: steps.scope.outputs.required == 'true'"), 2)


if __name__ == "__main__":
    unittest.main()

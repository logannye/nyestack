"""Keep the deployed decision index consistent with the specialists that a client can load."""

import json
from pathlib import Path
import posixpath
import re
import tempfile
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "skills"
ROUTER = SKILLS / "engineering-mode"
INDEX = ROUTER / "references" / "skill-routes.json"
NAME = re.compile(r"\A[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")


def unique_object(pairs):
    """Reject duplicate metadata keys before JSON decoding can erase a route or obligation."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate routing key {key!r}")
        result[key] = value
    return result


def route_errors(index, specialists):
    """Name missing routes, unresolved neighbors and fields that cannot guide a worker."""
    if not isinstance(index, dict):
        return ["route index must be a JSON object"]
    issues = []
    if set(index) != specialists:
        issues.append(f"missing {sorted(specialists - set(index))}; unknown {sorted(set(index) - specialists)}")
    for name, entry in index.items():
        if not NAME.fullmatch(name):
            issues.append(f"invalid specialist name {name!r}")
        if not isinstance(entry, dict) or set(entry) != {"when", "evidence", "distinguish"}:
            issues.append(f"{name}: need when, evidence and distinguish")
            continue
        for field, value in entry.items():
            if not isinstance(value, str) or not value.strip():
                issues.append(f"{name}: empty {field}")
                continue
            for neighbor in re.findall(r"`([^`]+)`", value):
                if neighbor not in specialists:
                    issues.append(f"{name}: unknown specialist reference {neighbor}")
    return issues


def startup_errors(text, catalog):
    """Resolve the inline names used by the portable rule, with actionable locations."""
    issues = []
    for number, line in enumerate(text.splitlines(), 1):
        for match in re.finditer(r"`([a-z][a-z0-9-]*)`", line):
            if match[1] not in catalog:
                issues.append(f"required-instructions.md:{number}:{match.start()+1}: unknown guide {match[1]}. "
                              "Use an installed skill name so the route resolves. Recheck with "
                              "python3 -B -m unittest discover -s tests -p test_skill_routes.py")
    return issues


def link_errors(root):
    """Check ordinary relative Markdown links against the exact installed path spelling."""
    files = {path.relative_to(root).as_posix(): path for path in root.rglob("*") if path.is_file()}
    problems = []
    for name, page in files.items():
        if page.suffix != ".md":
            continue
        for number, line in enumerate(page.read_text(encoding="utf-8").splitlines(), 1):
            for match in re.finditer(r"\]\(([^()\s]+)\)", line):
                link = match[1]
                if "://" in link or link.startswith("mailto:"):
                    continue
                path, _, anchor = link.partition("#")
                dest = page.parent / path if path else page
                target = files.get(posixpath.normpath(dest.relative_to(root).as_posix())) if dest.is_relative_to(root) else None
                if target and (not anchor or anchor in {
                    re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
                    for title in re.findall(r"^#{1,6} (.+)$", target.read_text(encoding="utf-8"), re.M)
                }):
                    continue
                problems.append(f"{name}:{number}:{match.start(1)+1}: NYE-LINK-001 unresolved {link}. "
                                "Installed readers cannot follow this handoff. Correct the relative file or heading "
                                "and rerun python3 -B -m unittest discover -s tests -p test_skill_routes.py")
    return problems


class SkillRoutesTests(unittest.TestCase):
    """Check discoverable metadata and the names that workers receive in routing decisions."""

    def test_installed_references_remain_reachable_across_skills(self):
        self.assertEqual(link_errors(SKILLS), [])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "reader").mkdir()
            (root / "writer").mkdir()
            (root / "writer/SKILL.md").write_text("# Check the result\n")
            page = root / "reader/SKILL.md"
            page.write_text("[Check](../writer/SKILL.md#check-the-result)\n")
            self.assertEqual(link_errors(root), [])
            for link in ("../writer/missing.md", "../writer/SKILL.md#old", "../Writer/SKILL.md", "../../other.md"):
                page.write_text(f"See [Check]({link})\n")
                errors = link_errors(root)
                self.assertEqual(len(errors), 1)
                self.assertIn(f"reader/SKILL.md:1:13: NYE-LINK-001 unresolved {link}", errors[0])

    def test_index_identifies_every_installed_specialist(self):
        """The set of shipped guides, including a newly added specialist, defines completeness."""
        files = list(SKILLS.glob("*/SKILL.md"))
        specialists = {p.parent.name for p in files if p.parent != ROUTER}
        idx = json.loads(INDEX.read_text(), object_pairs_hook=unique_object)
        self.assertTrue(specialists)
        self.assertEqual(route_errors(idx, specialists), [])
        for file in files:
            with self.subTest(skill=file.parent.name):
                lines = file.read_text().splitlines()
                self.assertEqual(lines[0], "---")
                front = lines[1:lines.index("---", 1)]
                self.assertEqual([line for line in front if line.startswith("name:")], ["name: " + file.parent.name])
                descriptions = [line.removeprefix("description:").strip() for line in front if line.startswith("description:")]
                self.assertEqual(len(descriptions), 1)
                self.assertTrue(descriptions[0])
        self.assertIn("(references/skill-routes.json)", (ROUTER / "SKILL.md").read_text())

    def test_startup_decisions_reference_installed_guides(self):
        text = (ROUTER / "references/required-instructions.md").read_text()
        names = {p.parent.name for p in SKILLS.glob("*/SKILL.md")}
        self.assertEqual(startup_errors(text, names), [])
        for case in ("coordinate-workers", "design-interface", "assess-impact", "migrate-interface",
                     "measure-performance", "map-service-capacity", "evaluate-canary",
                     "design-retries", "gate-integration", "engineering-mode", "design-user-experience",
                     "audit-data-exposure", "study-training-dynamics", "test-scaling-laws",
                     "test-model-mechanisms", "validate-benchmarks", "evaluate-reasoning-agents",
                     "develop-learning-theory", "validate-probabilistic-inference", "apply-information-theory",
                     "prove-complexity-bounds", "discover-conjectures",
                     "identify-system-dynamics", "verify-regulation", "design-feedback-control", "verify-robust-control",
                     "model-agent-interactions", "analyze-interaction-networks",
                     "verify-coarse-graining", "analyze-collective-dynamics",
                     "compose-dynamical-systems", "analyze-stochastic-dynamics",
                     "trace-cascades", "verify-system-viability",
                     "study-adaptive-systems", "study-evolutionary-dynamics",
                     "analyze-strategic-interactions", "study-observer-effects",
                     "measure-predictive-complexity", "test-emergent-mechanisms",
                     "test-critical-phenomena", "analyze-nonequilibrium-systems",
                     "formalize-mathematics", "solve-constraints", "certify-optimization",
                     "certify-numerical-computation", "perform-symbolic-computation",
                     "control-statistical-error", "verify-exhaustive-search", "analyze-dynamical-systems",
                     "verify-differential-equations", "verify-computational-models",
                     "calibrate-lattice-models", "audit-fermion-algebra",
                     "check-field-reconstruction", "identify-quantum-subsystems",
                     "control-renormalization-flows", "establish-continuum-limits",
                     "test-emergent-geometry", "prove-uniform-bounds", "analyze-quantum-spectra",
                     "design-representations", "identify-causal-effects", "evaluate-sequential-decisions",
                     "study-generative-models", "study-post-training", "stress-test-generalization",
                     "study-data-value", "validate-scientific-ml", "challenge-research",
                     "write-research-papers", "review-research-ethics", "prepare-research-submissions"):
            self.assertIn(f"`{case}`", text)
        issues = startup_errors("Header\nRead `retired-name`.", names)
        self.assertIn("required-instructions.md:2:6: unknown guide retired-name", issues[0])
        self.assertEqual(startup_errors("Read `measure-performance` in `SKILL.md`.", names), [])

    def test_close_routes_remain_distinguishable_in_the_index(self):
        """An agent comparing these common cases can find the neighboring guide by exact name."""
        idx = json.loads(INDEX.read_text(), object_pairs_hook=unique_object)
        pairs = [
            ("identify-system-dynamics", "analyze-dynamical-systems"),
            ("verify-regulation", "apply-information-theory"),
            ("design-feedback-control", "verify-robust-control"),
            ("verify-robust-control", "design-feedback-control"),
            ("model-agent-interactions", "analyze-interaction-networks"),
            ("analyze-interaction-networks", "model-agent-interactions"),
            ("verify-coarse-graining", "design-representations"),
            ("analyze-collective-dynamics", "verify-computational-models"),
            ("compose-dynamical-systems", "compose-guarantees"),
            ("analyze-stochastic-dynamics", "verify-computational-models"),
            ("trace-cascades", "analyze-interaction-networks"),
            ("verify-system-viability", "verify-regulation"),
            ("study-adaptive-systems", "study-evolutionary-dynamics"),
            ("study-evolutionary-dynamics", "study-adaptive-systems"),
            ("analyze-strategic-interactions", "evaluate-sequential-decisions"),
            ("study-observer-effects", "validate-benchmarks"),
            ("measure-predictive-complexity", "apply-information-theory"),
            ("test-emergent-mechanisms", "test-model-mechanisms"),
            ("test-critical-phenomena", "test-scaling-laws"),
            ("analyze-nonequilibrium-systems", "analyze-stochastic-dynamics"),
            ("formalize-mathematics", "verify-contracts"),
            ("certify-numerical-computation", "verify-numerics"),
            ("verify-exhaustive-search", "solve-constraints"),
            ("certify-optimization", "solve-constraints"),
            ("perform-symbolic-computation", "formalize-mathematics"),
            ("control-statistical-error", "analyze-research-evidence"),
            ("analyze-dynamical-systems", "control-renormalization-flows"),
            ("verify-differential-equations", "validate-scientific-ml"),
            ("verify-computational-models", "test-simulation-fidelity"),
            ("solve-constraints", "verify-exhaustive-search"),
            ("architect-systems", "map-service-capacity"),
            ("map-service-capacity", "architect-systems"),
            ("architect-systems", "measure-performance"),
            ("measure-performance", "architect-systems"),
            ("architect-systems", "compare-designs"),
            ("compare-designs", "architect-systems"),
            ("architect-systems", "enforce-architecture"),
            ("enforce-architecture", "architect-systems"),
            ("measure-performance", "map-service-capacity"),
            ("map-service-capacity", "measure-performance"),
            ("evaluate-canary", "measure-performance"),
            ("measure-performance", "evaluate-canary"),
            ("evaluate-canary", "map-service-capacity"),
            ("map-service-capacity", "evaluate-canary"),
            ("diagnose-defect", "measure-performance"),
            ("measure-performance", "diagnose-defect"),
            ("diagnose-defect", "partition-failures"),
            ("diagnose-defect", "prevent-recurrence"),
            ("design-retries", "design-concurrency"),
            ("draft-engineering-drawings", "render-3d-scenes"),
            ("render-3d-scenes", "draft-engineering-drawings"),
            ("render-3d-scenes", "design-responsive-interactions"),
            ("design-responsive-interactions", "measure-performance"),
            ("gate-integration", "qualify-release"),
            ("qualify-release", "evaluate-canary"),
            ("comment-code", "enforce-lint-rules"),
            ("enforce-lint-rules", "enforce-architecture"),
            ("review-readability", "enforce-lint-rules"),
        ]
        for neighbor in ("architect-systems", "model-domain", "design-concurrency",
                         "measure-performance", "migrate-interface", "rehearse-recovery"):
            pairs.extend([("engineer-databases", neighbor), (neighbor, "engineer-databases")])
        for neighbor in ("map-guarantees", "verify-contracts", "check-refinement", "verify-protocol",
                         "maintain-proofs", "coordinate-workers", "gate-integration"):
            pairs.extend([("compose-guarantees", neighbor), (neighbor, "compose-guarantees")])
        for neighbor in ("design-interface", "design-responsive-interactions", "verify-journey", "validate-workflow"):
            pairs.extend([("design-user-experience", neighbor), (neighbor, "design-user-experience")])
        for left, right in (
            ("design-interface", "assess-impact"),
            ("design-interface", "migrate-interface"),
            ("assess-impact", "migrate-interface"),
            ("coordinate-workers", "compare-designs"),
            ("audit-data-exposure", "review-research-ethics"),
            ("audit-paper-claims", "challenge-research"),
            ("audit-paper-claims", "write-research-papers"),
            ("challenge-change", "challenge-research"),
            ("write-research-papers", "prepare-research-submissions"),
            ("review-research-ethics", "protect-data-flow"),
            ("prepare-research-submissions", "review-research-ethics"),
            ("design-algorithms", "invent-computational-methods"),
            ("verify-contracts", "develop-mathematical-theory"),
            ("compare-designs", "challenge-baselines"),
            ("protect-data-flow", "audit-data-exposure"),
            ("challenge-baselines", "study-training-dynamics"),
            ("analyze-research-evidence", "test-scaling-laws"),
            ("design-research-studies", "test-model-mechanisms"),
            ("audit-data-exposure", "validate-benchmarks"),
            ("qualify-agent-workflows", "evaluate-reasoning-agents"),
            ("validate-benchmarks", "evaluate-reasoning-agents"),
            ("analyze-research-evidence", "develop-learning-theory"),
            ("verify-numerics", "validate-probabilistic-inference"),
            ("protect-data-flow", "apply-information-theory"),
            ("design-algorithms", "prove-complexity-bounds"),
            ("develop-mathematical-theory", "discover-conjectures"),
            ("develop-mathematical-theory", "prove-uniform-bounds"),
            ("develop-mathematical-theory", "analyze-quantum-spectra"),
            ("prove-uniform-bounds", "analyze-quantum-spectra"),
            ("prove-uniform-bounds", "test-scaling-laws"),
            ("prove-uniform-bounds", "prove-complexity-bounds"),
            ("analyze-quantum-spectra", "verify-numerics"),
            ("control-renormalization-flows", "calibrate-lattice-models"),
            ("establish-continuum-limits", "prove-uniform-bounds"),
            ("establish-continuum-limits", "check-field-reconstruction"),
            ("test-emergent-geometry", "identify-quantum-subsystems"),
            ("test-emergent-geometry", "check-field-reconstruction"),
            ("calibrate-lattice-models", "prove-uniform-bounds"),
            ("audit-fermion-algebra", "analyze-quantum-spectra"),
            ("check-field-reconstruction", "calibrate-lattice-models"),
            ("check-field-reconstruction", "analyze-quantum-spectra"),
            ("identify-quantum-subsystems", "audit-fermion-algebra"),
            ("identify-quantum-subsystems", "apply-information-theory"),
            ("apply-information-theory", "prove-complexity-bounds"),
            ("invent-computational-methods", "design-representations"),
            ("design-research-studies", "identify-causal-effects"),
            ("evaluate-reasoning-agents", "evaluate-sequential-decisions"),
            ("validate-probabilistic-inference", "study-generative-models"),
            ("study-training-dynamics", "study-post-training"),
            ("develop-learning-theory", "stress-test-generalization"),
            ("challenge-baselines", "study-data-value"),
            ("test-simulation-fidelity", "validate-scientific-ml"),
            ("identify-causal-effects", "evaluate-sequential-decisions"),
            ("evaluate-sequential-decisions", "study-post-training"),
            ("apply-information-theory", "study-generative-models"),
            ("maintain-proofs", "audit-paper-claims"),
        ):
            pairs.extend([(left, right), (right, left)])
        for source, neighbor in pairs:
            with self.subTest(source=source, neighbor=neighbor):
                self.assertIn(f"`{neighbor}`", idx.get(source, {}).get("distinguish", ""),
                              f"{INDEX} [{source}.distinguish] Explain when to use `{neighbor}` "
                              "so clients can tell these routes apart. Recheck with "
                              "python3 -B -m unittest discover -s tests -p test_skill_routes.py")

    def test_existing_name_hands_source_work_to_the_canonical_guide(self):
        """Old assignments remain discoverable; ordinary source edits start at the actionable rule."""
        legacy = SKILLS / "comment-code" / "SKILL.md"
        link = "../enforce-lint-rules/SKILL.md"
        self.assertIn(f"]({link})", legacy.read_text())
        self.assertEqual((legacy.parent / link).resolve(), SKILLS / "enforce-lint-rules" / "SKILL.md")
        self.assertTrue((legacy.parent / link).is_file())
        template = (ROUTER / "references" / "required-instructions.md").read_text()
        router = (ROUTER / "SKILL.md").read_text()
        self.assertIn("`enforce-lint-rules`", template)
        self.assertIn("`enforce-lint-rules`", router)
        self.assertNotIn("`comment-code`", template)

    def test_malformed_metadata_fails_and_ordinary_wording_can_change(self):
        """Missing evidence, stale references and silent overwrites break the public contract."""
        names = {"example"}
        route = {"when": "A caller requests an example.", "evidence": "Observed output.", "distinguish": "Unique case."}
        self.assertEqual(route_errors({"example": route}, names), [])
        self.assertEqual(route_errors({"example": dict(route, evidence="An independently replayed example.")}, names), [])
        for bad in [{}, {"unknown": route}, {"example": dict(route, evidence=" ")},
                    {"example": dict(route, distinguish="See `retired-guide`.")}]:
            with self.subTest(case=bad):
                self.assertTrue(route_errors(bad, names))
        with self.assertRaisesRegex(ValueError, "duplicate routing key"):
            json.loads('{"example": {}, "example": {}}', object_pairs_hook=unique_object)


if __name__ == "__main__":
    unittest.main()

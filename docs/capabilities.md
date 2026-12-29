# Contributing a capability or resource

Start with one promise to a specific consumer and a plausible result the consumer must refuse. Declare the subject, evidence, scope, dependencies and reopening condition before delegating work. The same rules apply to a guide, an adapter, a notebook, a figure, a proof and a generated view. Scratch work stays provisional.

For foundational mathematics, start with the [question and proof maps](foundations.md). A vocabulary extension belongs in the question index. A new theorem belongs with its application and a failure case. The controller already exposes search, structural proposals, local replay and owner history. Use the [operating guide](../skills/engineering-mode/references/science-foundations.md) before proposing a new decision.

## Find the contract

```sh
s=skills/engineering-mode/scripts
python3 -IB "$s/route.py" show verify-contracts
python3 -IB "$s/capabilities.py" inspect solve-constraints
python3 -IB "$s/route.py" plan --require compose-guarantees --json
```

Read the output ID, observer, missing inputs, example arguments, formal targets and exclusions. The planner binds actual installed bytes as well as the expected resource closure. A readable procedure may coexist with a missing verifier. Restore required inputs and check the pinned tool versions before using the evidence. Availability, dispatch, execution, acceptance and authority to write are separate decisions.

The [decision registry](../skills/engineering-mode/references/decision-registry.json) still supplies the original version 1 routing data, including the legacy alias. The [capability declarations](../skills/engineering-mode/references/capabilities.json) contain one record per skill and the role of every packaged input. The [generated index](../skills/engineering-mode/references/capability-index.json) gives the resulting file hashes and the [public cases](../tests/routing/capability-cases.json) give the learning exercises. Keep those cases out of blinded evaluations. The index itself is compared byte for byte with regenerated content to avoid a recursive self-hash.

| Declared profile | Narrowest reusable observation | What still needs separate evidence |
| --- | --- | --- |
| Scientific certificate | Original instance, witness, checker and any required translations | Generalization or a claim about a different model |
| Systems certificate | Checked operations on the measured artifact and exact contract | Another implementation, environment or version |
| Formal example | Protected declaration under its definitions or named property within the model bounds | Correspondence to the intended domain and executable |
| Worked example | Exact function results for the independently pinned ordered cases | Untested inputs, general correctness or a different implementation |
| Coordination or proof plan | Current duties, scheduling and open premises | Independent outcomes for each duty |
| Specialist tool, study or accountable review | Specific observations, criteria, owner and remaining uncertainty | Unsupported conclusions and permission for effects |

## Add a skill

1. Run `python3 -IB "$s/capabilities.py" new-skill compare-sets --owner "Set reviewers" --profile review`. This prints an incomplete proposal without changing the repository. The null fields are intentional. Use a different name for a different decision.
2. Write the guide and fill the decision fields in the version 1 registry. Include a distinguishing neighbor and a reinstatement condition. Add the skill to the README catalog. A named manual reviewer must explain what cannot be mechanically concluded.
3. Add the proposed contract and completed controls under the skill name in the capability declarations. Choose a registered observer profile. Name the owner, the consumer, the subject and assumptions, the allowed and failing cases and the condition that reopens the decision. List prerequisite packages under `consumes`. Include every file in `resources`. If a new runtime or logic is needed, qualify its adapter and controls separately. No declaration can grant execution to a command supplied by a contribution.
4. Exercise the actual input and read back the result. Add tests for the natural request, adjacent decision, ordinary task, mixed case and missing prerequisite. Use the generated cases for practice. Write independent assertions against the public interface. Require at least one plausible failure for the intended reason and a valid boundary alternative.
5. Regenerate and inspect the change. Resolve the diagnostic at the named location. Run the relevant formal, protocol, package and installed-client checks on the combined revision.

```sh
python3 -IB "$s/registry.py" generate
python3 -IB "$s/registry.py" check
python3 -IB tests/test_capabilities.py
python3 -IB tests/test_target_replay.py
python3 -IB tests/check_output_profiles.py
git diff --stat
```

The checker reconciles actual paths with declarations before generating views. It follows local Python imports, literal references and registered dynamic dispatch. Review additional indirect loads and non-code dependencies explicitly. Any unknown format, missing source, orphan helper, stale generated view, unregistered export or changed counterexample needs repair. A resource added under an existing skill still needs classification. The legacy list is empty. Every package needs explicit controls, including preexisting guides.

## Qualify the actual output

Use the [output controller](../skills/engineering-mode/references/knowledge.md#bind-an-output-to-a-consumer) to propose a binding for an exact project artifact. A declaration alone cannot approve the artifact. Every skill exposes a route for an accountable signed judgment and a route for an independently specified Lean theorem. Each route retains its own scope. A guidance-only skill offers no automatic truth claim. For a new worked example, enroll a bounded operation in `instance_checks.py` and independent input and result pairs in `instance-controls.json`. Review these pairs separately from changes to the implementation. Do not regenerate expected answers from a changed implementation during acceptance.

The package workflow repeats the public controls for both installed layouts. These include a disposable signature, a mismatched purpose, stale closure and changed bytes for every guide. The [profile checks](../tests/check_output_profiles.py) also exercise original science questions, mismatched questions, system predicates, native pure reports and external case inputs. An unsupported tool remains limited to independently reviewed output until a specific adapter is available.

## Change protected meaning in two steps

A controller adjustment, checker, workflow, resource classification, scope change or new formal target requires independent authorization. The trusted verifier computes a projection of protected paths from both trees. Obtain a proposal from an already trusted installation after staging a complete candidate.

```sh
python3 -IB "$TRUSTED/skills/engineering-mode/scripts/successor.py" \
  --base "$(git rev-parse origin/main)" --candidate "$(git write-tree)" \
  --reason "Describe the precise new obligations and the review evidence"
```

1. Review the proposal and the exact proposed diff separately. Integrate only the approved record in `.nyestack/successor.json` through the existing protected process. A proposal carries no authority until it is in the protected parent. The bootstrap installs this reader together with the first proposed enrollment.
2. Rebuild the implementation candidate on that parent. The prior controller checks both sets of obligations, requires the exact predecessor and successor, checks roles and regenerates the index. The original guarantees and formal targets remain active. A second modification of the ticket in the implementation change is refused. A later change to a protected input needs a new decision.

The trust anchor here is integration into the protected parent. These checks do not require or attest that two different people reviewed a proposal. Projects that require organizational separation must enforce it with a distinct approval authority at their destination. Keep strict delivery disabled until the controller owns the delivery log. See [target replay](target-replay.md) for the separate unprivileged formal runner and [baseline](verification-baseline.md) for the historical controls.

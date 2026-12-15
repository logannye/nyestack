# Investigate a physics question

Choose the specific prediction, bound or theorem that would change the answer. The [problem index](physics-problems.md) gives 104 starting questions and challenges across 13 domains. Check the current literature with [resolve-problem-status](../../resolve-problem-status/SKILL.md). Treat each index entry as a research lead. Some need a sharper statement or an experiment.

## Start with one decision

For a single question open its guide. Each has a small executable example using Python 3.10 or later and the standard library. From that guide's directory run `python3 -IB scripts/example.py`. Use integers or exact fractions for rational inputs. A binary float rounded to a decimal on display can violate a probability or positivity constraint.

From the directory containing the skills, try a natural request, then confirm only the facts you established.

```sh
router=engineering-mode/scripts/route.py
python3 -IB "$router" plan --query "Can a detection threshold hide part of the source population?"
python3 -IB "$router" open validate-observation-models
python3 -IB "$router" plan --fact observation-model --fact inverse-problem --fact delegate
```

The last call orders [shared assumptions](../../compose-guarantees/SKILL.md), [worker coordination](../../coordinate-workers/SKILL.md), observation and inversion. Omit `delegate` for solo work. The plan grants no execution authority. The ordering below applies when both decisions are present. For example, one need not simulate a detector to solve an abstract inverse problem.

### Measurement and sampling

| Guide | Confirmed fact | Handoff |
|---|---|---|
| [validate-observation-models](../../validate-observation-models/SKILL.md) | `observation-model` | A classified count model with a missing bin → invert on the same response and exposure. |
| [bound-inverse-problems](../../bound-inverse-problems/SKILL.md) | `inverse-problem` | A sharp range or two feasible sources → check any relaxed outer bound. |
| [test-measurement-consistency](../../test-measurement-consistency/SKILL.md) | `measurement-consistency` | A contrast on shared calibration data → calibrate its null law and multiplicity. |
| [validate-ensemble-sampling](../../validate-ensemble-sampling/SKILL.md) | `ensemble-sampling` | Sector weights and correlation diagnostics → bound the error on the chosen observable. |
| [validate-rare-event-rates](../../validate-rare-event-rates/SKILL.md) | `rare-event-rate` | An unbiased path and clock comparison → test the rate on independent trajectories. |

### Quantum operations and states

| Guide | Confirmed fact | Handoff |
|---|---|---|
| [verify-quantum-channels](../../verify-quantum-channels/SKILL.md) | `quantum-channel` | An operation valid on entangled inputs → use its success condition in coding or dynamics. |
| [analyze-open-quantum-dynamics](../../analyze-open-quantum-dynamics/SKILL.md) | `open-quantum-dynamics` | An evolution family → test memory, divisibility and generator assumptions independently. |
| [verify-quantum-error-correction](../../verify-quantum-error-correction/SKILL.md) | `quantum-correction` | A decoder on a named error set → check its logical channel before studying a threshold. |
| [bound-many-body-truncation](../../bound-many-body-truncation/SKILL.md) | `many-body-truncation` | A bound at a fixed size and basis → justify any uniform estimate separately. |

### Symmetries and interactions

| Guide | Confirmed fact | Handoff |
|---|---|---|
| [verify-gauge-reductions](../../verify-gauge-reductions/SKILL.md) | `gauge-reduction` | A physical quotient and boundary charges → check dynamics and observables descend. |
| [audit-quantum-symmetries](../../audit-quantum-symmetries/SKILL.md) | `quantum-symmetry` | A regulated symmetry test → restrict any gauge reduction and effective operators accordingly. |
| [match-effective-theories](../../match-effective-theories/SKILL.md) | `effective-theory` | A matched prediction and scale window → challenge truncation at a second observable. |
| [analyze-scattering-amplitudes](../../analyze-scattering-amplitudes/SKILL.md) | `scattering-amplitude` | A channel and sheet convention → challenge the proposed pole with a threshold model. |

### Nonlinear and transport equations

| Guide | Confirmed fact | Handoff |
|---|---|---|
| [prove-nonlinear-existence](../../prove-nonlinear-existence/SKILL.md) | `nonlinear-existence` | A neighborhood containing a solution → test continuation in the appropriate norm. |
| [validate-kinetic-closures](../../validate-kinetic-closures/SKILL.md) | `kinetic-closure` | A flux law or separating pair → carry the residual to the conservation scheme. |
| [verify-conservative-discretizations](../../verify-conservative-discretizations/SKILL.md) | `conservative-discretization` | Local balances and defects → verify solution error and convergence. |
| [validate-equations-of-state](../../validate-equations-of-state/SKILL.md) | `equation-of-state` | Thermodynamically consistent derivatives → propagate interpolation errors into evolution. |
| [verify-radiative-transfer](../../verify-radiative-transfer/SKILL.md) | `radiative-transfer` | Emergent intensity with boundary data → fold through the instrument. |

### Spacetime

| Guide | Confirmed fact | Handoff |
|---|---|---|
| [verify-spacetime-extensions](../../verify-spacetime-extensions/SKILL.md) | `spacetime-extension` | An extension or obstruction at stated regularity → check the exact global claim. |
| [verify-relativistic-evolution](../../verify-relativistic-evolution/SKILL.md) | `relativistic-evolution` | Constraint and extraction checks → restrict interpretation to the verified causal domain. |

### Two extensions

- Use `--fact semidefinite-certificate` for [exact primal and dual replay](../../certify-optimization/references/semidefinite.md) followed by [lifting](../../lift-computational-certificates/SKILL.md). A finite relaxation can yield a one-sided bound while the physical optimum remains unknown.
- Use `--fact physical-duality` for [maps of states and observables](../../compare-algebraic-structures/references/physical-duality.md) followed by [joint realization](../../integrate-formal-theories/SKILL.md). Test product reversal and a boundary change even when spectra agree.

## Share a question across workers

1. **Freeze the claim.** Use [formal physics](formal-physics.md) to record the quantified proposition, definitions, nonempty state class, units, reference frame, gauge, observable, boundaries, finite cutoffs and order of limits. For data include selection, calibration versions, permitted uses and what would refute the model. Assign a digest to the reviewed inputs.
2. **Split on independent obligations.** Give one worker the construction, a second an attempted counterexample and a third an independent calculation or formal lemma. Pin each input, resource ceiling, stopping condition and output path. Prefer separate methods. Sharing a simulator or likelihood can reproduce the same defect twice. Use the [proof planner](../../plan-proof-reductions/references/plan.md) for sufficient sets of lemmas and alternative paths.
3. **Return a scoped result.** Supply claim and input identifiers, precise domains and hypotheses, exact command and versions, witness or failing case, error budget and unresolved dependencies. Distinguish a fit, a held-out observation, a finite computation, a rigorous bound, a conditional proof and a kernel-checked declaration. Save negative results and report missing evidence. For quantitative inference use the [science workflow](science.md).
4. **Join on one realization.** The reviewer checks identities, units, conditioning, sectors and cutoffs before consuming results. Compare the [formal statement](../../verify-theorem-correspondence/SKILL.md) to the physical question and [inspect axioms](../../audit-proof-dependencies/SKILL.md). Require a separate argument for lifting each finite claim, taking a limit or making an empirical inference. A changed premise reopens dependent claims. For a shared rollout follow [routing sessions](route-sessions.md) and [combined acceptance](../../gate-integration/SKILL.md).

### Worked join for survey selection

An observation worker reports a detected ratio of 4 to 1 in expectation with no background and efficiencies 1 and p/q. An inverse worker assumes 1/4 ≤ p/q ≤ 1/2. Confirm the same exposure and source labels before combining. The population ratio must be between 1 and 2. The two populations (3,3) and (4,2) achieve the same detected ratio with different efficiencies. A worker who silently replaced expected counts with a random sample needs a sampling law and uncertainty analysis.

[Survey.lean](../../bound-inverse-problems/references/Survey.lean) proves necessity and sufficiency for positive integer weights with rational efficiency, gives the two witnesses and excludes source weights (4,1). It leaves selection calibration in a real survey open. To include attenuation, send the transport worker's emergent intensity into the observation model exactly once.

## Resume a proof

In the [kinetic example](../../validate-kinetic-closures/SKILL.md), one worker verifies equality of measured moments and another verifies unequal fluxes. A third combines them into a counterexample to deterministic closure. Run from the directory containing the skills.

```sh
planner=plan-proof-reductions/scripts/plan.py
trial=validate-kinetic-closures/examples
python3 -IB "$planner" "$trial/kinetic.json" --lanes 3
python3 -IB "$planner" "$trial/kinetic.json" --records "$trial/reviewed.json"
python3 -IB "$planner" "$trial/kinetic.json" --records "$trial/candidates.json"
lean -DwarningAsError=true validate-kinetic-closures/references/Kinetic.lean
lean -DwarningAsError=true bound-inverse-problems/references/Survey.lean
```

Expect two available lemmas, then one joined obligation, then `review`. A different context invalidates the recorded tickets. This fixture uses the digest of [Kinetic.lean](../../validate-kinetic-closures/references/Kinetic.lean) for both context and evidence. Pin the full environment and research question too in a real campaign. A review state says only that candidate evidence exists.

The examples target Lean 4.29.1 with Init. The three survey declarations and the kinetic obstruction and its two premises report no axioms. The restricted kinetic identity uses propositional extensionality. On velocities ±2 it proves that the cubic sum equals four times the momentum. Neither result verifies a numerical solver or proves closure for an arbitrary gas.

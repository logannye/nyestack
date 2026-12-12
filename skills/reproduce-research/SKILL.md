---
name: reproduce-research
description: Independently reconstruct a scientific finding or diagnose a reproduction gap. Distinguish regenerating an exhibit, rerunning a procedure, independently implementing it and testing transfer to new conditions.
---

# Recover the finding and locate the first divergence

Pick one consequential result. Pin the report version, question, conditions and inputs. Set tolerances from the stated precision, numerical conditioning or expected variation before inspecting the new result. A rounded table entry may leave the underlying value uncertain.

For a blind replay, the controller records the expected result separately. Give the reproducer the protocol, inputs, units and comparison rule. Preserve the computation and first result before revealing the original summary. If the expected answer is already known, including through inherited context, label the replay informed and check the discrepancy directly. Record prior exposure and shared dependencies in either case.

## Choose the strongest feasible check

- Rebuild a figure or statistic from the underlying observations without relying on its cached summary.
- Run the documented procedure from the original inputs in isolated state. Include training and selection when the claim concerns the learning procedure. Recover the code revision, data snapshot, parameters, seeds, dependencies and relevant hardware.
- For an independent implementation, derive the computation from the specification and use a different oracle or method where possible. Record shared components that could repeat the same mistake.
- For a broader claim, test a separate population, simulator or problem regime. Label every change from the original conditions and report the original replay separately.

Respect execution limits, data rights and release restrictions. Inspect unfamiliar artifacts before running them. Use authorized substitutes only for claims they can test. Record blocked checks and the smallest missing prerequisite.

## Diagnose a discrepancy

Compare intermediate observations in order, from case identity and transformation through model or solver output to aggregation and presentation. Find the earliest divergence that can explain the gap. Test one explanation at a time on a copy. Preserve the original outcome, including failed attempts. Challenge the comparator with an incorrect result and an equivalent representation. Use `analyze-research-evidence` for statistical compatibility.

## Example of a misleading reproduction

A report claims a quadrature rule integrates all cubic polynomials exactly on the interval from −1 to 1. Its example integrates x³ using the midpoints of two equal panels. Replaying the sum at −½ and ½ gives zero, as expected by symmetry.

Try x³ + x² under the same rule. The two values sum to ½ while the exact integral is ⅔. Reversing panel order preserves this discrepancy. The example reproduces and the universal claim fails.

For a claim that a guarantee improves practice, freeze a direct outcome, comparator with the same information, unit of replication, failure threshold and subgroup guards. Include an identity control and an intervention that should move the output. Derive the paired effects independently from the observations. Replay through the real interface when feasible. Distinguish a failed intervention from a valid negative result. Check whether the guarantee optimizes a different quantity from the one measured.

Return the tested scope, exact replay steps, artifact identities, discrepancy and verdict for each claim. Use `audit-paper-claims` to update affected conclusions.

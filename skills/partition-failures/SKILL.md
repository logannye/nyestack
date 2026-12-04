---
name: partition-failures
description: Separate a shared end-to-end failure into independently reproducible faults and component interactions. Use when multiple investigators reproduce the same failure and controlled substitution could give each a distinct assignment.
---

# Partition a failing workload

Pin the original workload, candidate, configuration and observable failures. Reproduce it. Select a comparison path with independently supported expected results, such as the last accepted implementation. Run it on the same input. Preserve individual observations even when the top-level command reports only one failure.

1. **Check that substitutions mean what you think they mean.** Identify replaceable stages, inputs and outputs, including units, data versions, clocks and persistent state. Keep the rest fixed. Verify the all-reference and all-candidate controls through the same harness. A substitute that changes timing, format or semantics can mask or invent a fault. Mark that comparison inconclusive and keep a shared owner until a faithful probe exists.
2. **Change one set of components at a time.** Compare candidate subsets against the reference path. Start with coarse splits for an expensive run. Test complementary sets, singletons and combinations suggested by changes in the observed failure. Two individually passing stages can fail together. Check removal of each member from a suspected failing set. State whether the set is merely the smallest found, minimal under the removals tested, or established across all subsets. Smaller configurations can behave differently again. For noisy results, repeat matched controls before attributing a change. Stop when another probe costs more than the work it could separate.
3. **Give each owner a distinguishing test.** Record the input, component versions, command, expected result and observed failure for each assignment. Keep an interacting set with one owner until another experiment justifies splitting it. Group secondary symptoms only when a substitution or repair supports their dependence. Component substitution localizes a reproducible failure condition. Naming the defective line or party requires further evidence.
4. **Preserve the full case.** Keep an integration owner and the original command. After each repair, rerun its distinguishing test, the original workload and the other failure observations. Report which failures disappeared, persisted or were unobservable. If the repair or base changed an interface, revisit the affected substitutions. For diagnosis-only work, leave executable checks and report which repairs still await confirmation.

For example, the candidate writer and reader may each pass when paired with its reference counterpart while their pairing reorders records. Give both to one owner with an input whose logical order differs from physical storage order. A separate filter that drops a boundary record even with the reference writer and reader can receive its own assignment.

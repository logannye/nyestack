---
name: control-statistical-error
description: Control false discoveries across hypotheses, repeated looks, selection and parallel research campaigns. Choose and audit a statistical error guarantee before accepting a result.
---

# Budget false positives across the whole campaign

Write the event that must be rare. For a family of safety claims a single false acceptance may matter. For exploratory screening the expected fraction of false discoveries may be the relevant risk. Fix one direction, population and independent unit for each null. Use [study design](../design-research-studies/SKILL.md) for effect sizes, precision, missing outcomes and power.

1. Count every chance to promote a finding. Include endpoints, subgroups, model versions, seeds chosen by score, interim looks, restarts and agents pursuing the same headline. Freeze the family and rule before seeing confirmation outcomes. A nominal 5% test repeated on 20 independent true nulls has probability 1 − 0.95²⁰ of at least one false rejection.
2. Match the control to the decision. For a fixed family, use a simultaneous bound or a validated stepwise procedure. For repeated looks, preallocate error across looks or justify an anytime-valid process under the actual filtration. A time-uniform guarantee for one test leaves multiplicity across tests open. For adaptive hypotheses, identify the fresh conditional evidence and prove the online rule applies.
3. Give one controller ownership of the ledger. Reserve before releasing feedback. Charge each look even if the worker times out after seeing a result. Reconcile actual access with [campaign history](../run-experiment-campaigns/SKILL.md). Check [prior exposure](../audit-data-exposure/SKILL.md) and require independent custody of observations. Missing history leaves confirmation open.
4. Recompute the decisions from the original units. Include a case that passes marginally and fails jointly. Check equality and a missed trial. Report the full roster, adjusted decisions, assumptions, effect sizes, intervals and smallest change that reverses the conclusion. A failure to reject cannot establish equivalence.

## Replay a fixed binary family

With this skill and engineering-mode installed together, run from this directory.

```sh
python3 -IB ../engineering-mode/scripts/science.py control-statistical-error examples/problem.json examples/evidence.json
```

Five initial wins trigger a nominal test at 5%, but miss their assigned 1/80 threshold. Six wins in the other stream pass its 1/40 threshold. Change the rejection list to include both to obtain a refutation of the reported decision. See the [method and limits](references/method.md) before using other observations.

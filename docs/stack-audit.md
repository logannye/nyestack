# Audit of cross-skill handoffs

**12 December 2026 · [Starting revision](https://github.com/logannye/nyestack/tree/f8b7f86d4e83f3fe309865ca45b9716bd2c58b90)**

The review covered the router, 70 engineering and product specialists and all 33 entries in the [research guide](../skills/engineering-mode/references/research.md). Two reviewers divided the entry points by that inventory. Their lists matched the 104 distinct files by name and digest. A separate review exercised the managed launcher in disposable repositories. The scope was integration across guides. A guide review alone establishes no claim about an application built using it.

## Failures reproduced on the starting revision

| Handoff | What could go wrong | Required behavior and control |
|---|---|---|
| Controller to worker | The worker wrote into the controller's current directory while a receipt identified an untouched result repository. | Start receipt-bearing workers at the resolved result repository root. An uncommitted note must block the receipt. A committed note must be in the recorded tree. Ordinary dispatch keeps its launch directory. |
| Assignment to command | A repeated task option silently erased the first assignment. A successful receipt could describe only the second. | Reject repeated singleton inputs before side effects. Preserve repeated paths, skills, guarantees and observations. |
| Task to guides | A line break dropped the second directive. Two bullets dropped both. | Preserve separate directives through brief, delivery and handoff. Keep wrapped negatives, quoted examples and mechanical edits outside the route. |
| Verification to integration | On a guide change, path policy selected release qualification. The independent plan also called for composition, lint and integration. | With the [planning options](../skills/engineering-mode/references/verification-gate.md#carry-the-plan-into-the-handoff), recompute the plan and include its skills. Compare plan digests on the current revision. A complete handoff still leaves missing observations on hold. |

## Decisions that need separate evidence

- **Joint budgets.** Reserve confirmation and integration first. Count committed grants even after a worker disappears. Reconcile final spend and prevent further spending under that grant before reuse.
- **Compatibility.** Agree on an interface before splitting implementation. Exercise coexisting versions and stored data, including rollback readers. A new producer and a new consumer can agree while an old reader silently corrupts the result.
- **Resumption.** Reconcile an uncertain effect at its destination. An unrelated read-only check can usually be repeated independently.
- **Study scope.** Cross study permissions with evaluation independence. The [tamarack case](../tests/routing/cases.json) includes all four combinations. Keep the expected answer with the controller for a blind replay. Report previous exposure when it has already occurred.
- **Assessment review.** Check assignment restrictions before asking a reviewer to see or solve an item. Preserve independent checks where permitted.
- **Guide selection.** Follow the decisions the task actually raises. Treat references to nearby specialties as conditional. Carry unresolved decisions to the owner of the combined result.

## Recheck the boundaries

From the checkout, run these with Python 3.10 or later and Git.

```sh
python3 -B -m unittest discover -s tests -p test_task_routing.py
python3 -B -m unittest discover -s tests -p test_verification_gate.py
python3 -B -m unittest discover -s tests -p test_skill_routes.py
python3 -B -m unittest discover -s tests/routing -p test_grading.py
```

The route suite checks catalog coverage, neighboring choices and relative links in the packaged Markdown, including the simple headings used by the guides. It cannot verify the meaning of every cross-reference. The CLI tests exercise real processes and Git trees. They assume an isolated controller and do not provide that isolation. The [client evaluation procedure](../tests/routing/README.md) assesses guide use and answer quality separately.

Five paired, read-only Codex tasks during development covered rollback, a common budget, research permissions, interrupted work and a spelling edit. Each version answered all five structured questions correctly. A reviewer blinded to version accepted four of five explanations in each arm. Both budget answers protected the shared cap, but omitted a baseline and explicit isolation of confirmation. The evaluator required a baseline although the scenario named none. The revised guides now ask the team to settle that choice before ranking. This small exercise provides no estimate of throughput, research quality or unattended fleet reliability.

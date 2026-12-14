# Progressive threshold activation

## Specify the experiment

Use the [science runner](../../engineering-mode/references/science.md) with a frozen [problem](../examples/problem.json) containing exactly `system` and `claim`. Give the [checker](../scripts/check.py) a separate [request](../examples/evidence.json) containing only `{"recompute":true}`. It derives the complete process from the model.

| System field | Meaning |
|---|---|
| `version`, `kind` | Integer 1 and the string `"threshold"`. |
| `thresholds` | One integer from 1 through 10⁹ per node. The length N is 1–256. |
| `weights` | N rows of N integers from 0 through 10⁹. Entry i,j gives the contribution from sender i to receiver j. Each active sender contributes once. |
| `seeds` | Distinct zero-based node IDs active at wave zero regardless of their own thresholds. An empty list is allowed. |

The claim has only `active`, a list of distinct node IDs predicting the entire final set. Both lists of IDs are unordered. The empty set is a valid prediction. Use one common integer scale for a receiver's threshold and all its incoming weights. Check the units and avoid rounding near equality.

## Read the evidence

Starting with the seeds, each wave adds all inactive nodes whose summed incoming weight from earlier active nodes meets or exceeds their threshold. New nodes contribute in the following wave. Contributors stay active indefinitely. A self-loop cannot start an activation.

The report lists the sorted `active` set and `waves` beginning with the seeds, including an empty seed wave when no nodes activate. Each entry in `activations` gives a node, wave, all positive earlier contributors, total weight and threshold. The contributors together suffice. Their individual necessity requires a separate calculation. Each `blocked` node reports its final weight and positive shortfall.

A matching set verifies the claim. On refutation, `missing` lists actual activations omitted from the prediction and `extra` lists predicted nodes that never activated. The witness budget is 4,096 contributor links summed over all activations after the seeds. A valid request exceeding that budget is unresolved and supplies no accepted set. Truncating links would change the problem.

## Why the final set is the least one

A set is closed when every outside node receives less weight from it than its threshold. Every closed set containing the seeds must include the first new wave, since extra active senders can only increase the weight. Induction gives the same inclusion for all later waves. Each nonempty addition consumes at least one inactive node, so the process stops. At that point the set is closed and contained in every closed superset of the seeds. Simply checking closure could incorrectly accept a cycle whose members would sustain one another but never start.

The checker validates the full matrix, then adds each active sender's row exactly once. Each wave scans N receivers, and recording the contributors for a newly active receiver scans at most N senders. Total work is O(N²) with exact integers, compared with O(N³) for rescanning all pairs on every wave. Beyond the input matrix, storage is O(N + L) for L recorded contributor links.

## Separate propagation from common exposure

Start each control from a fresh copy of the five-node example.

| Change | Expected waves | Interpretation |
|---|---|---|
| None | `[[0],[1,2],[3]]` | Two distinct earlier contributions suffice for node 3. |
| Set `thresholds[3]` to 4 | `[[0],[1,2]]` | The original claim overstates the extent by node 3. |
| Set `seeds` to `[0,1,2,3]` | `[[0,1,2,3]]` | The same endpoint results from a shared external shock. |
| Set `seeds` to all five IDs | `[[0,1,2,3,4]]` | Even the previously blocked node activates directly. |

These waves describe the fixed rule. To interpret them as measured time or causation, check the clock, external exposures and transition law against independent observations. A different update rule or a changing network requires a new analysis.

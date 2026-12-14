# Finite adaptive dynamics

## Freeze the law before replay

Record the interpretation of each state code, the tick duration and the order of operations. A policy ID can name an entire rule for choosing an action from observations. If the rule for learning also changes, encode its current version in memory. For a slower update every third tick, include a phase in memory and update the slow variable only at the prescribed phase. Encode a topology by an ID for the entire link pattern.

The [checker](../scripts/check.py) takes a problem with exactly `system` and `claim`. The only [evidence](../examples/evidence.json) is `{"recompute":true}`. Freeze the problem independently of the evidence. Use these five system fields.

| Field | Meaning |
|---|---|
| `kind` | `"adaptive"` |
| `version` | Integer 1 |
| `shape` | Four positive counts for environment, policy, memory and topology in that order. Their product N is at most 1024. |
| `initial` | Four integer coordinates, each from zero through its count minus one. |
| `next` | N successor vectors in the same encoding. List one per input vector in lexicographic order, starting at all zeros with topology changing fastest. |

A row gives the complete next state after one tick. Every row must be defined, including those outside the original orbit that a control could visit. Check that these counterfactual rows have a defensible meaning. If some are unknown, leave the corresponding scientific conclusion open. A clamp replaces just the named **successor** coordinate with its initial value on every tick. This tests a particular intervention at a tick boundary. To block an intermediate computation within a tick, expose its stages explicitly.

## Ask one question

The top level of `details` describes autonomous learning. `frozen_policy` and `frozen_topology` each describe a separate run from the same initial state. Every closed run gives a `prefix` of transient states followed by a `cycle` starting at its first visited member, without duplicating its return. The `period` counts ticks in the cycle.

- `{"period":2}` asserts the least eventual period of the full autonomous state. Supply an integer from 1 through 1024.
- `{"safe":[0,2]}` asserts that the autonomous environment stays in the listed set forever from this start. Use distinct environment codes. An empty set fails immediately. Each run gives `first_exit`, the earliest violating tick starting at zero, or null for containment.
- `{"force":[0,1,1],"realizable":false}` asserts that the autonomous policy sequence cannot repeat this word forever from tick zero. Use true to assert that it can. Supply 1 through 1024 policy codes starting with the initial policy. After each transition replace only the next policy with the next code, wrapping the word. The `forced` report includes `first_mismatch` when a proposed policy first differs from the imposed one. Its tick identifies the successor. Inspect `details.realizable` for the actual answer, especially for a verified negative claim.

For the forced run the state includes the schedule phase, equal to tick modulo word length. The output projects to four coordinates in time order. Equal vectors at different phases can have different futures. Even two identical copies of a shorter word can lengthen the reported clock period. A repeat of the augmented state closes the proof. If no such repeat occurs by tick 1024, `forced.trace` gives ticks 0 through 1023. An observed mismatch still settles impossibility. Otherwise the result is `unresolved`. For example, a 33-position ring advancing one position and toggling a policy each tick has joint period 66. A 32-tick schedule alternating those policies returns to its original phase and joint state only at tick 1056. Use the equivalent two-tick word to settle realizability.

## Why replay suffices

The first repetition of a complete state in a deterministic table forces all subsequent states to repeat by induction. The intervening states are distinct, which rules out a shorter period. The transient and one cycle cover every reachable state from the specified start. Before the first forced mismatch, the two paths coincide by the same induction. A mismatch prevents the learner from following the word, even if the paths rejoin later. If proposals match through the closing edge, repetition preserves agreement forever.

Without forcing each run closes within N transitions. With a word of length L there are at most N times L augmented states. Using a first-visit table gives expected time and storage bounded by O(N + L + min(NL, 1024)) under constant expected dictionary access. All arithmetic uses exact integers.

In the [example](../examples/problem.json), environment 1 marks a policy and link mismatch on the preceding tick. The rule toggles both bits. Clamping either bit breaks their alignment, even though each clamped orbit also has period two. Comparing periods alone would miss the effect. Evidence for another initialization, a stochastic update, stability under perturbations or the behavior of a deployed learner requires separate checks.

# Check a finite system

Fix the update order, time unit, allowed choices and observation before selecting a law. A change to any of them can change the answer. The [proof table](proof-systems.json) gives the assumptions, receiving theorem and counterexample for each question.

## Why the observation matters

Four sites form a ring. At each tick one site, chosen uniformly, copies its clockwise neighbor. The high bit is the first site. Ask for the chance of agreement by the end of two ticks. There are sixteen ordered pairs of choices.

| Start | Votes for one | Choices at the first tick that leave the state unchanged | Schedules reaching agreement |
|---|---:|---:|---:|
| `1100` | 2 | 2 | 2 of 16 |
| `1010` | 2 | 0 | 4 of 16 |

The vote count loses the adjacency information needed to answer the question. Even with all four bits, counting each distinct successor once would replace the first row's one-half chance of staying put with one third. [RingVote](RingVote.lean) checks the two laws and the concrete path from 1100 through 1000 to 0000.

A second choice concerns the event itself. A bit that starts inside, leaves and returns has hit the target and ends inside. It failed to stay inside after its first entry. [VisitRecord](VisitRecord.lean) derives all three answers from the same ordered events.

```sh
LIB=skills/engineering-mode/scripts/proof_library.py
python3 -IB "$LIB" find --guide analyze-collective-dynamics
python3 -IB "$LIB" show site-law consensus returns --sources
```

Use the [replay instructions](foundations.md#inspect-and-replay) to check a selected set under independently approved provider and tool pins. For a new question, prove that the proposed observation preserves the requested answer. The [measured range](ObservableRange.lean) includes every state with an admitted reading, even states outside the designated starts.

## Choose a receiving theorem

| Question | Library keys | What must be supplied |
|---|---|---|
| [Can an enabled policy preserve safety?](SafetyGame.lean) | `safe-game` | All replies to each move. A winning policy must have a reply. Strictly descending ranks exclude rival states. |
| [Where is the shipment?](Transit.lean) | `stock` | Available stock and the amount in transit. The next shipment cannot fund the current departure. |
| [Which coefficient is identifiable?](PlantProbe.lean) | `plant`, `observed-range` | Signed measurements on a common scale. Controlled readings fix the difference. An independent input fixes the second coefficient. |
| [Does the magnitude halve?](SampledLoop.lean) | `feedback` | Exact zero-delay steps. A trajectory of any finite length exists on a suitably scaled grid. One tick of delay can turn state 2 into 5. |
| [Does uncertainty stay inside the allowed band?](Disturbance.lean) | `robust-band` | Gain, sensor error and shock bounds in eighths of a unit for the signals. A repeated error keeps the same value within a tick. |
| [Could the relay have forwarded the message?](ContactPath.lean) | `timed-path` | Feasible paths and closure of the arrival table. Departure may equal receipt. Each transit takes positive time. |
| [Which nodes activate?](Cascade.lean) | `cascade` | Seed roster and nonnegative contributions. Check each round and stability. A cycle with no seed cannot justify itself. |
| [Can two identical baseline laws disagree after a flip?](Counterfactual.lean) | `matched-flip` | Identical external inputs. The two agreement probabilities after a flip are 11/16 and 3/16. |
| [What follows from pairwise independence?](FairTriples.lean) | `fair-triples` | Fair binary marginals and uniform pair projections. The mass of three zeros can range from zero to one quarter. |
| [Can the target law be recovered?](PrefixDensity.lean) | `prefix-density` | Equal positive totals and target mass zero on source-null leaves. The observable event uses a finite prefix. |
| [What counts toward the family error bound?](LookBudget.lean) | `false-rejections` | A single joint law, valid marginal bounds and coverage of every possible false alarm, including an interrupted attempt. |
| [Can a forecast cross its threshold?](Posterior.lean) | `conditional` | Positive evidence mass and an error tolerance on the same scale as the decision. Two readings share one latent bit. |

## What replay checks

The proof reader reconstructs the law, its use and its challenge under the selected Lean version. The separate repository comparison also imports the earlier finite-horizon game theorem and connects it to the greatest fixed point under the example's availability hypothesis. It checks every one of the 256 kernel weights for this four-site rule, all six coordination laws, program decisions and reversed observations.

```sh
python3 -IB tests/check_systems.py --checkout --lean "$LEAN_BIN"
```

The program comparisons cover the named calls. General use still requires an argument about the selected implementation, model and input. The mathematical conclusions are conditional on the stated equations, distributions and schedules. They confer no authority to run a controller or adopt a claim about a physical system.

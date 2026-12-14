# Compare stationary ordered pairs

The [example](../examples/problem.json) describes a finite, time-homogeneous discrete-time chain. Ordinary reversal interchanges the endpoints of one tick and leaves the labels themselves unchanged. For odd variables, time-dependent protocols or a different physical reversal, derive the correct comparison separately.

| Input | Exact meaning |
|---|---|
| `system.version`, `system.kind` | Integer 1 and `currents` |
| `initial` | Proposed stationary law π on 1–64 states |
| `transition[i][j]` | Probability of j next given i now. Every row and π are nonnegative and sum to one. |
| `symbols[i]` | Observed label of i. Use consecutive integers starting at zero. |
| `claim.balanced` | Boolean asserting whether detailed balance holds on all state pairs |
| `claim.visible` | Boolean asserting whether any observed pair has a nonzero net current |

Use integers or signed fraction strings with positive denominator and up to 32 digits per part. Supply exactly `{"recompute": true}` as evidence. A common denominator requiring over 512 bits leaves the result unresolved. The direct computation uses quadratic work and storage in the state count, counting rational arithmetic operations.

Compute ordered mass F(i,j) = π(i) P(i,j). If any column sum differs from π(j), refute the stationarity premise with the first differing state. Otherwise the row and column sums agree. Detailed balance holds exactly when J(i,j) = F(i,j) − F(j,i) vanishes on all pairs. Retain zero-mass states. A one-way transition out of an unoccupied state contributes zero.

Report both matrices under `state` and after summing F by endpoint labels under `observed`. Each witness uses the first nonzero pair with smaller index first. Its sign determines the direction. The maximum absolute current can occur elsewhere. A label process can retain longer memory even when every observed pair balances.

## Why the sensor can fail

For any set of states, outgoing mass plus crossings into the set equals incoming mass plus crossings out. Internal edges contribute equally. At stationarity the two crossing masses coincide. Thus **every stationary binary observation has zero one-step net current**, even for a chain circulating in one direction. This says nothing by itself about longer paths.

[Currents.lean](Currents.lean) proves the cut identity and its stationary consequence for every finite list of directed edges with natural weights and every Boolean label. Multiply rational joint masses by a common positive denominator to use the theorem. The premise concerns the chosen set's mass in both marginals. The shipped runner separately checks every state's marginal. Proof replay tests connect scaled CLI pairs to the theorem and reject an altered observation. The theorem does not certify the parser, the origin of the transition law or an empirical stationarity assumption.

## Matched controls

Give both off-diagonal destinations probability 1/2 in each row of the example. All three states still have probability 1/3, but all currents now vanish. Instead transpose the original transition matrix. This preserves the uniform law here and reverses each state current while leaving the binary ordered pairs unchanged. For nonuniform laws, simply transposing a transition matrix need not yield a stochastic matrix.

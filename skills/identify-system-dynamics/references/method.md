# What the calibration identifies

Use the [shared linear system](../../engineering-mode/references/cybernetics.md). Fix the clock, state basis, known applied inputs and disturbance-free calibration outside the worker. The three questions below are independent. A closed-loop trace can have poor excitation even when the underlying plant is both reachable and observable.

## Supply measurements

In addition to `system`, the problem contains `claim` with exactly four fields.

| Field | Meaning |
|---|---|
| `samples` | 1–128 records, each containing only `x`, `u` and `next`. Their respective vector lengths are n, m and n. |
| `fit` | `unique` or `ambiguous`. Both assert that the supplied A and B agree with every sample. |
| `observable` | Boolean for full nominal observability of (A, C). |
| `reachable` | Boolean for full nominal reachability of (A, B) with unconstrained inputs. |

The evidence is exactly `{"recompute": true}`. The checker reads all observations from the pinned problem. Each record is a separate one-step measurement of the complete state with zero process disturbance. The checker requires the initial state and applied action within their boxes. The measured successor may fall outside. Records can come from separate resets. Their order does not establish a trajectory.

Calibration can use an external input instead of the operating controller. The checker ignores K, observation delay and deployment noise bounds when fitting A and B. C is given. Hidden states, estimated measurements and uncertain timestamps require separate identification arguments. For noisy data, propagate errors or bound the set of fitting models before making a claim about the physical plant. A nominal fit alone cannot justify a noise model.

## Reconstruct the plant

Stack rows [xᵀ uᵀ] into D and the corresponding successor rows into T. Solve D [A B]ᵀ = T by exact row reduction. The same elementary row operations act on every target column. The checker also substitutes the specified A and B into every original sample.

- A zero coefficient row with a nonzero transformed target proves that no linear map fits the complete calibration. The result is `refuted` with fit `inconsistent`. Replay the `conflict` weights on the original zero-based sample indices. The weighted x and u both vanish while the weighted successor is nonzero.
- When a solution exists, `particular_A_B` reports one with free coefficients set to zero. A direct mismatch with the named plant yields `refuted` with fit `excluded` and the first disagreeing sample.
- At rank n + m the solution is unique. At lower rank, add a nonzero vector in the kernel of D to one row of [A B]. The resulting `alternative_A_B` gives exactly the same predictions on every recorded row. This is ambiguity over unrestricted rational coefficients in the fixed coordinates.

The checker selects a differing column with a nonzero permitted radius and scales its coordinate vector to keep the initial state, input and both nominal successors inside the boxes. This `probe` distinguishes the two predictions under full-state readout. A null probe means only locked input columns can vary. Check reset feasibility, sensor access and disturbance margins separately. Rational diagnostics can exceed the encoding limits for a new input. Recompute a representable probe before replay when necessary.

## Distinguish the structural ranks

Stack C, CA, …, CAⁿ⁻¹. A vector in the right kernel changes the initial state without altering these noiseless outputs under identical known inputs. The checker returns `observability_rank` and `unobservable_basis`. The Cayley–Hamilton identity extends this equality to all later samples.

Concatenate B, AB, …, Aⁿ⁻¹B horizontally. Its columns span states reachable from zero in n steps by superposition. Later powers add no new directions by the same identity. The checker reports `reachability_rank` and a basis of the left kernel as `unreachable_normals`. A normal annihilates the effect of every input sequence from zero. Actuator bounds can obstruct reachability even at full rank.

Compare both ranks with n. The checker refutes a false rank claim even when the model fits. For example, set C to zero in the sample problem and keep `observable` true. The full-state calibration remains unique while every initial state becomes invisible to that sensor.

## Scope and cost

The runner rejects invalid shapes, unknown fields, non-Boolean decisions and out-of-box calibration inputs. Each rational vector inherits the shared magnitude and common denominator bound. With s records, elimination acts on at most 128 rows, 12 coefficient columns and 6 targets. Its work is O(s(n + m)²) rational operations. Each structural matrix has at most 36 rows after transposing the reachability matrix and at most 6 columns. Arithmetic cost depends on intermediate integer sizes. A tiny nonzero pivot still counts as exact. Assess conditioning and measurement error before using that rank in practice.

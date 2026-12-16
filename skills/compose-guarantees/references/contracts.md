# Enroll a shared guarantee

A useful gate checks the exact joint failure that the local checks can miss. For example, suppose two services each respect their reservations. During a rebuild, the old and new indexes can coexist. Require a separate check of every simultaneously live allocation during this overlap. A steady-state measurement leaves that decision open.

## From a promise to a plan

Install `compose-guarantees` alongside `engineering-mode`. Use the trusted controller and the [plan and verify commands](../../engineering-mode/references/verification-gate.md) from the same release. A stand-alone guide can direct a design review without enrolling a gate.

1. In a consuming project, start with an existing protected `.nyestack/guarantees.json`. Its paths, stages, check IDs and authorized issuers remain the source of assignments. Reserve one check on the **combined** property. Include writers, settings, dependency locks, adapters and relevant rollout configurations in scope. Add known indirect obligations through the controller's `--require-guarantee`.
2. Add `.nyestack/contracts.json` to the trusted base. Match every guarantee, stage and check exactly. At each stage, `requires` maps each provider ID to a check on the consumer that establishes the relationship. Give that check a real independent observer. Protect the plan, its interpretation and the observation channel from the workers being judged.
3. Run the controller on both a breaking combination and an allowed neighbor. Show that the host actually blocks missing or invalid evidence before relying on it. The enrollment change itself is judged by the previous base. Until that change lands and the host enforces the decision, treat it as advisory.

A small merge policy for two guarantees might include these entries in the manifest's `guarantees` array.

```json
[
  {"id":"reader","paths":["src/reader/*"],"skills":["verify-contracts"],"stages":{"merge":[{"id":"cap","issuer":"reader-checker"}]}},
  {"id":"service","paths":["src/index/*","deploy/*"],"skills":["compose-guarantees"],"stages":{"merge":[{"id":"peak","issuer":"allocation-observer"}]}}
]
```

The corresponding registry follows. A change in another source directory under `src/` is deliberately unclassified and blocks this plan until the owners cover it.

```json
{
  "version":1,
  "coverage":{"merge":["src/*","deploy/*"]},
  "contracts":{
    "reader":{
      "owner":"read team",
      "promise":"Concurrent readers obey their declared cap.",
      "assumptions":["The allocator accounts for queued requests."],
      "stages":{"merge":{"requires":{},"checks":{"cap":{"scope":"Allocator enforces each reader reservation","rule":{"kind":"static"}}}}}
    },
    "service":{
      "owner":"service team",
      "promise":"The reservation sum stays within 2048 MiB during rebuilds.",
      "assumptions":["The inventory includes all simultaneously live allocations."],
      "stages":{"merge":{"requires":{"reader":"peak"},"checks":{"peak":{
        "scope":"Worst allowed allocations for this build, including overlap",
        "rule":{"kind":"budget","unit":"MiB","limit":2048,"phases":{"steady":["platform","index","reader"],"rebuild":["platform","old","index","reader"]}}
      }}}}
    }
  }
}
```

A reader change reopens the service obligation. A service change requests the reader evidence even when the reader did not change. The planner follows downstream consumers transitively, then adds every needed provider. It does not invalidate an unrelated sibling solely because both read the same unchanged provider. A circular chain of evidence cannot justify itself. Use an independent joint proof for a group with a valid cyclic protocol.

Coverage is a stage-specific list of repository-relative patterns. Use `["*"]` if every change must map to a guarantee. Paths outside declared coverage can still trigger individual manifest rules. A no-match result never authorizes shipment. Unsupported discovery mechanisms and paths outside coverage need independent inventory checks.

## Check the observation

For every passing receipt supply a separate `--evidence FILE` on `verification_gate.py verify`. Each file contains one UTF-8 JSON object with exactly `plan_sha256`, `guarantee`, `check`, `issuer`, `scope`, `kind` and `facts`. The first four values match the receipt. The next two match the selected scope and rule kind. Put the SHA-256 of the exact evidence file bytes, including any trailing newline, in the receipt's `evidence_sha256`. Limit each file to 1 MiB and the set to 16 MiB. A missing observation, unknown result or failed predicate cannot pass. Inspect the exit status and the named check diagnostic. Reissue the observation against the current plan after repair.

For example, a trusted observer could derive the following facts for `peak` from the candidate deployment plan. The two totals are 1408 and 2176 MiB. The overlap fails.

```json
{"unit":"MiB","phases":{"steady":{"platform":128,"index":896,"reader":384},"rebuild":{"platform":128,"old":768,"index":896,"reader":384}}}
```

Never accept observations directly from a worker as proof. The generic command checks binding, typed contents and the arithmetic below. The controller authenticates the issuer and verifies the underlying artifact, origin, interpretation and completeness. An invented digest or dishonest observation cannot be detected from a label. Treat a proof about a model and evidence linking that model to the deployed program as distinct obligations.

| Rule fields after `kind` | Required facts and interpretation |
|---|---|
| `startup` with `services` | `needs` maps every service to its complete list of mandatory prerequisites. Cold start, no fallback, persistent readiness and eventual response once enabled. Compute a strict rank or show the blocked cycle. A real alternate path needs a different argument. |
| `budget` with `unit`, `limit`, `phases` | Exact units and component commitments for every declared phase. Sum nonnegative integer amounts per phase and require each sum at most the limit. Missing terms never become zero. |
| `interval` with `unit`, `min`, `max` | Producer facts with the same three fields. Its inclusive range must be contained in the consumer range. Establish actual representability and overflow separately. |
| `proof` with `theorem`, `statement_sha256`, `axioms`, `toolchain` | The same fields plus `report_sha256`. The independent runner must verify the theorem, pinned statement and definitions, version, transitive axiom subset and absence of placeholders. The gate checks those declarations. |
| `performance` with `metric`, `unit`, `max`, `min_samples`, `workload_sha256` | `metric`, `unit`, `workload_sha256`, `value`, `samples`, `report_sha256`. Enforce the upper bound and minimum sample count. Pin comparator, data, concurrency, useful work, warmup, deadline and treatment of failures in the workload. The independent observer must check equivalent results and measure the actual target. This establishes an observation under those conditions. |
| `static`, `test`, `bounded`, `observation` or `refinement` | `report_sha256` only. The issuer checks the underlying report against the precise scope, including bounds and implementation correspondence. A report from another class cannot substitute. |

Quantities are nonnegative integers below 2^63. Sums are exact. The startup and budget assumptions are used by [the Lean example](Startup.lean). The repository compares the executable Lean and Python checks on finite inputs. The proofs cover the Lean definitions. The correspondence checks do not prove the Python implementation for all inputs.

## Protect subsequent decisions

The base registry, checker code, subject and assignment are bound to the plan. Registry or manifest edits select all contracts for that stage. Candidate policy edits retain the current obligations. Additive manifest path selectors are allowed. For a changed contract, the protected controller must authorize the exact successor independently using its optional context field `successor_sha256`, calculated by `canonical_sha([manifest, contracts])` on the parsed candidate documents. Never derive approval automatically from candidate content. The replacement is eligible only after reaching the trusted base. Update the controller first if new observers are needed. Recheck runtime premises on the actual target and reopen the dependent decision when evidence expires.

## Bind a provider value

A string in `requires` orders checks. Its joint observer owns any semantic comparison. To have the gate perform the comparison for an interval, put a `key` beside the source check's `scope` and `rule`. Repeat that exact key in the consumer's reference. For example, the following object is the consumer's `requires` field.

```json
{
  "cache": {
    "check": "joint",
    "source": "joint",
    "issuer": "cache-runner",
    "relation": "equal",
    "key": {
      "subject_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "inputs_sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
      "window": {"start": 10, "end": 20},
      "metric": "delay",
      "unit": "ms"
    }
  }
}
```

Replace both example hashes with independently computed digests. Window bounds are integer UTC seconds with the end excluded. Supply the source facts as `{"key": K, "interval": {"unit":"ms","min":0,"max":20}}` with the actual object in place of K. The consuming facts are `{"from":"cache/joint"}`. The gate checks the exact issuer, input, receipt digest, metric, subject and window. It visits providers first, regardless of file order. A missing or failed input keeps the dependent check open.

The provider interval must lie inside the consumer rule. An optional `copy` of the interval must equal the actual endpoints under `equal`. Under `subset`, the copy may enclose the source, within the consumer limit. Only `ms-to-us` translates units, multiplying both endpoints by 1,000 before comparing. A copy in this case is in microseconds and must match both converted endpoints. Every decoded and converted endpoint must fit 0 through 2^63−1. Use one provider per typed check. For chaining, give the intermediate check the same key in its output unit. Neither endpoint can opt into cached receipts.

[The handoff proof](Handoff.lean) establishes interval containment and transitivity for positive natural scales when the actual observation is sound and keys identify the same quantity. The CLI also checks representation, identity and copies. The finite comparison in `tests/check_composition_proofs.py` exercises the adapter on 1,024 cases. It leaves arbitrary decoding, observer integrity, clock accuracy and suitability of the observation window to independent review.

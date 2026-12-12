# Check a systems property on a combined revision

Start with the [guarantee manifest and contract registry](contracts.md). Install `engineering-mode`, `compose-guarantees` and each selected specialist alongside one another from the same trusted release. The examples use Python 3.10+ and Git. The signed mode also uses OpenSSH with Ed25519 and SSH signature support.

The project controls selection, evidence production, trust and enforcement. Run candidate code with no signing keys or status-writing permissions. A trusted observer reads the candidate as data or retrieves results from an isolated execution, independently evaluates the asserted property, and attests exactly what it observed. The controller must protect the assignment, obtain the current environment and require a passing decision at the host. No guide can do that by itself.

## Try one check

```sh
scripts="$HOME/.agents/skills/engineering-mode/scripts"
python3 -IB "$scripts/try_specialists.py" design-algorithms --inputs
python3 -IB "$scripts/try_specialists.py"
```

The first command shows the policy, accepted facts, defective facts, witness and hold reason. The second expects all ten installed checks to accept and reject their respective controls. Both commands simulate the observation channel. For a two-parent Git rehearsal with fresh signing keys run `python3 -B -m unittest discover -s tests -p test_attestation.py` from a trusted NyeStack checkout.

For the ranking example, add `design-algorithms` to the manifest guarantee's skills. Put this rule inside its corresponding check in the trusted registry.

```json
{
  "scope": "Best record on the fixed four-record snapshot, with at most one candidate from each shard",
  "rule": {
    "kind": "specialist",
    "skill": "design-algorithms",
    "policy": {"scores": [0,1,0,0], "shards": [[0,1],[2,3]], "k": 1, "tie": "id-asc"}
  }
}
```

An observer must recover the actual candidates sent by the shards and the final IDs. The facts `{"sent":[[1],[2]],"result":[1]}` pass. Sending ID 0 instead of 1 fails even if communication stays within budget. The deployed checker and its code digest come from the trusted installation. Never resolve a checker from a path supplied by a worker.

Use the same `specialist` wrapper with each [guide's example](../../engineering-mode/scripts/try_specialists.py). Pin the policy before generating observations. A synthetic witness tests the predicate on those facts. It cannot establish that a production observer is complete.

| Specialist | Protected promise and required observation |
|---|---|
| [reconcile-data](../../reconcile-data/SKILL.md) | Independent inventory versus actual delivery, including retry and revision identity |
| [verify-incremental-computation](../../verify-incremental-computation/SKILL.md) | Visible rows against a fresh reconstruction at each pinned cut |
| [verify-memory-safety](../../verify-memory-safety/SKILL.md) | A buffer's initialized ranges, borrowers, cancellation, last use and release in a captured generation |
| [verify-atomics](../../verify-atomics/SKILL.md) | The orders and thread events of a constrained atomic publication, including a real read of the published value |
| [verify-failure-atomicity](../../verify-failure-atomicity/SKILL.md) | Repeated readbacks at each required interruption boundary, including acknowledgment |
| [enforce-authority](../../enforce-authority/SKILL.md) | Effective permissions and observed writes at the recipient, including after a revocation |
| [protect-data-flow](../../protect-data-flow/SKILL.md) | Paired channel observations, private variation and sensitivity of authorized views |
| [design-algorithms](../../design-algorithms/SKILL.md) | Exact selection under a common comparator, shard membership and transfer bound |
| [verify-numerics](../../verify-numerics/SKILL.md) | Errors and inclusive threshold decisions relative to independent rational values |
| [optimize-kernels](../../optimize-kernels/SKILL.md) | Full vectors and tails, fallback, completed work and paired elapsed times |

## Check a derived view

Use `reconcile-data` to check source coverage. Use `verify-incremental-computation` to compare readbacks to the history that reached the application. Use **derived-view** to require both claims about the *same* history. The gate validates and fingerprints both installed checkers. Include both skill names in the guarantee's `skills`. Put this rule in the trusted check and pin its scope, observer and snapshot before collecting results.

```json
{
  "kind": "derived-view",
  "source": {
    "snapshot": "prices-4",
    "expected": [["a", 1, 5], ["b", 1, 3], ["a", 2, 4], ["b", 2, 4]],
    "allow_retries": true
  },
  "cuts": [2, 4]
}
```

Use an independent inventory for `expected`. Give an approved observer access to the actual delivery log before deduplication and the consumer's published readbacks. Bind the snapshot identifier to the exact source and replay scenario in trusted configuration. Supply one facts object for both checks. An example that passes is

```json
{
  "snapshot": "prices-4",
  "events": [["a", 1, 5], ["b", 1, 3], ["a", 2, 4], ["b", 2, 4]],
  "views": [
    {"after": 2, "rows": [["a", 1, 5], ["b", 1, 3]]},
    {"after": 4, "rows": [["a", 2, 4], ["b", 2, 4]]}
  ]
}
```

- Each row is `[key, revision, value]`. Keys and snapshot IDs are printable strings of 1–128 characters without outer whitespace. Revisions are positive signed 64-bit integers, ordered within a key. Values are signed 64-bit integers, text with the same limits or null for a deletion. Pin a consistent canonical representation before comparison. Keep sensitive data outside reports and logs.
- Both source and delivery lists accept up to 4,096 rows within the [gate's input limits](../../engineering-mode/references/verification-gate.md). Source identities must be unique. Exact redelivery requires `allow_retries`. Start from an empty view. The 1–64 strictly increasing cuts count deliveries, including retries, starting at zero or later. The last cut must equal the length of the delivered history. Use a different pinned scenario for a different length.
- At each cut, select the greatest revision per key in the delivered prefix and hide the deleted rows. Supply exactly those visible rows in any order. A later correction cannot repair an incorrect earlier publication. Coverage applies to the entire history. An intermediate cut asserts correctness relative to the observed prefix. If a cut must also cover a particular set of source revisions, check that prefix against its own inventory.
- For separate checks, use the `specialist` wrapper. The `reconcile-data` policy is the source object, and its facts contain only `snapshot` and `events`. The `verify-incremental-computation` policy contains `snapshot` and `cuts`, and its facts use the full shape above. Independent checks on unrelated captures cannot clear a joint claim.

Run the installed `try_specialists.py derived-view --inputs` to replay the good case and two failures. Substituting retries for both corrections fools a rebuild using that same incomplete history. Publishing the future corrections at the first cut violates the view promise even when the final result is correct. All three examples preserve the final total of eight.

The [proof](../../verify-incremental-computation/references/Replay.lean) assumes each revision of a given key always has the same payload. Keeping the maximum revision, including a deletion, makes resumption consistent with replay and gives equal answers for equal revision sets. The [driver](https://github.com/logannye/nyestack/blob/main/tests/check_replay.py) checks a finite correspondence to the Python predicate. The observer must still establish the original inventory, actual history and published state. The check does not measure elapsed time, prove progress or authorize publication.

## Discover inputs before planning

Declare optional `"dependency_stages":["merge"]` at the root of the trusted contracts file. For each such stage supply `context.dependencies` with exactly `base`, `candidate` and `inputs`. The first two are full commit IDs. The last maps **every** guarantee at that stage to a nonempty, sorted, duplicate-free list of exact repository-relative paths. Use the union of the transitive inputs before and after integration. A changed discovered input seeds its guarantee even when a path selector missed it. Existing downstream invalidation then runs. Missing assignments, stale revisions and uncovered changes inside declared coverage block the plan.

For a closed set of flat Python modules, a trusted controller can run the [import collector](../../assess-impact/scripts/collect_imports.py) on Git blobs.

```sh
python3 -IB "$HOME/.agents/skills/assess-impact/scripts/collect_imports.py" \
  --repo "$CHECKOUT" --base "$BASE" --head "$HEAD" --candidate "$CANDIDATE" \
  --entry ranking=rank.py --entry service=api.py
```

Use its JSON output as the dependencies field. This collector requires ordinary UTF-8 modules in the repository root with simple absolute imports and the same entry points present in both trees. It counts syntactic imports even on conditional paths. It cannot establish the absence of dynamic loading. For packages, generated code, external libraries, configuration or native sources, collect the real build and runtime inputs independently. Freeze the collector identity, toolchain, relevant environment and outside dependencies in `config_sha256`. Use a wider inventory if coverage is uncertain. For projects without a complete inventory, disable reuse and keep any affected release decision open.

## Check a joint property

The following rule kinds use the same scope, plan digest and evidence channel. [Executable fixtures](https://github.com/logannye/nyestack/blob/main/tests/test_systems.py) exercise legal and defective observations in the source repository.

- **effects**. Pin `actors` by name. Each has exact sets of `reads`, `writes`, `transfers`, `emits` and `capabilities`. Pin `links` of the form `{"provider":"ranker","consumer":"trimmer","property":"order","value":"exact"}`. Observed facts contain `actors` with the same sets plus `provides` and `needs` maps of property to string value. Every need must have a checked link. Record comparator, snapshot, units and version as distinct properties when they matter. A matching label needs an observer that establishes its meaning. Include the provider in the consumer's stage `requires` to reopen the check when the provider changes.
- **resources**. Pin `limits` by resource and `required` mapping each allocation ID to its resource. Facts supply `events` with `op` of acquire or release, `id` and a positive integer `amount`. Every required ID must be acquired and released once for the same amount. Observe actual release after the last user, including overlap during retry and cancellation. The checker measures each peak in this history. Other possible histories need separate evidence.
- **throughput**. Pin `workload_sha256`, `offered`, `max_failed`, `min_per_second`, `baseline_per_second` and `max_regression_bps` in basis points. Facts contain that workload digest, disjoint counts `correct`, `failed`, `timed_out`, `rejected`, and `elapsed_ns`. Count useful completions inside the observed window. Meet the absolute and relative floors using exact integer arithmetic. Report latency and uncertainty separately with `measure-performance`.
- **controls**. Pin `oracle_sha256`, `min_cases`, `mutations` mapping each defective variant to its expected failed assertion, and `alternatives` listing legal variants. Facts include the oracle digest, integer `seed`, `cases`, `baseline` and `restored` equal to pass, and an `alternatives` map of passing results. Each `mutations` entry needs `status` detected, the intended `assertion` and `replay_sha256`. Retain the minimized reproducers. The observer must interpret the actual results and preserve timeouts and surviving variants.

## Authenticate an observation

Use the signed mode for independent runners. The base registry's optional root `observers` maps every manifest issuer to a unique public key and an authorized workflow. A key is the base64 body of an Ed25519 public key, without the algorithm prefix or comment. A workflow is a lowercase identifier. Keep the private keys separate and restrict each to its own trusted observer. A signature authenticates the holder's statement. It cannot establish who operated an unrestricted key. Withdraw compromised keys from the trusted controller immediately and approve a replacement registry separately.

1. Pin `context.runs` to a trusted mapping from each selected issuer to `{"id":"job-42","attempt":1}`. Use one assignment per issuer. Obtain the identity and attempt through the controller, independently of the report. Use the usual [plan command](../../engineering-mode/references/verification-gate.md). Each observation binds to `plan_sha256` unless `composition.reusable` has an entry for its `guarantee/check`.
2. The authorized observer constructs a JSON statement with exactly `issuer`, `workflow`, `run`, `guarantee`, `check`, `binding`, `status`, `facts` and `report_sha256`. Use the selected binding above, the exact run object, a status of pass, fail or unknown and the SHA-256 of the actual nonempty report bytes. When facts contain a report digest it must match. Do not sign candidate-supplied summaries. Record reviewable assertions, check coverage and independently derived facts.
3. Serialize the statement using Python `json.dumps(statement, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")` with no final newline. Sign these bytes with [OpenSSH](https://man.openbsd.org/ssh-keygen) using namespace `nyestack-observation-v1`. Send a JSON object with `statement` as an object, `signature` as the armored signature string and `report` as standard base64 of the actual bytes. Retain the original. The verifier does not download evidence.
4. Invoke the ordinary verify command with one `--attestation FILE` per selected check, omitting raw receipt and evidence options. Signed enrollment rejects unsigned inputs. Every signature, run attempt and report digest must match. The same typed predicates still run. The controller should treat every nonzero exit as a blocked promotion. Limit each bundle to 1 MiB and total evidence to 16 MiB with at most 256 selected signed checks.

## Share a computation without sharing approval

For a deterministic, independent, signed merge check of kind static, bounded or proof, a protected check may add a sibling of `scope` and `rule` named `reuse`. Supply `toolchain_sha256`, `oracle_sha256` and `independent`, a list of reviewed patterns to exclude from the input key. Start with an empty list. Exclude only demonstrably irrelevant files. Unknown tracked files are included by default. Enrolled policy files, provider selectors and discovered inputs stay protected even if an exclusion overlaps. Hidden inputs, live measurements and joint observations require fresh execution.

Use the emitted key to deduplicate work within the same trusted target. Store the original signed bundle by key and revalidate it against the current authorization, including the original issued run and attempt. If the controller no longer accepts that attempt, rerun. A changed baseline, dependency, rule, bound, toolchain, target or checker invalidates reuse. A different head still requires a fresh decision, even for identical computations. Compare the incremental inventory against an independent complete one periodically. Never reuse an earlier promotion.

## Link a proof to a packaged implementation

At a signed artifact stage add a separate `implementation` rule alongside a `proof` check. Pin `proof` to that check's ID, `entry`, `target`, `build_sha256` and required `method` of proved, bounded or tested. Use different observers. The implementation observer reports those fields plus the proof's `theorem` and `statement_sha256`, the combined `tree`, `artifact_sha256` and `report_sha256`. Include generated sources, compiler flags, dispatch, arithmetic and packaging in the approved build digest. A passing bounded link supports only its reported domain.

A separate `provenance` check pins `builder`, `recipe_sha256`, `lock_sha256` and `inventory_sha256`. The observer independently checks the builder identity and signature, exact artifact, dependency inventory, advisory dispositions and build parameters. Report the pinned fields plus `tree`, `artifact_sha256`, `report_sha256`, `signature_verified` true and an empty list of `outstanding_advisories`. The verifier checks the signed result of that inspection. It does not inspect the underlying dependency registry or validate arbitrary build signatures itself. See [SLSA verification](https://slsa.dev/spec/v1.2/verifying-artifacts) for the model. The [signed release test](https://github.com/logannye/nyestack/blob/main/tests/test_attestation.py) shows the complete shapes and adverse cases.

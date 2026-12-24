# Compare formal work under a fixed policy

A verified answer and a better way to find answers are different claims. A shorter proof may cost more to discover. A cheaper run may have skipped a question. Use this receiver to ask whether **every enrolled comparison** passes, or whether removing specific knowledge loses a particular answer under a fixed budget.

The owner fixes the policy and supplies its digest independently, before any run. An outside observer pins the records after checking the actual requests, available inputs, effects, answers, times and charges. Keep the observer outside every arm. Use a fresh session and isolated state for every run. Include all tasks, arms, attempts, rejections and early stops. Charge preparation and verification under the same published tariff. If the observer cannot check a fact, withhold its receipt. Never accept a pin proposed by the candidate as independent evidence.

```sh
python3 -IB "$guide/scripts/engine_qualify.py" \
  --policy "$plan" --pin "$approved" --records "$records" \
  --audit "$audit" --audit-pin "$observed" --lean "$lean" --trusted-local
```

Set `guide` to the installed engineering-mode directory. Use absolute local paths, an approved Lean distribution with its sibling leanchecker and a trusted complete installation. Check the provider using [the reader](engine-read.md). The trusted-local flag acknowledges the local launcher and libraries. Keep the original files, both independent pins, verifier distribution and JSON result for replay.

## File contract

Use three separate JSON files, at most 1 MiB each. Supply exactly the fields listed. The schema everywhere is `nyestack.formal-comparison/1`. A pin is a lowercase hexadecimal SHA-256 of exact bytes. For a nested digest use Python `json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()`. Counts, charges and clock ticks are integers from 0 through 2⁶³ − 1.

- Policy has `schema operation provider tools owner observer charter exposure tariff design`. The last five pins before design name distinct identities or documents. Bind the allowed actions, frontier, evidence rules, permitted disclosure, clock, budget units and full accounting convention there. Tools maps `lean leanchecker` to executable pins. Provider is the installed provider pin.
- Records have `schema policy histories`. Policy is the plan file pin. Histories follow the operation below.
- Audit has `schema policy observer records readbacks`. Pin the same plan and observer, then the records file. For each response in order supply one object of pins `history visibility effects verification costs`. History hashes the complete response. The four other pins commit to the independent observer's evidence. The observer also checks the graph, omissions, regenerated entries and restart accounting against the actual checkpoint.

A slot has pins `id target first` for the external request, exact formal answer and required first decision, and natural `budget deadline`. A response has `id version session first finish steps paid events`. Use pins for the request, arm, fresh session and observed first decision. Use ticks for finish. Sum charges into paid and count steps in events. Each step has `effect stamp authorized answer evidence bill`. Supply a globally distinct stamp pin, a Boolean reflecting checked authority and a four-element bill in reservation, transport, checking and journal order. Use `acquired` or `restored` with the exact answer and proof evidence pins. Use `rejected`, `skipped` or `withdrawn` with both pins null. A withdrawal clears a live answer. It never clears a charge or an earlier violation. Explicit skips do not count as attempts.

## Compare complete rosters

For `compare`, design has the candidate version pin `candidate` and a nonempty array `workloads`. Each workload has pins `id client environment`, a nonempty array `rivals` of distinct other version pins, a nonempty ordered slot array `roster`, `measure` and a positive `margin`. Give every slot its own request ID across the plan. Histories are workload objects `id arms` in order. Supply the candidate first, then the rivals in order. Each arm is a response array in roster order. Readbacks traverse workload, arm, slot.

Use `answers` for a required increase in live answers, or `cost` for a required decrease in full charges where the rival has at least one answer. Every comparison must preserve each prior attempt and live answer. Each side must meet every deadline, budget, first decision and authorization check. One tie, missing benefit or regression gives `retain`. A unanimous pass gives `reviewable`. These decisions hold only on the fixed panels. There is no implied generalization to unseen questions.

## Compare successive proposals

For every reviewable panel, [Improvement](Improvement.lean) assigns each unanswered question a penalty one unit above the entire roster budget and adds all charges. The receiver proves that this integer falls strictly, even if the next comparison targets cost instead of answer count. Every old attempt and answer survives along a checked chain. Its starting integer bounds the number of strict improvements.

Compose these steps only when a panel's complete proposed history is the next panel's exact reference, with unchanged questions, environment, units, billing and evidence rules. Keep the audit links. Measuring the same program again can give a different history. A new run, tariff or task starts a separate series. The argument bounds accepted changes on a fixed problem. It says nothing about how fast search finds them.

## Remove a dependency

For `remove`, design has pins `version checkpoint`, a `slot`, prefix charge `sunk`, ordered distinct version pins `nodes` including the target, edge lists `proof discovery`, a `mode` and nonempty seed arrays `drop control`. Edges run from prerequisite to dependent. Mode `proof` follows proof edges. Mode `discovery` follows both kinds. The control's closure must spare the target and the entire selected closure. Choose an independently justified matched control. Disjointness alone cannot establish comparability.

Histories have three branches `hold drop control` in that readback order. Each has `checkpoint retained remapped scan packet total row earlier regenerated`. Supply the common checkpoint and the ordered complement of the least closed removal. Hold retains everything. Remap each survivor to the nested digest of `["nyestack.retained/1", checkpoint, branchName, row.session, survivor]`. Supply restart scan and packet charges, a response row and the total including sunk and row charges. Earlier and regenerated list removed identities still available through other paths or subsequently recovered. Include alternate versions and dependencies when defining the graph.

`bounded-loss` requires the selected closure to reach the target, live hold and control answers, an attempted but unsuccessful removal run, and no earlier or recovered work that could invalidate attribution. Even an acquired answer later withdrawn counts as regained. Other eligible trials give `no-credit`. A rule violation gives `ineligible`. This certifies a statement about these histories. It cannot establish the impossibility of some other proof.

## What is checked

The receiver checks identities, ordering and arithmetic, rebuilds finite Lean terms and checks the decision, consequence and any cut certificates with Lean and leanchecker. [Slate](Slate.lean) proves the comparison rule. [Acquisition](Acquisition.lean) tracks persistent costs and violations. [Erasure](Erasure.lean) proves the least closed cut, including cycles. [Intervention](Intervention.lean) states the conditional attribution rule.

Limit a file set to 96 responses, 16 steps per response and 256 steps total. Use at most 8 workloads, 6 rivals and 16 slots per workload, or 64 nodes, 96 edges per kind and 32 seeds per cut. These are admission limits. Proof resource exhaustion, stale files, malformed inputs and missing readbacks give no decision and exit 2. Keep the original roster intact.

A result has `authority` equal to `none`. Digest checks bind the inputs. Correct external observation, independence, proof-to-question correspondence, inventory completeness and the tariff remain premises. The receiver cannot establish these by inspecting pins. It never updates the Engine, installs a winner or changes a default.

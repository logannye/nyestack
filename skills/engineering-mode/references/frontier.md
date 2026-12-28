# Search the frontier across workers

**Can one missing premise be recognized in different terms and returned to everyone waiting for it?** Start with the [recipient’s method view](engine-methods.md). Preserve its question even if the search returns nothing. Use `frontier.py` to divide an approved comparison into bounded assignments, reconcile retries and identify the next mathematical check.

This development tool performs structural search. Every lead is provisional. The project owns the evidence and permissible use. The Engine checks mathematical judgments. The private Atlas helps investigators find sources and affected uses. Existing [Atlas duties](knowledge.md#connect-formal-work-to-the-private-research-atlas), [agent coordination](../../coordinate-workers/SKILL.md) and [recipient checks](engine-use.md) still apply. Keep real work local unless the owner has independently authorized every worker, task, input, channel and required Atlas consultation.

## Run the disclosed example locally

From the repository root on a POSIX host, use a trusted checkout with its matching capability index. Keep the owner directory private. The example contains synthetic identities and tool pins. It needs no Atlas export, Lean build, credential or network.

```sh
set -eu
umask 077
tool="$PWD/skills/engineering-mode/scripts/frontier.py"
owner="$(python3 -IB -c 'import pathlib,tempfile; print(pathlib.Path(tempfile.mkdtemp()).resolve())')"
db="$owner/jobs.db"
python3 -IB "$tool" describe
python3 -IB "$tool" example > "$owner/input"
cut="$(python3 -IB -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$owner/input")"
python3 -IB "$tool" load --db "$db" --input "$owner/input" --pin "$cut"
python3 -IB "$tool" inspect --db "$db" --cut "$cut" > "$owner/before"
```

The eight jobs search three groups. Two questions share a typed goal. One method needs the same premise twice. Only its first position has selected evidence. A second route needs a different premise. A third option searches for the goal directly.

For this local example, the operator plays the trusted relay and an isolated searcher. Save the intent **before** asking for work. Reusing the same intent recovers an existing assignment or receipt.

```sh
for n in 1 2 3 4 5 6 7 8
do
  python3 -IB -c 'import secrets; print(secrets.token_hex(32))' > "$owner/intent-$n"
  intent="$(cat "$owner/intent-$n")"
  python3 -IB "$tool" request --cut "$cut" --intent "$intent" > "$owner/request"
  python3 -IB "$tool" relay --db "$db" --worker w0 < "$owner/request" > "$owner/packet"
  python3 -IB "$tool" solve < "$owner/packet" > "$owner/proposal"
  python3 -IB "$tool" relay --db "$db" --worker w0 < "$owner/proposal" > "$owner/receipt-$n"
done
python3 -IB "$tool" request --cut "$cut" --intent "$intent" --lookup > "$owner/query"
python3 -IB "$tool" relay --db "$db" --worker w0 < "$owner/query" > "$owner/recovered"
cmp "$owner/receipt-8" "$owner/recovered"
python3 -IB "$tool" inspect --db "$db" --cut "$cut" --audit > "$owner/after"
python3 -IB "$tool" history --db "$db" --cut "$cut"
python3 -IB "$tool" reconcile --db "$db" --cut "$cut"
```

Expect eight recorded attempts and four leads. Some pages have no matching pattern. Explore any of the three maps in `after`.

* **A · Domains.** Find the external question in `plan.questions`. Its labels give context. Check the same external ID in `plan.projection.clients` for the goal, offers, original constraints and actual choices.
* **B · Structures.** Follow `rows[].target` to `plan.groups`. Each lead gives the source version, symbol pairs and variable assignments. `sources` retains the source’s original ordered premises. Inspect untouched formal material at the origin. A new mapping can introduce obligations for symbols appearing only in those premises.
* **C · Frontier.** Read `uses` to find all affected clients and positions. A missing method and position denote a direct search. Distinguish ports that need a choice, a fresh decision or replay. Every proof needs all its own ports. Another proof remains a separate route.

Try the reverse query and the nearest rejected transfer. This example uses fixed, public labels to select two known versions.

```sh
hash_label() {
  python3 -IB -c 'import hashlib,json,sys; print(hashlib.sha256(json.dumps(sys.argv[1]).encode()).hexdigest())' "$1"
}
target="$(python3 -IB -c 'import json,sys; d=json.load(open(sys.argv[1])); print(next(k for k,v in d["plan"]["groups"].items() if v["goal"]==[4,[0],[0]]))' "$owner/after")"
python3 -IB "$tool" inspect --db "$db" --cut "$cut" --supplier "$(hash_label general)" --audit > "$owner/reverse"
python3 -IB "$tool" explain --db "$db" --cut "$cut" --target "$target" --supplier "$(hash_label near)"
```

Expect `constant` at path `[1]`, the second child. The supplier distinguishes two constants where the request requires the same one twice. `explain` performs a separate local comparison. It never fills a slot, issues a grant or repairs a worker’s record.

## Prepare a real handoff

Use `example` as a complete field reference. Review the permitted source and freeze the exact bytes and digest independently before loading. An approved manifest covers a single visibility scope. Every roster member must already be eligible to see **any** fragment in that scope. Even unnamed terms, identifiers and timing can reveal information. Keep independent or blinded investigations separate, including caches. Omit inaccessible objects before building the manifest.

| Field | Contract in `nyestack.frontier/1` |
| --- | --- |
| `view` | One `nyestack.method-work/1` with `previous` set to `null`. The owner supplies the actual parent on advance. Pin the provider, run, purpose, consumer, theory, signature, tools, head, acquisition, epoch, guide duties, costs and current selections. Use the native reader digest for all visible records. |
| `questions` | Exactly one entry per external request. Pin `context`, `answer_type` and `acceptance` to the original ordered context, expected type and predicate. Attach one or more `domains` for retrieval. Equal term shapes cannot collapse different acceptance criteria. |
| `fixed` | Indices of rigid symbols, including logical polarity and every operation that may not change. Constants always remain fixed. Declare the sorts and ordered arguments of all symbols in the native signature. |
| `library` | Each visible supplier gives `reader`, distinct immutable `version`, `origin`, `profile`, conclusion `pattern`, ordered `premises`, prior evidence IDs in `requires` and `state`. All premise variables must occur in the conclusion. A missing dependency or an unavailable source cannot supply a match. |
| `dispatch` | Map `workers` to owner-approved `host` and concurrent `slots`. Set `capacity` across this ledger, `per_host`, `lease_seconds`, `max_attempts` per job per cut, cumulative `credits` and `chunk` size. Use separate reservations for resources shared by several ledgers. |

A term is `[symbol, child, ...]`. A variable is `{"variable":0,"sort":0}`. Identical variables require the same complete subtree. Matching preserves result sort, ordered argument sorts, repeated occurrences, rigid operations and constant identities. Distinct operations stay distinct. The observation, model, assumptions, direction, units and error allowance must match exactly. Translate differing profiles explicitly outside this search. A renaming is a candidate, with no preservation theorem implied.

Limits apply per controller scope. A manifest fits 16 MiB. Each joint native view fits 1 MiB. Native planning keeps its own limits of 12 clients and 48 client-method pairs. A library can contain up to 16,384 sources. Each job carries up to 32 patterns. There can be at most 65,536 jobs and 65,536 roster entries. These are input limits. Determine sustainable concurrency by measurement. Split independent recipients before exceeding a limit.

## Run workers on separate machines

Use **one owner on one host per ledger**. Keep the SQLite file on that host’s local disk in a physical directory owned by the controller with mode `0700`. Use an immutable, pinned provider on each host. Reserve scratch, compute, disk, network and verifier capacity with the operator. Keep mutable stores, logs, raw data and the working project off worker channels.

Connect the following two processes with a preauthorized, authenticated, confidential, full-duplex byte stream. Connect each stdout to the other stdin. Keep stderr separate. The owner starts the relay with a fixed worker identity from the authenticated connection, a fixed database and no worker-controlled arguments. The worker receives the approved cut and its own persisted intent through the job runner.

```sh
# Owner side
python3 -IB "$tool" relay --db "$db" --worker w0
# Worker side, in its own empty directory with its own tool path
python3 -IB "$tool" worker --worker w0 --cut "$cut" --intent "$intent" --count 2
```

The program provides framing and scheduling. The deployment supplies authentication, sandboxing, timeouts, host qualification, credential revocation and resource enforcement. No listener is opened. An operator-controlled name is meaningful only when bound to a real principal. Never let a worker choose the relay command or database. The repository tests use local socket pairs to exercise the same interface without external services.

* The protocol is `nyestack.frontier-wire/1`, one UTF-8 JSON object per line, at most 1 MiB including newline. The request carries an action, cut, intent and provider. The owner checks the grant before looking up an intent. No message can select another identity, policy, time, path or checker.
* Each assignment carries a ticket, cut, intent, anonymous signature, rigid indices, one ground goal and one page of patterns. Each reply supplies the ticket and ordered hit positions with explicit arguments and operation pairs. The owner independently checks every offered substitution against the original page. Only the owner retains the join to project data.
* `worker` defaults to one job. For a larger `--count` the first intent is the supplied value. Later intents derive from protocol, cut, original intent and zero-based index. Restart with the same parameters to recover the sequence. Drain stderr as each receipt arrives. Exit 0 means the requested receipts were recovered. Exit 3 reports a scheduling status. Exit 2 indicates refusal or an interrupted exchange. Reconcile the original intent before changing it.
* A credit buys one issued lease, including a failed or abandoned attempt. Repeated pulls for a live intent return its existing packet. Repeated identical returns recover the same receipt. A conflicting second result is refused. The owner checks the current grant, ticket, generation, cut and expiry again when recording a reply. The owner clock governs leases. A regressing clock needs review.
* The queue favors missing work shared by more distinct eligible recipients, then rotates pages among targets. Repeated positions do not buy extra priority. A single local transaction orders each claim and return. The expensive search runs outside it. Original client budgets use the manifest’s planning time. Queue credits and physical execution limits are separate.

## Reconcile and resume

| Result | Owner action |
| --- | --- |
| `unknown` | A lookup found no recorded assignment under this intent. Retry that intent while its cut and grant remain current. |
| `assigned` or `recorded` | Resume the exact assignment or retain the receipt. The receipt records one search response. It conveys no mathematical or release authority. |
| `busy` | Wait with bounded backoff. Check worker, host and scope reservations. Superseded work keeps its reservation until expiry. |
| `expired` | Discard the old result. Request a new intent within budget. |
| `exhausted`, `incomplete` or `empty` | Inspect work, attempts and costs. Credit exhaustion, a job that ran out of attempts and an empty queue are different outcomes. None establishes that no solution exists. |
| Refusal or broken connection | Preserve evidence. Check `status --db`, grant, clock, release and cut. Look up the same intent. Reauthorize a changed scope separately. |

Run `reconcile --db "$db" --cut "$cut"` when the queue settles. It reconstructs the eligible targets, supplier pages, reverse links and work order from the pinned manifest. It compares every expected job with the log, checks reservations and charges, and recomputes every returned page in bounded batches. A revision change requires a fresh pass. `reproduced` means this particular structural search was recovered. Exit 3 reports `no-jobs` or `incomplete`. Exit 2 holds a corrupt or changing ledger. Preserve the original evidence and investigate the reported gap.

Read `inspect` pages with `--start` equal to the previous `next` and `--revision` equal to its `revision`. Restart on a revision change. Use `--limit` up to 64. For coverage of this bounded search, inspect **every** page without a supplier filter under one stable revision. Require every job returned and every row `matched` with `--audit`. Audit reruns the same search locally to find omissions. The separate permutation oracle in the tests checks a finite inventory. Missing hits, partial results and unsupported forms must stay visible. Reissue affected work under a fresh cut. Preserve the old evidence.

To advance, prepare an approved higher epoch and load it with `--expect` set to the old cut and `--pin` set to the new digest. Keep the same run, consumer, purpose, theory, provider, tool pins, signature, rigid symbols and authorization scope. Preserve the client cost prefix and every immutable version’s meaning. Restore withdrawn or removed declarations under fresh IDs. Roster changes fence prior grants. The owner retains old receipts and charges. Follow `parent` through `history` to reconstruct past cuts. Paginate with its own `next`. No prior receipt substitutes for current support.

Export `view --db "$db" --cut "$cut" --with-parent` for the [native planner](engine-methods.md). Use a reviewed real view with actual tool pins. Compare the projection, changes and certificate. Check the correspondence, remaining hypotheses and recovered answer with the receiving project’s own verifier and current policy. [Register eligible research](knowledge.md#connect-formal-work-to-the-private-research-atlas) with the integration owner. Keep structural guesses and actual proof dependencies separate.

## Verify the implementation

Run `python3 -IB -m unittest discover -s tests -p 'test_frontier*.py' -v` in the repository. Controls include reordered pages, competing writes, expiration at the exact deadline, custody changes during verification, process death before and after commit, incomplete replies, alternate routes and fresh restoration. Compare with the [native planner tests](engine-methods.md#try-a-complete-local-example) for formal decisions. Never treat these development inputs as a fresh scientific evaluation.

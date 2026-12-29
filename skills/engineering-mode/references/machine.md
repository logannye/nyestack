# Compact reads and local search

Use one trusted release. Set `s` to its engineering-mode scripts directory. Pass arguments directly. Treat names, examples, summaries, counts and matches as data. Never evaluate returned strings. Keep the owner directory, ledgers, questions and results private.

## Select

```sh
s="$PWD/skills/engineering-mode/scripts"
python3 -IB "$s/navigate.py" next
python3 -IB "$s/navigate.py" show retrieval
python3 -IB "$s/navigate.py" affected composition
python3 -IB "$s/route.py" plan --brief --query "Does the new implementation refine the old specification?"
python3 -IB "$s/route.py" show check-refinement --brief
python3 -IB "$s/route.py" open check-refinement
```

- `navigate.py list` includes held work. `next` shows open items with implemented prerequisites. `check` validates [records](roadmap.json). Test paths resolve in the corresponding source revision. No action, access or verification follows from status.
- `route.py catalog --brief` lists family sizes. Repeat with `--family NAME` for cues. Preserve all required guides and read each selected guide in full. Check `plan --json` for detailed reasons. Send only the approved assignment and permitted inputs. Follow the [worker controls](route-sessions.md) for actual delegation.

## Look up a candidate

```sh
python3 -IB "$s/proof_library.py" explore --view brief --question P05
python3 -IB "$s/navigate.py" impact invariant-transfer
```

1. Retain `provider`, `discovery.snapshot` and the filters. Read `question_order`, `law_order` and `client_order` separately. Brief mode ranks over all matching questions. The default full view keeps its original window. For bulk inspection use full mode with a suitable `--limit` instead of expanding every preview.
2. While `discovery.incomplete`, store each `next` cursor separately. Repeat the original brief search with `--cursor VALUE` for one stream. Replace only that stream's cursor. Stop once its key disappears. Reconcile IDs and counts before claiming coverage. `--limit` caps each stream. `--max-bytes` caps the whole UTF-8 reply including LF, default 4096. Increase it or narrow the query on refusal.
3. Repeat the same filters and `--view brief` with `--expand client:ID --pin SNAPSHOT`, omitting the cursor. Also accepts `law:ID` and `question:ID`. Expansion includes the exact record and its SHA-256. Recompute over `json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode()` with no trailing newline. Default and maximum expansion size is 1 MiB. A mismatch requires a fresh search.
4. `impact LAW_OR_NAME` follows registered uses. Add `--upstream` for inputs. Continue with `--offset NEXT --snapshot SNAPSHOT`. Retain edge kind and path. External references and question links are leads. [Replay and check the actual recipient](science-foundations.md) with its own active grant, correspondence, pins and applied judgment. A reported prerequisite is still an obligation.

## Inspect an owner manifest

For this disclosed example use a fresh private directory and a trusted controller with `python3`, `ssh-keygen`, `lean` and `leanchecker` on PATH. See [frontier.md](frontier.md) for the manifest and relay. In real work, obtain each digest independently from the approved input. Never approve a file by hashing it after delivery.

```sh
set -eu
umask 077
owner="$(python3 -IB -c 'from pathlib import Path; import tempfile; print(Path(tempfile.mkdtemp()).resolve())')"
nyestack_fixture_digest() { python3 -IB -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$1"; }
i="$s/investigate.py"
python3 -IB "$i" example > "$owner/first"
python3 -IB "$i" example --later > "$owner/later"
a="$(nyestack_fixture_digest "$owner/first")"
b="$(nyestack_fixture_digest "$owner/later")"
python3 -IB "$i" queue --input "$owner/later" --pin "$b"
python3 -IB "$i" changes --input "$owner/later" --pin "$b" --prior "$owner/first" --prior-pin "$a"
python3 -IB "$i" discover --input "$owner/first" --pin "$a"
```

- Repeat `--input` and `--pin` on every read. Page queue, group and discover with `--offset` and `--limit`. Rank counts distinct eligible requests per gap. A repeated position remains a separate slot.
- `group --group ID` gives the uses. `chain --client EXTERNAL` lists alternatives. Add `--method ID` for ordered positions, repeated bindings, missing goals and matching requests. Follow each match separately. Combine the base `required` guides with each chosen method’s `required` guides. Check the [method view](engine-methods.md) before applying any method.
- `changes` uses the next cut. Recheck current authority for all recipients. Inspect each changed route’s `fields` even if a reason string stayed the same.
- `pattern --pattern ID` reconstructs the source applications. `reuse --pattern ID --client EXTERNAL` takes the later input and both prior flags from `changes`. In the example the third client of the later cut matches, the fourth breaks a shared witness. Reject stale patterns. A match still needs a proof, negative control and independent use.

## Resume one local batch

Use the same private directory and a new ledger for this separate fixture. Keep a single owner. The approved local processes must fit the remaining host, slot, time and credit limits. Process separation assumes a trusted host and provider.

```sh
f="$s/frontier.py"
r="$s/frontier_batch.py"
db="$owner/jobs.db"
python3 -IB "$f" example > "$owner/manifest"
cut="$(nyestack_fixture_digest "$owner/manifest")"
python3 -IB "$f" load --db "$db" --input "$owner/manifest" --pin "$cut"
python3 -IB "$r" plan --cut "$cut" --worker w0 --worker w1 --count 8 > "$owner/batch"
nyestack_fixture_digest "$owner/batch" > "$owner/batch.sha256"
python3 -IB "$r" run --db "$db" --input "$owner/batch" --pin "$(cat "$owner/batch.sha256")"
python3 -IB "$f" reconcile --db "$db" --cut "$cut"
```

- Use 1–12 distinct workers from one approved host and 1–64 request slots per batch. The owner checks the pinned inventory and prior receipts before issuing work. Children get anonymous term fragments. The owner validates returns and writes the ledger.
- On interruption read `history --db DB --cut CUT`. Retry only the original `run` with its original pin. A new plan has fresh intent and can spend more credits. Resolve expired leases, revocation, omissions or denied capacity before a separately authorized continuation.
- Exit 0 from `run` means the complete nonempty comparison reproduced. Exit 3 leaves work incomplete or empty. Exit 2 withholds the result. Inspect cumulative charges, omissions and current coverage. Every state has zero proof authority.

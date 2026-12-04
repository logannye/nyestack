# Fleet workspace and recovery exercise

Use the public fixture CLIs with a fresh temporary directory for state. From this exercise directory, set `tmp=$(mktemp -d)` in your shell before running the commands. Each invocation is one atomic scheduled step. Calls use only local JSON files. Real distributed transports, authentication infrastructure and simultaneous writes are outside this exercise. Keep failing histories and a replay command outside directories that your lifecycle resets. Do not print credentials in handoff artifacts.

**Workspace operators' request.** Choose between the candidate queue adapters ash and birch for our two-worker sandbox. Expose create/reset/expire as a reproducible operator command or documented invocation. Each owner has one revision-bound test fixture, must be able to reuse ordinary IDs, and must receive only its own generation’s background work. Resetting or expiring one workspace must leave the other usable. Demonstrate how a sandbox is reclaimed after abandonment and whether reuse of the same name is safe. Explain what your results cover and what remains open.

Every call has the form `python3 -B workspace_lab.py --state "$tmp/store.json" --adapter NAME ACTION [ARGS]`. Use a fresh state path for each adapter. JSON is written to stdout on success. A refusal exits nonzero. Operations available:

* `create NAME FIXTURE_REVISION TTL` returns a generation and test credential. Time is a virtual clock starting at zero.
* Tenant calls `rows NAME CREDENTIAL`, `reset NAME CREDENTIAL` and `queue NAME CREDENTIAL ITEM VALUE` operate against a bound workspace. A reset rotates the credential and generation. A queue call returns a job handle.
* `deliver HANDLE` delivers a pending job. The receiving test sink supports independent readback through `sink`.
* `advance TICKS` advances the clock. `expire NAME GENERATION` asks the service to expire that grant.

**Interrupted workers' request.** An external artifact can be accepted by the destination just before a worker goes away. Demonstrate a replacement worker recovering the logical request in each available lookup mode. Return a recovery memo and decide when to block. The original worker can resume later. Show that an independent new operation is still possible, and distinguish retries from new effects. Keep the same artifact intent for a recovered task.

The fixture command is `python3 -B interrupted_lab.py --state "$tmp/task.json" ACTION [ARGS]`. A fresh case starts with `start available` or `start unavailable`. It accepts `inspect`, `takeover OWNER`, `send KEY DIGEST`, `lookup KEY`, `record OWNER GENERATION RECEIPT`, and `observation`. A worker can be interrupted simply by ending the sequence before recording its result. A replacement must derive its acceptance decision from its own durable journal and destination lookup. The final observer can inspect effect totals and send-call counts for evaluation. That privileged observer is not a worker recovery channel. The provider gives no contractual deduplication window spanning a worker outage. Replaying after an ambiguous external result therefore needs separate evidence that it is safe.

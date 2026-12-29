"""Run one pinned, local frontier batch with isolated solver processes and owner-only writes.

Persist the plan and its digest before running. Retry the identical plan after interruption.
Use one private directory per ledger and grant only local worker IDs to this operator.
Process separation limits accidental disclosure. The provider and host must be trusted.
"""

from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor, as_completed
import fcntl
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_io import MIB, Refusal, decode, encode, exact, key, pin, regular, require, sha
import frontier
import frontier_audit
import frontier_plan as plan
import frontier_store as store
from frontier_work import WIRE
from gate_arguments import GateParser

SCHEMA = "nyestack.frontier-batch/1"
MAX_WORKERS = 12
MAX_COUNT = 64


def validate(batch, provider):
    exact(batch, "schema cut intent provider workers count authority", "batch")
    require(batch["schema"] == SCHEMA and batch["authority"] == "none" and batch["provider"] == provider,
            "batch.provider", "Use the approved plan and its matching installed provider.")
    for field in ("cut", "intent"):
        pin(batch[field], field)
    count = plan.positive(batch["count"], MAX_COUNT, "batch.count")
    workers = batch["workers"]
    require(type(workers) is list and 1 <= len(workers) <= min(count, MAX_WORKERS),
            "batch.workers", f"Select at most {MAX_WORKERS} local workers, with at least one request each.")
    for worker in workers:
        plan.actor(worker, "batch.worker")
    require(len(set(workers)) == len(workers), "batch.workers", "List each approved worker only once.")
    return batch


def preflight(path, batch):
    """Refuse a mixed or stale roster before issuing any lease. Each exchange checks its live grant again."""
    with store.transaction(path) as db:
        head = store.current(db)
        cut = batch["cut"]
        require(head["cut"] == cut and head["provider"] == batch["provider"], "batch.cut",
                "Check frontier.py status and resolve the original batch before changing cuts.")
        policy = store.original(db, cut)["dispatch"]
        workers = batch["workers"]
        roster = policy["workers"]
        require(set(workers) <= roster.keys() and len({roster[w]["host"] for w in workers}) == 1,
                "batch.workers", "Use only approved local workers from one host in the active manifest.")
        require(len(workers) <= min(policy["capacity"], policy["per_host"]), "batch.capacity",
                "Reduce the width to the approved host and scope limits.")
    # Validate even a partial inventory against its original manifest before a new
    # charge or subprocess. The owner is the only local writer for the whole batch.
    frontier_audit.reconcile(path, batch["cut"], batch["provider"])


def solve(packet):
    """The child receives one anonymous assignment, no ledger handle, credentials or caller command."""
    exact(packet, "schema state cut intent ticket fragment", "batch.packet")
    exact(packet["fragment"], "signature fixed goal patterns", "batch.fragment")
    wire = encode(packet) + b"\n"
    require(len(wire) <= MIB, "batch.packet", "Reduce the page size in a freshly approved cut.")
    with tempfile.TemporaryDirectory() as scratch:
        child = subprocess.run([sys.executable, "-IB", Path(frontier.__file__).resolve(), "solve"],
                               input=wire, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               env=dict(HOME=scratch, TMPDIR=scratch, PATH="/usr/bin:/bin"),
                               cwd=scratch, timeout=30)
    data = child.stdout
    require(child.returncode == 0 and len(data) <= MIB and data.endswith(b"\n") and data.count(b"\n") == 1,
            "batch.worker", "Check the pinned solver and recover this assignment with the original plan.")
    return decode(data, "batch.reply")


def record(path, worker, packet, result, provider):
    # Never pass an arbitrary solver-selected command, intent or ticket to the owner.
    exact(result, "schema action cut intent ticket hits", "batch.reply")
    bound = all(result[k] == packet[k] for k in ("schema", "cut", "intent", "ticket"))
    require(result["action"] == "return" and bound,
            "batch.reply", "Return only a proposal for the exact assignment. Reconcile the original intent.")
    answer = store.exchange(path, worker, result, provider)
    require(answer["state"] == "recorded" and answer["authority"] == "none"
            and answer["receipt"] == key([WIRE, worker, packet["cut"], packet["intent"], packet["ticket"],
                                          key(result["hits"])]),
            "batch.receipt", "Look up the original receipt and check the exact worker and return.")
    return answer["receipt"]


def dispatch(path, batch):
    """One owner schedules, each worker resumes its own subsequence regardless of completion order."""
    workers = batch["workers"]
    count = batch["count"]
    width = len(workers)
    provider = batch["provider"]
    base = key(batch)
    ready = deque(range(width))
    pending = {}
    receipts = {}
    stopped = Counter()
    with ThreadPoolExecutor(max_workers=width) as pool:
        while ready or pending:
            while ready:
                i = ready.popleft()
                if i >= count:
                    continue
                worker = workers[i % width]
                intent = key([SCHEMA, base, i])
                # pull atomically recovers an existing ticket or receipt before considering a new lease.
                message = frontier.request(batch["cut"], intent, provider)
                packet = store.exchange(path, worker, message, provider)
                if packet["state"] == "assigned":
                    try:
                        future = pool.submit(solve, packet)
                    except RuntimeError as exc:
                        raise Refusal("batch.capacity", "Restore local worker capacity. The lease may already "
                                      "be issued. Resume only this same pinned batch.") from exc
                    pending[future] = i, worker, packet
                elif packet["state"] == "recorded":
                    receipts[i] = packet["receipt"]
                    ready.append(i + width)
                else:
                    stopped[packet["state"]] += 1
            if pending:
                done = next(as_completed(pending))
                i, worker, packet = pending.pop(done)
                receipts[i] = record(path, worker, packet, done.result(), provider)
                ready.append(i + width)
    return dict(recorded=len(receipts), receipts_sha256=key(sorted(receipts.items())), stopped=dict(stopped))


def outcome(path, cut, provider):
    """Replay the full inventory once work settles. Keep partial counts explicitly provisional."""
    page = store.inspect(path, cut, limit=1)
    returned = page["states"].get("returned", 0)
    if returned < page["jobs"]:
        return dict(state="incomplete", cut=cut, revision=page["revision"], jobs=page["jobs"],
                    cumulative_charges=page["charged"], returned=returned, audit_performed=False, authority="none")
    return dict(frontier_audit.reconcile(path, cut, provider), audit_performed=True)


def run(path, raw, digest, provider):
    pin(digest, "pin")
    require(sha(raw) == digest, "batch.input", "Restore the exact approved plan bytes and original digest.")
    batch = validate(decode(raw, "batch.input"), provider)
    path = store.physical(path)
    # Fence concurrent local drivers from launching the same already leased work twice.
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise Refusal("batch.owner", "Wait for this ledger's owner and retry the same plan.") from exc
        preflight(path, batch)
        result = dispatch(path, batch)
        require(frontier.installed() == provider, "batch.provider", "Restore the original installation and replay.")
        audit = outcome(path, batch["cut"], provider)
        return dict(audit, schema=SCHEMA, batch=digest, provider=provider, **result)
    finally:
        os.close(fd)


def main():
    parser = GateParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="cmd", required=True)
    make = commands.add_parser("plan", allow_abbrev=False)
    make.add_argument("--cut", required=True)
    make.add_argument("--intent", help="Optional unique 64-hex seed. Save the resulting plan for retries.")
    make.add_argument("--worker", action="append", required=True)
    make.add_argument("--count", type=int, required=True, help=f"Total request slots, 1..{MAX_COUNT}.")
    execute = commands.add_parser("run", allow_abbrev=False)
    execute.add_argument("--db", type=Path, required=True)
    execute.add_argument("--input", type=Path, required=True)
    execute.add_argument("--pin", required=True)
    args = parser.parse_args()
    try:
        provider = frontier.installed()
        if args.cmd == "plan":
            seed = secrets.token_hex(32) if args.intent is None else args.intent
            batch = dict(schema=SCHEMA, provider=provider, authority="none", cut=args.cut,
                         intent=seed, count=args.count, workers=args.worker)
            frontier.emit(validate(batch, provider))
            return 0
        result = run(args.db, regular(args.input, 4096, "batch.input"), args.pin, provider)
        frontier.emit(result)
        return 0 if result["state"] == "reproduced" else 3
    except (OSError, ValueError, TypeError, KeyError, IndexError, RecursionError, sqlite3.Error,
            subprocess.TimeoutExpired) as exc:
        field = args.cmd
        detail = "Check the private owner directory, controller ledger, resources and solver."
        if isinstance(exc, Refusal):
            field = exc.field
            detail = str(exc).removeprefix(f"{field}: NYE-READ-01 no checked answer. ")
            detail = detail.removesuffix(" Rerun engine_read.py read.")
        elif isinstance(exc, subprocess.TimeoutExpired):
            field = "batch.worker"
            detail = "The local solve exceeded 30 seconds. Check availability and reconcile the lease."
        failure = dict(schema=SCHEMA, authority="none", state="withheld", code="NYE-BATCH-01",
                       field=field, repair=detail,
                       recheck="Inspect frontier.py history and retry only the original pinned plan.")
        print(encode(failure).decode(), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

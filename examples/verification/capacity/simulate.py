"""Replay a frozen verification workload with an integer-second clock and an explicitly bounded worker pool."""

from collections import Counter, OrderedDict, deque
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


@dataclass
class Candidate:

    number: int
    tenant: int
    arrival: int
    expected: frozenset
    observed: set = field(default_factory=set)
    finished: int | None = None
    admitted: bool = False


@dataclass
class Job:

    kind: str
    tenant: int
    subject: object
    waiters: list
    retried: bool = False


def generate(config, scenario):
    order = [0, 0, 0, 0, 0, 1, 2, 3] if scenario["pattern"] == "skew" else range(config["tenants"])
    arrivals = []
    counters = Counter()
    for second in range(0, config["window_seconds"], scenario["interval"]):
        for _ in range(scenario["batch"]):
            i = len(arrivals)
            tenant = order[i % len(order)]
            n = counters[tenant]
            counters[tenant] += 1
            epoch = second // scenario["epoch_period"]
            expected = set()
            for kind, size in (("analysis", 4), ("protocol", 8)):
                if kind == "protocol" and n % 4 == 3:
                    continue
                shard = n + 8 if scenario["inputs"] == "unique" or n % 5 == 0 else n % size
                expected.add((tenant, kind, shard, epoch))
            arrivals.append(Candidate(i, tenant, second, frozenset(expected)))
    return arrivals


def offered_p95(rows):
    values = sorted(r.finished - r.arrival for r in rows if r.finished is not None)
    rank = (95 * len(rows) + 99) // 100
    return values[rank - 1] if 0 < rank <= len(values) else None


class Run:

    def __init__(self, config, scenario, optimized):
        self.c = config
        self.optimized = optimized
        self.rows = generate(config, scenario)
        self.now = 0
        self.arrivals = deque(self.rows)
        self.q = [deque() for _ in range(config["tenants"])]
        self.served = [0] * config["tenants"]
        self.floor = 0
        self.running = []
        self.live = Counter()
        self.cache = OrderedDict()
        self.inflight = {}
        self.stats = Counter()
        self.by_kind = Counter()
        self.touched = Counter()
        self.peaks = Counter()

    def queue(self, job):
        if not self.q[job.tenant]:
            self.served[job.tenant] = max(self.floor, self.served[job.tenant])
        self.q[job.tenant].append(job)

    def evaluate(self, row):
        for key in sorted(row.expected):
            if self.optimized and key in self.cache:
                self.stats["cache_hits"] += 1
                self.cache.move_to_end(key)
                row.observed.add(key)
            elif self.optimized and key in self.inflight:
                self.stats["coalesced"] += 1
                self.inflight[key].waiters.append(row)
            else:
                job = Job(key[1], row.tenant, key, [row])
                if self.optimized:
                    self.inflight[key] = job
                self.queue(job)
        self.bind_if_ready(row)

    def bind_if_ready(self, row):
        if row.expected == row.observed:
            self.queue(Job("candidate_binding", row.tenant, row.number, [row]))

    def admit(self, row):
        if self.live[row.tenant] >= self.c["active_candidates_per_tenant"]:
            return
        self.live[row.tenant] += 1
        row.admitted = True
        if self.optimized:
            self.queue(Job("optimized_planning", row.tenant, row.number, [row]))
        else:
            self.evaluate(row)

    def finish(self, job):
        row = job.waiters[0]
        if job.kind == "optimized_planning":
            self.evaluate(row)
        elif job.kind == "candidate_binding":
            assert row.number == job.subject and row.observed == row.expected and row.finished is None
            row.finished = self.now
            self.live[row.tenant] -= 1
        else:
            if job.kind == "protocol" and job.subject[2] % 11 == 7 and not job.retried:
                job.retried = True
                self.stats["retry_jobs"] += 1
                self.queue(job)
                return
            if self.optimized:
                assert self.inflight.pop(job.subject) is job
                self.cache[job.subject] = True
                if len(self.cache) > self.c["cache_entries_global"]:
                    self.cache.popitem(last=False)
            for follower in job.waiters:
                assert job.subject in follower.expected and job.subject not in follower.observed
                follower.observed.add(job.subject)
                self.bind_if_ready(follower)

    def dispatch(self):
        while len(self.running) < self.c["worker_slots"]:
            choices = [(self.served[i], i) for i, q in enumerate(self.q) if q]
            if not choices:
                break
            virtual, tenant = min(choices)
            self.floor = max(self.floor, virtual)
            job = self.q[tenant].popleft()
            duration = self.c["worker_seconds"][job.kind]
            self.served[tenant] += duration
            self.by_kind[job.kind] += duration
            self.touched[tenant] += duration
            self.running.append((self.now + duration, job))

    def total(self):
        while self.arrivals or self.running or any(self.q):
            completed = [j for end, j in self.running if end == self.now]
            self.running = [(end, j) for end, j in self.running if end != self.now]
            for job in completed:
                self.finish(job)
            while self.arrivals and self.arrivals[0].arrival == self.now:
                self.admit(self.arrivals.popleft())
            self.dispatch()
            values = {"workers": len(self.running), "candidates": sum(self.live.values()),
                      "jobs": len(self.running) + sum(map(len, self.q)), "cache": len(self.cache),
                      "tenant_candidates": max(self.live.values(), default=0)}
            for k, v in values.items():
                self.peaks[k] = max(self.peaks[k], v)
            if self.now == self.c["window_seconds"]:
                self.stats["backlog_at_window_end"] = sum(self.live.values())
            self.now += 1
        assert not self.inflight and not any(self.live.values())
        admitted = sum(r.admitted for r in self.rows)
        timely = [r for r in self.rows if r.finished is not None and r.finished-r.arrival <= self.c["deadline_seconds"]]
        assert admitted == sum(r.finished is not None for r in self.rows)
        worker_seconds = sum(self.by_kind.values())
        return {"offered": len(self.rows), "admitted": admitted, "held": len(self.rows)-admitted,
                "timely": len(timely), "late": admitted-len(timely), "offered_p95_seconds": offered_p95(self.rows),
                "worker_seconds": worker_seconds, "worker_seconds_per_timely": round(worker_seconds/len(timely), 2) if timely else None,
                "drain_seconds_after_window": max(0, self.now-1-self.c["window_seconds"]), "peaks": dict(self.peaks),
                "service_by_kind": dict(self.by_kind), **{k:self.stats[k] for k in ("cache_hits","coalesced","retry_jobs","backlog_at_window_end")},
                "timely_offered_per_tenant": [[sum(r.tenant == i for r in timely),sum(r.tenant == i for r in self.rows)]
                                             for i in range(self.c["tenants"])]}


def replay():
    raw = (ROOT / "workload.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != (ROOT / "workload.sha256").read_text().split()[0]:
        raise ValueError("frozen workload digest mismatch")
    c = json.loads(raw)
    out = {"label":"deterministic queue simulation; no hardware timings or production forecasts",
           "workload_sha256":digest, "unit":"synthetic seconds", "scenarios":{}}
    for s in c["scenarios"]:
        arms = {}
        for name, opt in (("baseline",False),("optimized",True)):
            r = Run(c, s, opt).total()
            assert r["offered"] == r["held"]+r["late"]+r["timely"]
            assert r["peaks"]["workers"] <= c["worker_slots"]
            assert r["peaks"]["tenant_candidates"] <= c["active_candidates_per_tenant"]
            assert r["peaks"]["jobs"] <= 2*c["tenants"]*c["active_candidates_per_tenant"]
            assert r["peaks"]["cache"] <= c["cache_entries_global"]
            assert sum(x for x,_ in r["timely_offered_per_tenant"]) == r["timely"]
            if not opt or s["inputs"] == "unique":
                assert r["cache_hits"] == r["coalesced"] == 0
            arms[name] = r
        assert arms["baseline"]["offered"] == arms["optimized"]["offered"]
        out["scenarios"][s["name"]] = arms
    return out


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, sort_keys=True))

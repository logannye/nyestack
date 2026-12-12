"""Replay one complete shared, read-only buffer lifetime observed at the adapter."""

from copy import deepcopy
import re


NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}")


def _size(n):
    return type(n) is int and 0 < n < 2**63


def _alignment(n):
    return _size(n) and n & (n - 1) == 0


def validate(policy):
    """Pin the allocation generation, its owner, access width and expected borrowers."""
    fields = {"buffer", "owner", "readers", "width", "mode"}
    if type(policy) is not dict or policy.keys() != fields:
        raise ValueError("policy: declare buffer, owner, readers, width and mode")
    readers = policy["readers"]
    if type(readers) is not list or not 1 <= len(readers) <= 256:
        raise ValueError("policy.readers: name 1 to 256 expected borrows")
    for name in [policy["buffer"], policy["owner"], *readers]:
        if type(name) is not str or not NAME.fullmatch(name):
            raise ValueError("policy: use short ASCII identifiers for this buffer, owner and readers")
    if len(set(readers)) != len(readers) or policy["owner"] in readers:
        raise ValueError("policy.readers: use distinct borrow IDs separate from the owner")
    if not _alignment(policy["width"]):
        raise ValueError("policy.width: supply a positive power of two in bytes below 2^63")
    if policy["mode"] not in ("complete", "cancel"):
        raise ValueError("policy.mode: choose complete or cancel to fix the required path")


def check(policy, facts):
    """Require a contiguous initialized prefix and no free before the last return."""
    validate(policy)
    if type(facts) is not dict or facts.keys() != {"buffer", "events"} or facts["buffer"] != policy["buffer"]:
        raise ValueError("facts: capture buffer and events for the required allocation generation")
    events = facts["events"]
    if type(events) is not list or not 1 <= len(events) <= 8192:
        raise ValueError("facts.events: provide one complete trace of 1 to 8192 events")
    width = policy["width"]
    missing = set(policy["readers"])
    active = {}
    cancelled = freed = False
    peak = reads = delayed = 0
    for i, event in enumerate(events):
        at = f"facts.events[{i}]"
        if (type(event) is not list or not 2 <= len(event) <= 4
                or type(event[0]) is not str or type(event[1]) is not str or not NAME.fullmatch(event[1])):
            raise ValueError(f"{at}: supply [operation, actor, ...] with integer byte arguments")
        op, actor, *args = event
        owner = actor == policy["owner"]
        if freed:
            raise ValueError(f"{at}: lifetime already ended. Keep all access before the sole free")
        if i == 0:
            if op != "allocate" or not owner or len(args) != 2 or not _size(args[0]) or not _alignment(args[1]):
                raise ValueError(f"{at}: start with allocation by the owner, byte count and power-of-two alignment")
            capacity, alignment = args
            if alignment < width:
                raise ValueError(f"{at}: base may be misaligned. Allocate with alignment of at least {width}")
        elif i == 1:
            if op != "initialize" or not owner or len(args) != 1 or not _size(args[0]) or args[0] > capacity:
                raise ValueError(f"{at}: initialize a nonempty prefix within the allocation before sharing")
            initialized = args[0]
        elif op == "borrow" and not args and actor in missing and not cancelled:
            missing.remove(actor)
            active[actor] = 0
            peak = max(peak, len(active))
        elif op == "cancel" and not args and owner and not cancelled and policy["mode"] == "cancel" and active:
            cancelled = True
        elif op == "read" and actor in active and len(args) == 2:
            offset, size = args
            if (type(offset) is not int or not 0 <= offset < initialized or not _size(size)
                    or size > initialized - offset or offset % width or size % width):
                raise ValueError(f"{at}: unsafe range. Read aligned {width}-byte units within [0, {initialized})")
            reads += 1
            active[actor] += 1
            if cancelled:
                delayed += 1
        elif op == "return" and not args and active.get(actor):
            del active[actor]
        elif op == "free" and owner and not args:
            if active:
                raise ValueError(f"{at}: early free. Wait for {min(active)} and all other borrowers to return")
            freed = True
        else:
            raise ValueError(f"{at}: invalid lifetime transition. Check owner, borrow, read and return order")
    if missing or not freed:
        raise ValueError("facts.events: incomplete lifetime. Exercise every reader and observe the owner's final free")
    if policy["mode"] == "cancel" and not delayed:
        raise ValueError("facts.events: cancellation race untested. Delay a borrowed read until after cancel")
    return {"buffer": policy["buffer"], "peak_borrows": peak, "reads": reads, "reads_after_cancel": delayed}


def example():
    """A host cancels a request while a native reader still owns a borrow."""
    policy = {"buffer": "frame.7", "owner": "host", "readers": ["callback"], "width": 4, "mode": "cancel"}
    events = [["allocate", "host", 64, 8], ["initialize", "host", 48], ["borrow", "callback"],
              ["cancel", "host"], ["read", "callback", 44, 4], ["return", "callback"], ["free", "host"]]
    early = events[:4] + [events[-1]] + events[4:-1]
    return policy, {"buffer": "frame.7", "events": events}, {"buffer": "frame.7", "events": deepcopy(early)}

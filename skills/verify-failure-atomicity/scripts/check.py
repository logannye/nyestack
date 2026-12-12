"""Compare complete, independently read generations across a fixed crash matrix."""

from copy import deepcopy
import re


CUT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}")
DIGEST = re.compile(r"[0-9a-f]{64}")


def _name(key):
    return type(key) is str and CUT.fullmatch(key)


def _snapshot(state, keys, path):
    if type(state) is not dict or state.keys() != keys:
        raise ValueError(f"{path}: capture the complete object set. Mark observed absence with null")
    for key, digest in state.items():
        if digest is not None and (type(digest) is not str or not DIGEST.fullmatch(digest)):
            raise ValueError(f"{path}.{key}: supply a lowercase SHA-256 digest or observed absence")


def validate(policy):
    """The first acknowledged cut divides the required failure points into two groups."""
    if type(policy) is not dict or policy.keys() != {"old", "new", "cuts", "ack"}:
        raise ValueError("policy: declare old and new snapshots, ordered cuts and the first acknowledged cut ack")
    cuts = policy["cuts"]
    if (type(cuts) is not list or not 2 <= len(cuts) <= 256
            or not all(_name(cut) for cut in cuts) or len(set(cuts)) != len(cuts)):
        raise ValueError("policy.cuts: supply 2 to 256 distinct crash points with short ASCII names")
    if not _name(policy["ack"]) or policy["ack"] not in cuts[1:]:
        raise ValueError("policy.ack: require cuts both before and after acknowledgment")
    old = policy["old"]
    if type(old) is not dict or not 1 <= len(old) <= 64 or not all(_name(key) for key in old):
        raise ValueError("policy.old: identify 1 to 64 objects by short ASCII names")
    _snapshot(old, old.keys(), "policy.old")
    _snapshot(policy["new"], old.keys(), "policy.new")
    if old == policy["new"]:
        raise ValueError("policy.new: make the update observable so a lost write can be detected")


def check(policy, facts):
    """Check the recovered state, then require replay to preserve that exact state."""
    validate(policy)
    if type(facts) is not dict or facts.keys() != {"readbacks"}:
        raise ValueError("facts: provide readbacks from isolated restarts")
    evidence = facts["readbacks"]
    if type(evidence) is not dict or evidence.keys() != set(policy["cuts"]):
        raise ValueError("facts.readbacks: fill the crash matrix with exactly one result per declared cut")
    old, new = policy["old"], policy["new"]
    ack = policy["cuts"].index(policy["ack"])
    updated = 0
    for i, cut in enumerate(policy["cuts"]):
        at = f"facts.readbacks.{cut}"
        row = evidence[cut]
        if type(row) is not dict or row.keys() != {"acknowledged", "first", "reopen"}:
            raise ValueError(f"{at}: supply acknowledged, first and reopen from the same crash trial")
        expected_ack = i >= ack
        if row["acknowledged"] is not expected_ack:
            raise ValueError(f"{at}.acknowledged: confirm this cut against the independent client receipt")
        first = row["first"]
        _snapshot(first, old.keys(), at + ".first")
        _snapshot(row["reopen"], old.keys(), at + ".reopen")
        if first != old and first != new:
            raise ValueError(f"{at}.first: torn or unknown state. Recover one complete generation")
        if i >= ack and first != new:
            raise ValueError(f"{at}.first: acknowledged update lost. Make the full update durable before acknowledgment")
        if row["reopen"] != first:
            raise ValueError(f"{at}.reopen: recovery changed a settled result. Make replay idempotent")
        if first == new:
            updated += 1
    return {"before_ack": ack, "after_ack": len(evidence) - ack, "new_snapshots": updated}


def example():
    """A restart exposes an old index beside updated contents."""
    old, new = {"data": "a" * 64, "index": "b" * 64}, {"data": "c" * 64, "index": "d" * 64}
    policy = {"old": old, "new": new, "cuts": ["writing", "committed", "received"], "ack": "received"}
    valid = {"readbacks": {}}
    for cut, state in zip(policy["cuts"], (old, new, new)):
        valid["readbacks"][cut] = {"acknowledged": cut == "received", "first": dict(state), "reopen": dict(state)}
    torn = deepcopy(valid)
    torn["readbacks"]["writing"]["first"]["data"] = new["data"]
    return policy, valid, torn

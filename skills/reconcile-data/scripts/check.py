"""Reconcile an observed delivery with a separately pinned inventory of immutable revisions."""


def _text(value):
    return (type(value) is str and 1 <= len(value) <= 128
            and value.isprintable() and value == value.strip())


def _rows(rows, path):
    if type(rows) is not list or len(rows) > 4096:
        raise ValueError(f"{path}: supply an array of up to 4096 rows for this snapshot")
    for i, row in enumerate(rows):
        at = f"{path}[{i}]"
        if type(row) is not list or len(row) != 3:
            raise ValueError(f"{at}: supply [key, revision, payload] including null for a deletion")
        key, revision, payload = row
        if not _text(key):
            raise ValueError(f"{at}[0]: use a printable key of 1–128 characters without surrounding spaces")
        if type(revision) is not int or not 1 <= revision < 2**63:
            raise ValueError(f"{at}[1]: supply a positive signed 64-bit revision")
        if payload is not None and not _text(payload) and not (type(payload) is int and -2**63 <= payload < 2**63):
            raise ValueError(f"{at}[2]: use null, a signed 64-bit integer or 1–128 printable characters "
                             "without surrounding spaces")
        yield (key, revision), payload


def _inventory(policy):
    if type(policy) is not dict or policy.keys() != {"snapshot", "expected", "allow_retries"}:
        raise ValueError("policy: pin exactly snapshot, expected and allow_retries before observation")
    if not _text(policy["snapshot"]):
        raise ValueError("policy.snapshot: pin a printable ID of 1–128 characters without surrounding spaces")
    if type(policy["allow_retries"]) is not bool:
        raise ValueError("policy.allow_retries: set true to permit identical redelivery or false to forbid it")
    source = {}
    for i, (identity, payload) in enumerate(_rows(policy["expected"], "policy.expected")):
        if identity in source:
            raise ValueError(f"policy.expected[{i}]: repeated identity from policy.expected[{source[identity][0]}]. "
                             "Assign one immutable payload to each source key and revision")
        source[identity] = (i, payload)
    return source


def validate(policy):
    _inventory(policy)


def check(policy, facts):
    source = _inventory(policy)
    if type(facts) is not dict or facts.keys() != {"snapshot", "events"}:
        raise ValueError("facts: capture exactly snapshot and events before deduplication")
    if not _text(facts["snapshot"]) or facts["snapshot"] != policy["snapshot"]:
        raise ValueError("facts.snapshot: collect the delivery at the pinned source snapshot")
    seen = set()
    for i, (identity, payload) in enumerate(_rows(facts["events"], "facts.events")):
        if identity not in source:
            raise ValueError(f"facts.events[{i}]: unexpected identity. Trace its source and isolate foreign events")
        index, original = source[identity]
        if payload != original:
            raise ValueError(f"facts.events[{i}][2]: payload conflicts with policy.expected[{index}]. "
                             "Restore the original value or assign the correction its own revision")
        if identity in seen and not policy["allow_retries"]:
            raise ValueError(f"facts.events[{i}]: duplicate delivery. Enforce one delivery per source revision")
        seen.add(identity)
    for identity, (index, _) in source.items():
        if identity not in seen:
            raise ValueError(f"facts.events: missing policy.expected[{index}]. Recover the absent source revision "
                             "before claiming completeness")
    return {"expected": len(source), "delivered": len(facts["events"]), "retries": len(facts["events"]) - len(source),
            "deletions": sum(payload is None for _, payload in source.values())}


def example():
    policy = {"snapshot": "batch-7", "allow_retries": True,
              "expected": [["a", 1, 5], ["a", 2, 4], ["b", 1, 3], ["b", 2, 4]]}
    good = {"snapshot": "batch-7", "events": [["b", 2, 4], ["a", 2, 4], ["a", 1, 5], ["b", 1, 3], ["a", 1, 5]]}
    bad = {"snapshot": "batch-7", "events": [["a", 1, 5], ["b", 1, 3], ["a", 1, 5], ["b", 1, 3]]}
    return policy, good, bad

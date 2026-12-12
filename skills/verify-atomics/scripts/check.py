"""Check a single-publication argument for two atomic locations and one writer."""

from copy import deepcopy
import re


NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}")


def _name(value):
    return type(value) is str and NAME.fullmatch(value)


def validate(policy):
    """Declare all readers of one payload published by a flag initially equal to zero."""
    if type(policy) is not dict or policy.keys() != {"writer", "readers", "flag", "payload"}:
        raise ValueError("policy: identify writer, readers, flag and payload")
    readers = policy["readers"]
    if type(readers) is not list or not 1 <= len(readers) <= 256:
        raise ValueError("policy.readers: name 1 to 256 threads that observe publication")
    if not all(_name(x) for x in (policy["flag"], policy["payload"], policy["writer"], *readers)):
        raise ValueError("policy: use short ASCII identifiers for threads and atomic objects")
    if policy["flag"] == policy["payload"]:
        raise ValueError("policy.flag: publish through an object distinct from the payload")
    if policy["writer"] in readers or len(set(readers)) != len(readers):
        raise ValueError("policy.readers: identify each reader thread once, distinct from the writer")


def _thread(policy, thread, events):
    """Parse one pair of operations in source order, optionally under one mutex."""
    at = f"facts.threads.{thread}"
    if type(events) is not list or len(events) not in (2, 4):
        raise ValueError(f"{at}: capture both operations and any enclosing lock and unlock")
    mutex = None
    if len(events) == 4:
        enter, *events, exit_event = events
        if (type(enter) is not list or len(enter) != 2 or enter[0] != "lock" or not _name(enter[1])
                or exit_event != ["unlock", enter[1]] or enter[1] in (policy["flag"], policy["payload"])):
            raise ValueError(f"{at}: enclose both operations with one matching lock and unlock")
        mutex = enter[1]
    writer = thread == policy["writer"]
    op = "store" if writer else "load"
    names = ("payload", "flag") if writer else ("flag", "payload")
    for i, (name, event) in enumerate(zip(names, events), start=int(mutex is not None)):
        path = f"{at}[{i}]"
        if type(event) is not list or len(event) != 4 or event[:2] != [op, policy[name]]:
            raise ValueError(f"{path}: expected {op} of {name}. Check program order or use a richer model")
        order, value = event[2:]
        if type(value) is not int or value not in (0, 1):
            raise ValueError(f"{path}: encode the initial value as 0 and published value as 1")
        if name == "flag":
            if order not in ("relaxed", "release" if writer else "acquire", "seq_cst") or value != 1:
                raise ValueError(f"{path}: supply a valid flag {op} order and a trace exercising publication")
            flag_order = order
        elif order != "relaxed" or value != 1:
            raise ValueError(f"{path}: require the new payload on the relaxed access. Check visibility and trace")
    return flag_order, mutex


def check(policy, facts):
    """Require an ordering argument even when every observed payload happens to be fresh."""
    validate(policy)
    if type(facts) is not dict or facts.keys() != {"threads"} or type(facts["threads"]) is not dict:
        raise ValueError("facts.threads: supply a mapping of thread IDs to program-order events")
    threads = facts["threads"]
    writer = policy["writer"]
    if threads.keys() != {writer, *policy["readers"]}:
        raise ValueError("facts.threads: supply the one writer and every declared reader exactly once")
    store, guard = _thread(policy, writer, threads[writer])
    synchronized = locked = 0
    for reader in policy["readers"]:
        load, mutex = _thread(policy, reader, threads[reader])
        if store in ("release", "seq_cst") and load in ("acquire", "seq_cst"):
            synchronized += 1
        elif guard is not None and guard == mutex:
            locked += 1
        else:
            raise ValueError(f"facts.threads.{reader}: the ordering argument cannot exclude flag 1 with payload 0. "
                             "Pair release with acquire on this flag or guard both pairs with one mutex")
    return {"release_acquire": synchronized, "shared_mutex": locked}


def example():
    """An observed successful read survives a weakening that breaks the argument."""
    policy = {"writer": "worker", "readers": ["ui"], "payload": "page", "flag": "ready"}
    valid = {"threads": {"worker": [["store", "page", "relaxed", 1], ["store", "ready", "release", 1]],
                         "ui": [["load", "ready", "acquire", 1], ["load", "page", "relaxed", 1]]}}
    weak = deepcopy(valid)
    weak["threads"]["ui"][0][2] = "relaxed"
    return policy, valid, weak

"""Check exact sharded top-k selection against a complete, fixed input snapshot."""


def _ids(values, count, path):
    if type(values) is not list or len(values) != count:
        raise ValueError(f"{path}: supply exactly {count} IDs to preserve cardinality and transfer limits")
    seen = set()
    for i, value in enumerate(values):
        if type(value) is not int or not 0 <= value < 32768 or value in seen:
            raise ValueError(f"{path}[{i}]: use a unique input record ID to preserve membership")
        seen.add(value)
    return seen


def validate(policy):
    if type(policy) is not dict or policy.keys() != {"scores", "shards", "k", "tie"}:
        raise ValueError("policy: pin scores, shards, k and tie to define the full ranking")
    scores = policy["scores"]
    if type(scores) is not list or not 1 <= len(scores) <= 32768:
        raise ValueError("policy.scores: supply 1 through 32768 scores indexed by record ID")
    for i, score in enumerate(scores):
        if type(score) is not int or not -(2**63) <= score < 2**63:
            raise ValueError(f"policy.scores[{i}]: provide a signed 64-bit score for exact ranking")
    if type(policy["k"]) is not int or not 1 <= policy["k"] <= len(scores):
        raise ValueError("policy.k: request between one and the population size so the result exists")
    if policy["tie"] not in ("id-asc", "id-desc"):
        raise ValueError("policy.tie: choose id-asc or id-desc for equal scores")
    shards = policy["shards"]
    if type(shards) is not list or not 1 <= len(shards) <= 1024:
        raise ValueError("policy.shards: supply 1 through 1024 complete labeled partitions")
    remaining = set(range(len(scores)))
    for i, shard in enumerate(shards):
        path = f"policy.shards[{i}]"
        if type(shard) is not list or len(shard) > len(remaining):
            raise ValueError(f"{path}: supply just the record IDs owned by this shard")
        ids = _ids(shard, len(shard), path)
        if not ids <= remaining:
            raise ValueError(f"{path}: assign each existing record ID to one shard only")
        remaining.difference_update(ids)
    if remaining:
        raise ValueError(f"policy.shards: missing ID {min(remaining)}. Include the complete snapshot")


def _selection(values, domain, k, order, path):
    chosen = _ids(values, min(k, len(domain)), path)
    if not chosen <= domain:
        raise ValueError(f"{path}: foreign winner. Select distinct IDs from this input only")
    if chosen:
        cutoff = max(map(order, chosen))
        for omitted in domain - chosen:
            if order(omitted) < cutoff:
                raise ValueError(f"{path}: omitted better ID {omitted}. Resolve the exact cutoff before trimming")
    return chosen


def check(policy, facts):
    validate(policy)
    if type(facts) is not dict or facts.keys() != {"sent", "result"}:
        raise ValueError("facts: capture sent IDs and the final result independently")
    sent, shards, k = facts["sent"], policy["shards"], policy["k"]
    if type(sent) is not list or len(sent) != len(shards):
        raise ValueError("facts.sent: include every shard, even an empty one, to verify transfer counts")

    def order(i):
        return -policy["scores"][i], i if policy["tie"] == "id-asc" else -i

    forwarded = set()
    for i, shard in enumerate(shards):
        forwarded.update(_selection(sent[i], set(shard), k, order, f"facts.sent[{i}]"))
    result = facts["result"]
    _selection(result, forwarded, k, order, "facts.result")
    for i in range(1, len(result)):
        if order(result[i - 1]) > order(result[i]):
            raise ValueError(f"facts.result[{i}]: wrong rank. Apply the exact score and tie order at the merge")
    return {"records": len(policy["scores"]), "winners": k, "transferred": len(forwarded),
            "transfer_limit": k * len(shards)}


def example():
    policy = {"scores": [0, 1, 0, 0], "shards": [[0, 1], [2, 3]], "k": 1, "tie": "id-asc"}
    return policy, {"sent": [[1], [2]], "result": [1]}, {"sent": [[0], [2]], "result": [0]}

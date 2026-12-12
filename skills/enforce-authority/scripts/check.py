"""Check a queued, single-grant fixture against independent decisions and sink readbacks."""

from copy import deepcopy
import re


SCOPE = ("principal", "tenant", "resource", "action")
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


def _fields(value, keys, path):
    if type(value) is not dict or value.keys() != set(keys):
        raise ValueError(f"{path}: incomplete or unexpected coverage. Supply exactly {', '.join(keys)}")


def _scope(value, path):
    _fields(value, SCOPE, path)
    for field in SCOPE:
        if type(value[field]) is not str or not TOKEN.fullmatch(value[field]):
            raise ValueError(f"{path}.{field}: ambiguous scope. Use a synthetic ID matching {TOKEN.pattern}")


def _tick(value, path):
    if type(value) is not int or not 0 <= value < 2**63:
        raise ValueError(f"{path}: uncertain event order. Supply a nonnegative 63-bit integer tick")


def validate(policy):
    _fields(policy, ("grant", "others", "queued_at", "effect_at", "expires_at"), "policy")
    for key in ("grant", "others"):
        _scope(policy[key], f"policy.{key}")
    for field in SCOPE:
        if policy["grant"][field] == policy["others"][field]:
            raise ValueError(f"policy.others.{field}: control repeats the grant. Pick a distinct ID")
    for field in ("queued_at", "effect_at", "expires_at"):
        _tick(policy[field], f"policy.{field}")
    if not policy["queued_at"] < policy["effect_at"] < policy["expires_at"]:
        raise ValueError("policy: grant window is unreachable. Require queued_at < effect_at < expires_at")


def _cases(policy):
    grant, at = policy["grant"], policy["effect_at"]
    yield "granted", grant, at, None
    yield "revoked", grant, at, at
    yield "expired", grant, policy["expires_at"], None
    for field in SCOPE:
        yield "other_" + field, {**grant, field: policy["others"][field]}, at, None


def check(policy, facts):
    validate(policy)
    _fields(facts, ("cases",), "facts")
    _fields(facts["cases"], [name for name, *_ in _cases(policy)], "facts.cases")
    for name, scope, at, revoked in _cases(policy):
        row = facts["cases"][name]
        path = f"facts.cases.{name}"
        _fields(row, ("request", "queued_at", "effect_at", "revoked_at", "decision", "effects"), path)
        _scope(row["request"], path + ".request")
        _tick(row["queued_at"], path + ".queued_at")
        _tick(row["effect_at"], path + ".effect_at")
        if row["revoked_at"] is not None:
            _tick(row["revoked_at"], path + ".revoked_at")
        if (row["request"] != scope or row["queued_at"] != policy["queued_at"]
                or row["effect_at"] != at or row["revoked_at"] != revoked):
            raise ValueError(f"{path}: wrong request or event order. Replay this exact policy case")
        allowed = scope == policy["grant"] and at < policy["expires_at"] and revoked is None
        required = "allow" if allowed else "deny"
        if row["decision"] != required:
            raise ValueError(f"{path}.decision: expected {required}. Check scoped authority at the effect")
        effects = row["effects"]
        if type(effects) is not list or len(effects) != int(allowed):
            raise ValueError(f"{path}.effects: expected {int(allowed)} committed effect(s). "
                             "Enforce the decision at the sink and read back all effects")
        if allowed:
            event = effects[0]
            _fields(event, ("scope", "at"), path + ".effects[0]")
            _scope(event["scope"], path + ".effects[0].scope")
            _tick(event["at"], path + ".effects[0].at")
            if event["scope"] != scope or event["at"] != at:
                raise ValueError(f"{path}.effects[0]: wrong effect. Bind the grant to the actual target and tick")
    return {"allowed": 1, "denied": 6, "committed": 1}


def example():
    grant = dict(principal="editor", tenant="north", resource="report", action="export")
    others = dict(principal="guest", tenant="south", resource="budget", action="edit")
    policy = dict(grant=grant, others=others, queued_at=10, effect_at=20, expires_at=30)
    cases = {}
    for name, request, at, revoked in _cases(policy):
        cases[name] = dict(request=dict(request), queued_at=10, effect_at=at, revoked_at=revoked,
                           decision="allow" if name == "granted" else "deny",
                           effects=[dict(scope=dict(grant), at=20)] if name == "granted" else [])
    good = {"cases": cases}
    bad = deepcopy(good)
    bad["cases"]["revoked"]["effects"].append(dict(scope=dict(grant), at=20))
    return policy, good, bad

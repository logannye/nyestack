"""Compare three synthetic runs at every declared recipient using digests of complete observations."""

from copy import deepcopy
import hashlib
import re


CHANNEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
DIGEST = re.compile(r"[a-f0-9]{64}")
RUNS = ("base", "private_change", "public_change")


def _fields(value, keys, path):
    if type(value) is not dict or value.keys() != set(keys):
        raise ValueError(f"{path}: coverage differs. Capture exactly {', '.join(keys)}")


def _digest(value, path):
    if type(value) is not str or not DIGEST.fullmatch(value):
        raise ValueError(f"{path}: invalid observation. Supply a lowercase SHA-256 digest")


def _series(values, count, path):
    if type(values) is not list or len(values) != count:
        raise ValueError(f"{path}: incomplete controls. Supply {count} ordered digests")
    for index, digest in enumerate(values):
        _digest(digest, f"{path}[{index}]")


def validate(policy):
    _fields(policy, ("contexts", "variants", "public", "released"), "policy")
    for key in ("contexts", "variants"):
        _series(policy[key], 2, f"policy.{key}")
        if policy[key][0] == policy[key][1]:
            raise ValueError(f"policy.{key}: control repeats baseline. Supply distinct synthetic inputs")
    for key, count in (("public", 2), ("released", 3)):
        channels = policy[key]
        if type(channels) is not dict or not 1 <= len(channels) <= 64:
            raise ValueError(f"policy.{key}: incomplete or excessive scope. Name 1 to 64 recipient channels")
        for name, values in channels.items():
            if type(name) is not str or not CHANNEL.fullmatch(name):
                raise ValueError(f"policy.{key}: ambiguous channel. Use a label matching {CHANNEL.pattern}")
            _series(values, count, f"policy.{key}.{name}")
        if all(values[0] == values[1] for values in channels.values()):
            field = "public context" if key == "public" else "private input"
            raise ValueError(f"policy.{key}: inert controls. Vary the {field} visibly in an approved view")
    if policy["public"].keys() & policy["released"].keys():
        raise ValueError("policy: ambiguous release. Assign each recipient channel to just one group")


def check(policy, facts):
    validate(policy)
    _fields(facts, RUNS, "facts")
    names = [*policy["public"], *policy["released"]]
    for index, run in enumerate(RUNS):
        row = facts[run]
        path = f"facts.{run}"
        _fields(row, ("context", "variant", "channels"), path)
        _digest(row["context"], path + ".context")
        _digest(row["variant"], path + ".variant")
        public_index = 1 if run == "public_change" else 0
        private_index = 1 if run == "private_change" else 0
        if (row["context"] != policy["contexts"][public_index]
                or row["variant"] != policy["variants"][private_index]):
            raise ValueError(f"{path}: incomparable inputs. Replay the declared pair with only one change")
        _fields(row["channels"], names, path + ".channels")
        for name in names:
            value = row["channels"][name]
            where = f"{path}.channels.{name}"
            _digest(value, where)
            if name in policy["public"]:
                if value != policy["public"][name][public_index]:
                    raise ValueError(f"{where}: public view changed unexpectedly. "
                                     "Restore the public projection and recapture the whole channel")
            elif value != policy["released"][name][index]:
                raise ValueError(f"{where}: release differs. Restore only the approved projection and replay")
    return {"runs": len(RUNS), "public": len(policy["public"]), "released": len(policy["released"])}


def example():
    def digest(text):
        return hashlib.sha256(text.encode("ascii")).hexdigest()

    policy = {"contexts": [digest("draft"), digest("done")],
              "variants": [digest("A"), digest("B")],
              "public": {"reply": [digest("pending"), digest("complete")],
                         "trace": [digest("queued"), digest("sent")]},
              "released": {"owner": [digest("A draft"), digest("B draft"), digest("A done")]}}
    good = {}
    for run, stage, secret in zip(RUNS, ("draft", "draft", "done"), ("A", "B", "A")):
        channels = {"reply": digest("pending" if stage == "draft" else "complete"),
                    "trace": digest("queued" if stage == "draft" else "sent"),
                    "owner": digest(f"{secret} {stage}")}
        good[run] = dict(context=digest(stage), variant=digest(secret), channels=channels)
    bad = deepcopy(good)
    bad["private_change"]["channels"]["trace"] = digest("queued B")
    return policy, good, bad

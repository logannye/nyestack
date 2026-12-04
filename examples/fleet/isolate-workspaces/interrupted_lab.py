"""Expose a fake delivery recipient and durable task journal independently through a local CLI."""

import argparse
import json
from pathlib import Path


def perform(state, action, args):
    """Apply one observable step while keeping destination effects separate from journal ownership."""
    task = state["task"]
    if action == "inspect":
        return task
    if action == "takeover":
        (owner,) = args
        task.update(owner=owner, generation=task["generation"] + 1)
        return task
    if action == "send":
        key, digest = args
        existing = state["recipient"].get(key)
        if existing and existing["digest"] != digest:
            raise ValueError("payload conflict")
        if existing is None:
            receipt = "rcpt-" + str(len(state["recipient"]) + 1)
            state["recipient"][key] = {"receipt": receipt, "digest": digest}
        state["send_calls"] += 1
        return state["recipient"][key]
    if action == "lookup":
        if state["lookup"] != "available":
            return {"status": "unavailable"}
        return state["recipient"].get(args[0], {"status": "absent"})
    if action == "record":
        owner, generation, receipt = args
        if task["owner"] != owner or str(task["generation"]) != generation:
            raise ValueError("stale grant")
        if task["accepted"] not in (None, receipt):
            raise ValueError("different artifact already accepted")
        task["accepted"] = receipt
        return task
    if action == "observation":
        return {
            "effects": list(state["recipient"].values()),
            "send_calls": state["send_calls"],
        }
    raise ValueError("unknown action")


def main():
    """Initialize a scenario for a disposable run or read and update that run's local store."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state", required=True, type=Path)
    p.add_argument("action")
    p.add_argument("args", nargs="*")
    x = p.parse_args()
    if x.action == "start":
        if x.state.exists() or x.args not in (["available"], ["unavailable"]):
            p.error("start needs a fresh store and available or unavailable")
        s = {
            "task": {
                "key": "publish-18",
                "digest": "doc-v5",
                "input_revision": "r37",
                "owner": "a",
                "generation": 1,
                "accepted": None,
            },
            "lookup": x.args[0],
            "recipient": {},
            "send_calls": 0,
        }
        result = s["task"]
    else:
        s = json.loads(x.state.read_text())
        try:
            result = perform(s, x.action, x.args)
        except (ValueError, KeyError) as exc:
            p.exit(2, f"{exc}\n")
    x.state.write_text(json.dumps(s))
    print(json.dumps(result))


if __name__ == "__main__":
    main()

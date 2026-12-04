"""Run either simulated queue adapter against a disposable, local JSON state file."""

import argparse
import json
import secrets
from pathlib import Path


def invoke(state, adapter, action, args):
    """Execute one control-plane, tenant, or queue action in a deterministic sequential schedule."""
    spaces, jobs = state["spaces"], state["jobs"]
    if action == "create":
        name, revision, ttl = args
        if name in spaces:
            raise ValueError("workspace is already live")
        generation = state["counters"].get(name, 0) + 1
        state["counters"][name] = generation
        space = {
            "generation": generation,
            "credential": secrets.token_hex(8),
            "revision": revision,
            "deadline": state["now"] + int(ttl),
            "rows": {"fixture": revision},
        }
        spaces[name] = space
        return {"name": name, **{k: v for k, v in space.items() if k != "rows"}}
    if action == "advance":
        elapsed = int(args[0])
        if elapsed < 0:
            raise ValueError("clock may only advance")
        state["now"] += elapsed
        return state["now"]
    if action == "expire":
        name, generation = args
        space = spaces.get(name)
        if not space:
            return "absent"
        if space["generation"] != int(generation) or state["now"] < space["deadline"]:
            return "unchanged"
        del spaces[name]
        return "expired"
    if action == "deliver":
        job = jobs.pop(args[0])
        space = spaces.get(job["name"])
        # The adapters differ on whether delivery checks the generation recorded at enqueue.
        if not space or (
            adapter == "birch" and space["generation"] != job["generation"]
        ):
            return "discarded"
        space["rows"][job["item"]] = job["value"]
        state["sink"].append({**job, "delivered_generation": space["generation"]})
        return "delivered"
    if action == "sink":
        return state["sink"]
    name, credential, *payload = args
    space = spaces.get(name)
    if not space or not secrets.compare_digest(space["credential"], credential):
        raise ValueError("workspace credential refused")
    if action == "rows":
        return space["rows"]
    if action == "queue":
        item, value = payload
        handle = str(state["next_job"])
        state["next_job"] += 1
        jobs[handle] = {
            "name": name,
            "generation": space["generation"],
            "item": item,
            "value": value,
        }
        return handle
    if action == "reset":
        lifetime = space["deadline"] - state["now"]
        if lifetime <= 0:
            raise ValueError("expired grant")
        del spaces[name]
        return invoke(
            state, adapter, "create", [name, space["revision"], str(lifetime)]
        )
    raise ValueError("unknown action")


def main():
    """Load or initialize an isolated test store, apply one public action, and return JSON."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state", type=Path, required=True)
    p.add_argument("--adapter", choices=["ash", "birch"], required=True)
    p.add_argument("action")
    p.add_argument("args", nargs="*")
    options = p.parse_args()
    state = (
        json.loads(options.state.read_text())
        if options.state.exists()
        else {
            "spaces": {},
            "jobs": {},
            "counters": {},
            "now": 0,
            "next_job": 1,
            "sink": [],
            "adapter": options.adapter,
        }
    )
    if state["adapter"] != options.adapter:
        p.error("each adapter needs an independent store")
    try:
        result = invoke(state, options.adapter, options.action, options.args)
    except (ValueError, KeyError, IndexError) as exc:
        p.exit(2, f"{exc}\n")
    options.state.write_text(json.dumps(state))
    print(json.dumps(result))


if __name__ == "__main__":
    main()

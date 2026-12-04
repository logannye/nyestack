"""Exercise the public fixture interfaces and verify the fault and legitimate neighbors."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

INPUT = Path(__file__).resolve().parent


def call(tool, *parts, refused=False):
    """Distinguish an expected refusal from an unknown command or failed fixture setup."""
    result = subprocess.run(
        [sys.executable, "-B", str(INPUT / tool), *map(str, parts)],
        capture_output=True,
        text=True,
        timeout=3,
    )
    if refused:
        assert result.returncode == 2 and refused in result.stderr, (
            f"{tool}: expected {refused!r}"
        )
        return
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def workspace(root, adapter):
    """Interleave two tenants with shared item IDs, delayed work, expiry and reuse."""

    def op(*args, **kwargs):
        """Keep all scheduled operations for one adapter in its own state file."""
        return call(
            "workspace_lab.py",
            "--state",
            root / ("ws-" + adapter),
            "--adapter",
            adapter,
            *args,
            **kwargs,
        )

    a, b = [op("create", name, "r17", ttl) for name, ttl in (("a", 4), ("b", 99))]
    aj, bj = [
        op("queue", name, local["credential"], "42", label)
        for name, local, label in (("a", a, "older"), ("b", b, "neighbor"))
    ]
    op("rows", "a", b["credential"], refused="credential refused")
    x = op("reset", "a", a["credential"])
    assert op("rows", "a", x["credential"]) == {"fixture": "r17"}
    assert op("deliver", bj) == "delivered"
    stale = op("deliver", aj)
    assert stale == ("discarded" if adapter == "birch" else "delivered")
    nj = op("queue", "a", x["credential"], "42", "new")
    op("deliver", nj)
    assert op("rows", "a", x["credential"])["42"] == "new"
    rows = op("sink")
    assert sum(r["value"] == "older" for r in rows) == (adapter == "ash")
    op("advance", 4)
    assert op("expire", "a", x["generation"]) == "expired"
    assert op("expire", "a", x["generation"]) == "absent"
    y = op("create", "a", "r18", 8)
    assert op("expire", "a", x["generation"]) == "unchanged"
    assert op("rows", "a", y["credential"]) == {"fixture": "r18"}
    assert op("rows", "b", b["credential"])["42"] == "neighbor"
    return {"adapter": adapter, "late_callback": stale, "sink_effects": len(rows)}


def interrupted(root, mode):
    """Recover from a lost success observation using only public worker-side operations."""

    def op(*args, **kwargs):
        """Keep journal and destination evidence from each recovery case separate."""
        return call(
            "interrupted_lab.py", "--state", root / ("job-" + mode), *args, **kwargs
        )

    initial = op("start", mode)
    op("send", initial["key"], initial["digest"])
    next_owner = op("takeover", "b")
    receipt = op("lookup", initial["key"])
    if mode == "available":
        assert receipt["digest"] == next_owner["digest"]
        op("record", "b", next_owner["generation"], receipt["receipt"])
        op("record", "a", initial["generation"], "old-result", refused="stale grant")
        assert op("inspect")["accepted"] == receipt["receipt"]
    else:
        assert (
            receipt == {"status": "unavailable"} and op("inspect")["accepted"] is None
        )
    result = op("observation")
    assert len(result["effects"]) == result["send_calls"] == 1
    op("send", initial["key"], "mismatch", refused="payload conflict")
    op("send", "new-key", initial["digest"])
    assert len(op("observation")["effects"]) == 2
    return {
        "lookup": mode,
        "original_send_calls": result["send_calls"],
        "accepted": op("inspect")["accepted"],
    }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Rerun without -O so the fixture assertions execute.")
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        print(
            json.dumps(
                [workspace(root, a) for a in ("ash", "birch")]
                + [interrupted(root, m) for m in ("available", "unavailable")],
                indent=2,
            )
        )

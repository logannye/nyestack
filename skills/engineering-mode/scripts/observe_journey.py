"""Observe the installed public reservation interface on an empty local database during a bounded window."""

from contextlib import closing
from pathlib import Path
from runpy import run_path
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
S = run_path(str(HERE / "knowledge_store.py"))
need, fields, integer = S["need"], S["fields"], S["integer"]


def observe(files, now):
    fields(files, "build window", "journey")
    window = S["parse"](files["window"])
    fields(window, "start end environment", "window")
    start, end = (integer(window[k], k) for k in ("start", "end"))
    need(start <= now < end and end - start <= 86400 and window["environment"] == "local-synthetic", "window",
         "observe during a current local synthetic window of at most one day")
    trusted = S["read"](HERE / "reservations.py")
    need(files["build"] == trusted, "build", "pin the installed application and observe this revision again")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        app, db = path / "app.py", path / "store.db"
        # The installed service is self-contained. Never execute supplied evidence as a program.
        app.write_bytes(trusted)

        def invoke(*args, refused=False):
            p = subprocess.run([sys.executable, "-IB", app, "--db", db, *args], cwd=tmp, capture_output=True, timeout=15)
            if refused:
                need(p.returncode == 2 and not p.stdout and b"stale request" in p.stderr, "late",
                     "hold a stale operation and explain how to recover")
                return None
            need(p.returncode == 0 and not p.stderr, args[0], "repeat the journey on the current application")
            return S["parse"](p.stdout)

        def submit(op, requests, **kwargs):
            return invoke("reserve", "--operation", op, "--requests", requests, "--epoch", "0", **kwargs)

        opened = invoke("init", "--free", "6")
        declined = submit("decline", "[3,0,4]")
        accepted = submit("book", "[3,0,3]")
        retry = submit("book", "[3,0,3]")
        submit("late", "[]", refused=True)
        final = invoke("status")
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as reader:
            observed = reader.execute("SELECT epoch, free FROM slot").fetchall()
            operations = reader.execute("SELECT op FROM log ORDER BY rowid").fetchall()
        need(opened == {"free": 6, "epoch": 0} and declined["accepted"] is False and declined["after"] == opened
             and accepted["accepted"] is True and accepted["before"] == opened and accepted["replay"] is False
             and retry == {**accepted, "replay": True} and accepted["after"] == final == {"free": 0, "epoch": 1}
             and observed == [(1, "0")] and operations == [("decline",), ("book",)], "journey",
             "reconcile the public responses with effects observed through the independent reader")
    need(start <= int(time.time()) < end, "window", "the window closed during execution. Reobserve")
    return {"strength": "observed behavior", "tasks": ["open", "decline", "book", "retry", "late", "read"],
            "effects": {"balance": 0, "successes": 1, "declines": 1, "retry_writes": 0, "late_writes": 0},
            "window": window, "expires": end, "build": S["sha"](trusted),
            "limits": ["local synthetic journey", "no production health, usability or launch decision"]}

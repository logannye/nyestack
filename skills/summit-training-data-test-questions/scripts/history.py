"""Keep private Summit review notes outside the package. Read one JSON object from stdin per write."""
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import sys


ROOT = Path.home() / ".nyestack-summit"
FILE = "history.jsonl"
COMMON = {"item", "version", "lesson"}
REVIEW = {"rules", "mechanism", "prediction", "decision", "checks", "screen", "screen_limit",
          "source", "modality", "related", "revision"}
OUTCOME = {"status", "portal_id", "finding", "official_counts", "reviewer"}
CHECKS = {"history", "givens", "inference", "science", "verification", "alternative",
          "classification", "wording", "grading", "delivery"}
ATTEMPTS = {"sound", "reasoning", "guess", "shortcut", "missing_fact", "ambiguity",
            "contradiction", "cutoff", "unverified", "other"}


def require(condition, repair):
    if not condition:
        raise ValueError(repair)


def note(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 1200


def unique(pairs):
    obj = dict(pairs)
    require(len(pairs) == len(obj), "duplicate field would hide evidence. Keep one entry per field")
    return obj


def validate_review(data):
    require(data.get("decision") in ("advance", "revise", "retire", "historical"),
            "decision must be advance, revise, retire or historical")
    require("mechanism" in data and "rules" in data, "supply mechanism and rules for comparisons")
    require(data.get("source", "unknown") in ("original", "published", "unknown"),
            "use original, published or unknown for source")
    require(data.get("modality", "unknown") in ("text", "image", "unknown"),
            "use text, image or unknown for modality")
    checks = data.get("checks", {})
    require(isinstance(checks, dict) and checks.keys() <= CHECKS and all(map(note, checks.values())),
            "checks must contain named review notes. See references/review.md")
    screen = data.get("screen")
    if "screen" in data:
        require(isinstance(screen, dict) and set(screen) in (
            {"revision", "attempts", "notes"}, {"revision", "attempts", "notes", "without_image"})
            and note(screen["revision"]) and note(screen["notes"]),
            "screen requires revision, attempts and notes, optionally without_image")
        for field in ("attempts", "without_image"):
            if field in screen:
                rows = screen[field]
                require(isinstance(rows, list) and rows and all(note(v) and v in ATTEMPTS for v in rows),
                        f"screen.{field} needs a code per attempt, including cutoffs. See references/review.md")
        require("screen_limit" not in data, "report observed attempts separately from untested versions")
        require("revision" not in data, "use screen.revision alone for a screened review")
    if data["decision"] != "historical" and (screen or data["decision"] == "advance"):
        revision = (screen or data).get("revision", "")
        require(re.fullmatch("[0-9a-f]{64}", revision),
                "freeze the solver inputs and supply their lowercase SHA-256 digest as revision")
    if data["decision"] != "advance":
        return
    missing = CHECKS - checks.keys()
    require(not missing, "open checks prevent advance. Supply evidence for " + ", ".join(sorted(missing)))
    require("prediction" in data and data.get("source") in ("original", "published")
            and data.get("modality") in ("text", "image"),
            "supply prediction, verified source label and modality before advance")
    if not screen:
        require("screen_limit" in data, "record the screen or explain why local checks were unavailable")
        return
    results = set(screen["attempts"])
    require(results == {"sound", "reasoning"},
            "screen.attempts needs a sound solve and genuine reasoning misses only. Investigate or revise")
    if data["modality"] == "image":
        require(screen.get("without_image") == ["missing_fact"] * 3,
                "screen.without_image needs three misses attributable to missing visual evidence")
    else:
        require("without_image" not in screen, "remove image results from a text-only review")


def validate(kind, data):
    require(kind in ("record", "outcome") and isinstance(data, dict), "use one review or outcome object")
    require(set(data) <= COMMON | (REVIEW if kind == "record" else OUTCOME),
            "unexpected field. Use only the summary fields in references/review.md")
    require(COMMON <= data.keys() and type(data["version"]) is int and data["version"] > 0,
            "supply item, positive integer version and lesson")
    for field in data.keys() - {"version", "checks", "screen"}:
        require(note(data[field]), f"{field} needs a nonempty summary of at most 1200 characters")
    require(re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", data["item"]), "use a short lowercase item slug")
    if kind == "record":
        validate_review(data)
    else:
        require(data.get("status") in ("pending", "accepted", "returned", "rejected", "duplicate")
                and "finding" in data, "supply observed status and finding. Keep local predictions in record")


@contextmanager
def history(write):
    if write:
        ROOT.mkdir(mode=0o700, exist_ok=True)
    directory = os.open(ROOT, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
    try:
        info = os.fstat(directory)
        require(info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700,
                "use an owner-only history directory (0700)")
        flags = os.O_RDWR | os.O_APPEND | os.O_CREAT if write else os.O_RDONLY
        fd = os.open(FILE, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600, dir_fd=directory)
        with os.fdopen(fd, "a+" if write else "r", encoding="utf-8") as stream:
            info = os.fstat(fd)
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.getuid()
                    and stat.S_IMODE(info.st_mode) == 0o600, "use one owner-only regular history file (0600)")
            fcntl.flock(fd, fcntl.LOCK_EX if write else fcntl.LOCK_SH)
            stream.seek(0)
            yield stream
    finally:
        os.close(directory)


def replay(events):
    latest = {}
    screens = {}
    closed = {}
    for n, event in enumerate(events, 1):
        try:
            require(isinstance(event, dict) and set(event) == {"summit_private_v1", "time", "data"}
                    and note(event["time"]), "unknown history format")
            kind, data = event["summit_private_v1"], event["data"]
            validate(kind, data)
            key = data["item"], data["version"]
            if key[0] in closed:
                require(key[1] <= closed[key[0]], "closed item. Check eligibility and use a new slug for a new task")
            if kind == "record":
                screen = data.get("screen")
                revision = (screen or data).get("revision")
                if revision in screens and (screen or data["decision"] == "advance"):
                    require(screen == screens[revision],
                            "retain the frozen screen. Change the inference and retest the new revision")
                if screen:
                    screens[revision] = screen
                require(key not in latest or latest[key]["rules"] == data["rules"],
                        "rules changed for this version. Check the item and version")
                require(key not in latest or "status" not in latest[key],
                        "submitted version is frozen. Use outcome or record a new version")
                latest[key] = dict(data)
            else:
                require(key in latest, "record this version before adding a portal outcome")
                if latest[key].get("status") not in (None, "pending"):
                    require(data["status"] == latest[key]["status"],
                            "terminal outcome already recorded. Use a new item for a net-new submission")
                original = latest[key].get("portal_id")
                require(not original or original == data.get("portal_id", original),
                        "portal_id changed. Use a new item for a new submission")
                if "portal_id" in data:
                    for (slug, _), previous in latest.items():
                        if "portal_id" in previous:
                            same_task = previous["portal_id"] == data["portal_id"]
                            require(same_task == (slug == key[0]),
                                    "inconsistent portal_id. Keep each portal task under one slug")
                if data["status"] in ("accepted", "rejected", "duplicate"):
                    require(closed.get(key[0], key[1]) == key[1],
                            "conflicting terminal results. Check the version and task identity")
                    closed[key[0]] = key[1]
                latest[key].update(data)
        except ValueError as exc:
            raise ValueError(f"event {n}: {exc}") from None
    return latest


def load(stream):
    events = []
    for n, line in enumerate(stream, 1):
        try:
            require(line.endswith("\n"), "partial write")
            events.append(json.loads(line, object_pairs_hook=unique))
        except ValueError:
            raise ValueError(f"history line {n} is damaged. Restore a verified copy before appending") from None
    return events


def report(command, events, latest, item):
    if command == "show":
        return [e for e in events if e["data"]["item"] == item]
    if command == "lessons":
        fields = ("item", "version", "rules", "mechanism", "decision", "status", "lesson")
        return [dict({k: row[k] for k in fields if k in row}, screened="screen" in row)
                for row in latest.values()]
    counts = defaultdict(Counter)
    for row in latest.values():
        if "status" in row:
            group = "first" if row["version"] == 1 else "revision"
            counts[row["rules"], group][row["status"]] += 1
    return [{"rules": rules, "group": group, "decided": sum(total.values()) - total["pending"],
             "counts": total} for (rules, group), total in sorted(counts.items())]


def display(command, rows):
    # The import checker recognizes this marker in both structured fields and reference text.
    print(json.dumps({"summit_private_v1": command, "data": rows}))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for name in ("record", "outcome", "lessons", "summary"):
        commands.add_parser(name)
    commands.add_parser("show").add_argument("item")
    args = cli.parse_args()
    write = args.command in ("record", "outcome")
    try:
        if write:
            data = json.load(sys.stdin, object_pairs_hook=unique)
            validate(args.command, data)
        with history(write) as stream:
            events = load(stream)
            if write:
                entry = {"summit_private_v1": args.command,
                         "time": datetime.now(timezone.utc).isoformat(), "data": data}
                replay(events + [entry])
                stream.write(json.dumps(entry, sort_keys=True) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
                print("Recorded private event.")
            else:
                display(args.command, report(args.command, events, replay(events), getattr(args, "item", None)))
    except FileNotFoundError:
        if not write:
            display(args.command, [])
            return 0
        print("History directory unavailable. Check the home directory before recording.", file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        reason = exc.strerror if isinstance(exc, OSError) else str(exc)
        print(f"Private history: {reason}. Inspect the local file and recheck with history.py summary.",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

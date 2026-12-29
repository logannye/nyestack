"""Query the released roadmap and declaration graph. Never execute catalog values."""

from collections import defaultdict, deque
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from gate_arguments import GateParser
from engine_io import encode, key
from proof_catalog import Library, identifier, references
from proof_explore import optional_index, validate
from proof_shapes import load_projection

SCHEMA = "nyestack.navigation/1"
SCRIPTS = "skills/engineering-mode/scripts/"


def check(ok, field, repair):
    if not ok:
        raise ValueError(f"{field}: NYE-NAV-01 navigation held. {repair} Rerun navigate.py check.")


def roadmap(lib):
    doc = lib.table("roadmap.json")
    check(type(doc) is dict and doc.keys() == {"schema", "items"} and
          doc["schema"] == "nyestack.roadmap/1" and type(doc["items"]) is dict and
          0 < len(doc["items"]) <= 128, "roadmap.json", "Restore the versioned item table.")
    roles = lib.table("capabilities.json")["resources"]
    items = doc["items"]
    for name, row in items.items():
        field = "roadmap.json/" + name
        check(identifier(name) and type(row) is dict and
              set(row) == set("track status requires tools checks goal accept inspect".split()),
              field, "Restore the ID, track, status, prerequisites, controls and next operation.")
        for k in ("goal", "accept"):
            check(type(row[k]) is str and row[k].strip() and row[k].isprintable() and len(row[k]) <= 512,
                  field + "/" + k, "Supply a short testable statement.")
        check(row["status"] in ("implemented", "open", "held") and
              type(row["track"]) is str and re.fullmatch("S[1-5]|P[0-2]|hold", row["track"]) and
              (row["track"] == "hold") == (row["status"] == "held"),
              field, "Keep holds explicit and use a known track and status.")
        for k in ("requires", "tools", "checks"):
            values = row[k]
            check(type(values) is list and all(type(v) is str for v in values)
                  and len(values) == len(set(values)), field + "/" + k, "List distinct IDs or paths.")
        check(set(row["requires"]) <= items.keys() - {name}, field + "/requires",
              "Resolve every dependency to a different roadmap item.")
        if row["status"] == "held":
            check(not row["tools"] and not row["checks"] and row["inspect"] is None, field,
                  "Remove the operation from the held item.")
            continue
        check(row["tools"] and all(re.fullmatch(r"[a-z_]+\.py", k) and SCRIPTS + k in lib.resources
                                   and roles.get(SCRIPTS + k) == "controller" for k in row["tools"]), field + "/tools", "Select registered controller scripts.")
        check(row["checks"] and all(re.fullmatch(r"tests/[a-z_]+\.py", k) for k in row["checks"]),
              field + "/checks", "List the repository tests covering this item.")
        check(type(row["inspect"]) is str and re.fullmatch(r"[a-z_]+\.py[ A-Za-z0-9_-]+", row["inspect"])
              and row["inspect"].split()[0] in row["tools"], field + "/inspect",
              "Name a read-only example using one of the listed scripts.")

    pending = set(items)
    while pending:
        ready = {v for v in pending if not pending.intersection(items[v]["requires"])}
        check(ready, "roadmap.json/" + min(pending), "Break the circular prerequisite chain.")
        for v in ready:
            if items[v]["status"] == "implemented":
                check(all(items[k]["status"] == "implemented" for k in items[v]["requires"]),
                      "roadmap.json/" + v, "Reopen this item until its prerequisites are implemented.")
        pending -= ready
    return items


def walk(edges, origin):
    """One deterministic shortest witness per node, even with cycles or shared parents."""
    queue = deque([origin])
    seen = {origin}
    while queue:
        node = queue.popleft()
        for child in sorted(edges.get(node, ())):
            if child not in seen:
                seen.add(child)
                queue.append(child)
                yield child, node


def plan(lib, action, item=None):
    rows = roadmap(lib)
    if item is not None:
        check(item in rows, "item", "Choose an ID from navigate.py list.")
    if action == "check":
        return dict(count=len(rows), roadmap=key(rows))
    if action == "affected":
        reverse = defaultdict(list)
        for name, row in rows.items():
            for p in row["requires"]:
                reverse[p].append(name)
        return dict(item=item, reconsider=[dict(id=k, via=v) for k, v in walk(reverse, item)])
    result = []
    for name, row in sorted(rows.items(), key=lambda x: (x[1]["track"], x[0])):
        blockers = [p for p in row["requires"] if rows[p]["status"] != "implemented"]
        if action == "show" and name == item:
            return dict(id=name, **row, blocked_by=blockers)
        if action == "next" and (blockers or row["status"] != "open"):
            continue
        result.append(dict(id=name, track=row["track"], status=row["status"],
                           goal=row["goal"], blocked_by=blockers))
    return dict(items=result)


def impact(lib, target, upstream, offset, limit, snapshot):
    """Separate observed core references, optional requirements and editorial links."""
    check(1 <= limit <= 16 and offset >= 0, "page", "Use --limit 1..16 and a nonnegative offset.")
    _, _, deps = load_projection(lib)
    clients = optional_index(lib)
    data = lib.table("research-questions.json")
    validate(lib, data, clients)
    check(not (clients.keys() & deps.keys()), "declarations", "Disambiguate the two provider scopes.")
    links = {**deps, **{k: row["requires"] for k, row in clients.items()}}
    reverse = defaultdict(set)
    for name, parents in links.items():
        for p in parents:
            reverse[p].add(name)
    methods = defaultdict(set)
    related = defaultdict(set)
    for law, row in lib.entries.items():
        for ref in references(row):
            methods[ref["theorem"]].add(law)
    for q, row in data["questions"].items():
        for law in row["links"]:
            related[law].add(q)
    root = lib.entries[target]["law"]["theorem"] if target in lib.entries else target
    check(root in links or root in reverse, "target", "Choose an exact law ID or registered declaration.")
    stamp = key([SCHEMA, lib.release, root, upstream])
    check(snapshot == stamp or (snapshot is None and offset == 0), "snapshot",
          "Restart at offset 0 and use the returned --snapshot with the same direction and target.")
    # External roots have no locally indexed body. Stop there in the upstream direction.
    queue = [(root, None), *walk(links if upstream else reverse, root)]
    check(offset < len(queue), "offset", "Continue from next_offset or restart the query.")
    items = []
    for name, parent in queue[offset:offset + limit]:
        referencing = parent if upstream else name
        edge = "optional-requirement" if referencing in clients else "core-reference"
        questions = set(clients.get(name, {}).get("questions", []))
        for law in methods[name]:
            questions.update(related[law])
        profile = "core" if name in deps else "optional" if name in clients else "external"
        items.append(dict(name=name, profile=profile, via=parent, edge=edge if parent else None,
                          laws=sorted(methods[name]), linked_questions=sorted(questions)))
    end = offset + len(items)
    return dict(snapshot=stamp, root=root, direction="inputs" if upstream else "consumers",
                count=len(queue), items=items, next_offset=end if end < len(queue) else None,
                scope="Registered edges only. Question links are leads. Recheck each active use separately.")


def main():
    cli = GateParser(description=__doc__, allow_abbrev=False)
    commands = cli.add_subparsers(dest="action", required=True)
    for action in ("list", "check", "next"):
        commands.add_parser(action)
    for action in ("show", "affected"):
        commands.add_parser(action).add_argument("item")
    query = commands.add_parser("impact", allow_abbrev=False)
    query.add_argument("target", help="Exact core law ID or declaration name")
    query.add_argument("--upstream", action="store_true", help="Trace inputs in place of consumers")
    query.add_argument("--limit", type=int, default=5)
    query.add_argument("--offset", type=int, default=0)
    query.add_argument("--snapshot", help="Required on continuation pages")
    args = cli.parse_args()
    try:
        lib = Library()
        if args.action == "impact":
            report = impact(lib, args.target, args.upstream, args.offset, args.limit, args.snapshot)
        else:
            report = plan(lib, args.action, getattr(args, "item", None))
        lib.recheck()
        print(encode(dict(schema=SCHEMA, provider=lib.release, authority="none", **report)).decode())
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        cli.exit(2, f"navigate.py: {exc}\n")


if __name__ == "__main__":
    main()

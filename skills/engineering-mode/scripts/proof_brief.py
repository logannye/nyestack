"""Bounded, read-only discovery over one provider. Expand before checking a selected use."""

from engine_io import MIB, encode, key
from proof_explore import explore


SCHEMA = "nyestack.proof-brief/1"
STREAMS = ("question", "law", "client")
DEFAULT_BYTES = 4096


def refuse(field, fix):
    raise ValueError(f"{field}: NYE-BRIEF-01 discovery held. {fix} Rerun proof_library.py explore --view brief.")


def preview(kind, row):
    if kind == "question":
        return row
    if kind == "client":
        fields = ("role", "scope", "status", "requires", "excludes")
        return {name: row[name] for name in fields}
    fields = ("direction", "goal", "guides", "limit", "status", "requires")
    item = {name: row[name] for name in fields}
    if row["unreported"] != row["requires"]:
        item["unreported"] = row["unreported"]
    # An exact theorem can be a challenge or auxiliary lemma for the parent law.
    if "matched" in row:
        hit = row["matched"]
        item["matched"] = dict(role=hit["role"], name=hit["signature"]["name"])
    if "consumers" in row:
        item["consumers"] = [dict(role=hit["role"], name=hit["signature"]["name"]) for hit in row["consumers"]]
    return item


def continuation(snapshot, kind, position):
    # A cursor detects drift. It confers no authority to rely on a result.
    return f"{kind}:{position}:{key([snapshot, kind, position])}"


def advance(data, snapshot, cursor):
    if cursor is None:
        return dict.fromkeys(STREAMS, 0)
    kind, _, tail = cursor.partition(":")
    number = tail.partition(":")[0]
    if kind in STREAMS and len(number) <= 6 and number.isascii() and number.isdecimal():
        start = int(number)
        if start < data[kind + "_count"] and cursor == continuation(snapshot, kind, start):
            return {kind: start}
    refuse("--cursor", "Start a fresh search or use a returned cursor with the original filters and provider.")


def check_size(size, budget):
    if size > budget:
        refuse("--max-bytes", f"Need {size} bytes for this response. Increase the budget or narrow the search.")


def present(lib, *, cursor=None, expand=None, pin=None, max_bytes=None, limit=5,
            summary=False, offset=0, **filters):
    if summary or offset:
        refuse("--view", "Use --overview or --offset only in full mode. For a brief page use --cursor.")
    budget = (MIB if expand is not None else DEFAULT_BYTES) if max_bytes is None else max_bytes
    if type(budget) is not int or not 1 <= budget <= MIB:
        refuse("--max-bytes", f"Choose 1–{MIB} bytes including the final newline.")
    data = explore(lib, limit=limit, _all_matches=True, **filters)
    # Defaults shared by direct Python calls and argparse. Page size is negotiable on retry.
    query = dict(query="", have=(), binder=(), symbol=(), anchors_only=False)
    query.update({k: v for k, v in filters.items() if v is not None})
    snapshot = key([SCHEMA, lib.release, query, *[data[k + "_order"] for k in STREAMS]])
    view = dict(snapshot=snapshot, status=data["status"])
    result = dict(schema=SCHEMA, provider=lib.release, state="inventory", scope=data["scope"], discovery=view)
    if data["reported"]:
        view["reported"] = data["reported"]
    if expand is not None:
        if cursor is not None or pin != snapshot:
            refuse("--pin", "Repeat the same search without --cursor and use its discovery.snapshot with --expand.")
        kind, _, name = expand.partition(":")
        if kind not in STREAMS or name not in data[kind + "s"]:
            refuse("--expand", "Select question:ID, law:ID or client:ID from this search.")
        record = data[kind + "s"][name]
        view.update(kind=kind, id=name, record=record, sha256=key(record))
        check_size(len(encode(result)) + 1, budget)
        return result
    if pin is not None:
        refuse("--pin", "Include --expand for a pinned record or remove --pin.")

    # Start all streams together. A continuation consumes one stream only, so a
    # long optional list never re-emits the parent question or sibling laws.
    starts = advance(data, snapshot, cursor)
    stops = starts.copy()
    view["next"] = {}

    def refresh(kind):
        end = stops[kind]
        ids = data[kind + "_order"][starts[kind]:end]
        view[kind + "_order"] = ids
        view[kind + "s"] = {name: preview(kind, data[kind + "s"][name]) for name in ids}
        if end < view[kind + "_count"]:
            view["next"][kind] = continuation(snapshot, kind, end)
        else:
            view["next"].pop(kind, None)
        view["incomplete"] = bool(view["next"])

    for kind in starts:
        view[kind + "_count"] = data[kind + "_count"]
        refresh(kind)
    for _ in range(limit):
        if not view["next"]:
            break
        for kind in starts:
            if kind not in view["next"]:
                continue
            stops[kind] += 1
            refresh(kind)
            size = len(encode(result)) + 1
            if size > budget:
                stops[kind] -= 1
                if stops == starts:
                    check_size(size, budget)
                refresh(kind)
                return result
    check_size(len(encode(result)) + 1, budget)
    return result

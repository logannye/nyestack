"""Read the pinned external Engine as data. No installation, network or code from the ZIP's scripts."""

from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
from runpy import run_path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ARCHIVE = "bf6d20023af1f7601644d4306a062d7afab258534f58eded171f60d7c22cdbc4"
PROVIDER = "e4ab0f970bcc4fdc081be741079267e20e3e6bcccea8cf2c07d566e32898dc93"
PREFIX = "Phase-0-Completion/"
PRIOR = ("EngineClient", "TransferClient", "JointClient")
MANIFEST = json.loads((HERE / "engine-pins.json").read_bytes())
CLIENTS = ("AssuranceClient", "LiveClient", "CompositionClient", "MigrationClient",
           "ByteClient", "OutboundClient", "FileClient")
PINS = {name: row["sha256"] for name, row in MANIFEST["clients"].items()}
GROUPS = {"history": 19, "bundles": 41, "reviews": 5}
POLICY = ("expired", "wrongSlot", "wrongVersion", "trailing", "truncated", "denied")


def need(condition, location, repair):
    if not condition:
        raise ValueError(f"{location}: NYE-A2-05 Engine replay held. {repair} Rerun check.py --engine.")


def digest(data):
    return sha256(data).hexdigest()


def package(path):
    raw = path.read_bytes()
    need(digest(raw) == ARCHIVE, path,
         "Use the reviewed Phase 0 ZIP or qualify a new release and its clients.")
    with ZipFile(BytesIO(raw)) as z:
        files = json.loads(z.read(PREFIX + "Files.json"))
        names = {PREFIX + n for n in files.keys() | {"Files.json"}}
        need(len(z.infolist()) == len(names) == 29 and set(z.namelist()) == names, path,
             "Restore the original inventory.")
        for name, pin in files.items():
            need(digest(z.read(PREFIX + name)) == pin, name, "Restore the exact member.")
        source = z.read(PREFIX + "PhaseZeroComplete.lean")
        need(digest(source) == PROVIDER, path, "Restore the combined Lean source.")
        return source, z.read(PREFIX + "tests/Fixtures.zip")


def fixtures(raw):
    cases = {}
    with ZipFile(BytesIO(raw)) as z:
        for group, count in GROUPS.items():
            table = json.loads(z.read(group + "/index.json"))
            need(len(table) == count, group, "Check all histories, bundles and reviews.")
            for name, row in table.items():
                fields = {}
                for k, pin in row["files"].items():
                    full = f"{group}/{name}/{k}.bin"
                    data = z.read(full)
                    need(digest(data) == pin, full, "Restore the original binary input.")
                    fields[k] = data
                cases[group, name] = row, fields
    return cases


def clients():
    """Adapt only the module imports in the three previously enrolled A1 clients."""
    prior = run_path(str(HERE.parent / "capability/check.py"))
    inputs = {}
    for group, names in (("capability", PRIOR), ("assurance", CLIENTS)):
        notes = (HERE.parent / group / "Interop.md").read_text(encoding="utf-8")
        for name in names:
            blocks = re.findall(r"^### " + name + r"\n\n\x60{3}lean\n(.*?)^\x60{3}$",
                                notes, re.M | re.S)
            need(len(blocks) == 1, name, "Restore one complete Lean client in Interop.md.")
            raw = blocks[0].encode()
            if group == "capability":
                need(digest(raw) == prior["EXTERNAL"][name], name,
                     "Check the A1 client before redirecting imports.")
                raw = re.sub(rb"^import (?:PhaseFour|Compose)$", b"import PhaseZeroComplete",
                             raw, flags=re.M)
            need(digest(raw) == PINS[name], name, "Review the exact source, imports and new pin.")
            inputs[name] = raw
    return inputs


def stage(root, samples):
    jobs = []
    for (group, name), (case, data) in samples.items():
        if group == "history":
            continue
        label = str(len(jobs))
        obs = samples["history", case["history"]][1]["observed"]
        mode = "review" if group == "reviews" else ("positive" if case["current"] else "test")
        inputs = {"history": obs, "request": data["request"], "fragment": data["bundle"],
                  "mode": mode.encode()}
        if mode == "review":
            inputs["token"] = data["review"]
        for field, value in inputs.items():
            (root / f"{label}.{field}").write_bytes(value)
        jobs.append((label, name, mode, case, data))
    return jobs


def get(root, label):
    status = (root / (label + ".status")).read_bytes()
    target = root / (label + ".bin")
    need(status in (b"accepted", b"refused") and target.is_file() == (status == b"accepted"),
         label, "Check whether this exact output completed and remove ambiguous results.")
    return target.read_bytes() if status == b"accepted" else None


def persist(root, label, payload):
    """A fixed synthetic grant exercises the same one-byte record profile as Exchange.send."""
    recipient = run_path(str(HERE / "recipient.py"))
    observer = run_path(str(HERE / "observe.py"))
    path = root / (label + ".db")
    owner = [1, 2, 3, 4, 5]
    writer = [1, 6, 7]
    recipient["initialize"](path, [owner])
    call = recipient["call"]
    ack = call(path, dict(op="assign", tick=1, expires=4, key=owner, writer=writer))
    need(ack == {"reply": "assigned"}, label, "Inspect fixture ownership.")
    proposal = dict(op="submit", key=owner, tick=2, data=payload.hex(), width=1, writer=writer)
    if len(payload) > recipient["MAX_BYTES"]:
        try:
            call(path, proposal)
        except ValueError as exc:
            need("data: NYE-A2-02" in str(exc), label, "Check the transport size guard.")
        else:
            need(False, label, "Reject oversized payloads at the client boundary.")
        verdict = "transport-limit"
    else:
        answer = call(path, proposal)
        if len(payload) <= 4096:
            receipt = dict(key=owner, writer=writer, tick=2, width=1, count=len(payload),
                           data=payload.hex())
            retry = call(path, dict(proposal, tick=3))
            altered = call(path, dict(proposal, tick=3, data="00"))
            need(answer == {"reply": "stored", "receipt": receipt}
                 and retry == {"reply": "known", "receipt": receipt}
                 and altered == {"reply": "conflict"}, label,
                 "Compare the exact answer, retry and mismatched submission.")
            verdict = "stored"
        else:
            need(answer == {"reply": "malformed"}, label, "Check the record count limit.")
            verdict = "record-limit"
    header, body, effect, *records = observer["grab"](path)
    need(header[:5] == owner, label, "Restore the job's exact owner.")
    if verdict == "stored":
        need(body == [1, *payload] and effect == [*owner, *writer, 2, len(payload), *body]
             and records == [[i, x] for i, x in enumerate(payload)], label,
             "Reconstruct every payload byte and indexed record from committed data.")
    else:
        need(not body and not effect and not records, label, "Leave no effect on refusal.")
    return verdict


def reconcile(root, jobs):
    summary = {"stored": 0, "record-limit": 0, "transport-limit": 0,
               "detached_only": 0, "current": 0, "invalid": 0, "reissued": 0, "controls": 0}
    receipts = {}
    for label, name, mode, case, data in jobs:
        def match(field, expected):
            k = label + ("." + field if field else "")
            actual = get(root, k)
            need(actual == expected, f"{k}/{name}",
                 "Compare the original request, history, permission, fragment and result.")
            receipts[k] = None if actual is None else digest(actual)

        out = data["output"]
        if mode == "review":
            for field in ("new-request", "new-bundle", "snapshot", "plan"):
                match(field, data[field])
            match("", out)
            match("changed", None)
            summary["controls"] += 1
            summary["reissued"] += 1
            continue
        match("detached", out if case["local"] else None)
        match("", out if case["current"] else None)
        if mode == "positive":
            match("selected", out)
            for field in POLICY:
                match(field, None)
            summary["controls"] += len(POLICY)
            payload = data["request"] + data["bundle"] + out
            match("stored", payload if len(payload) <= 4096 else None)
            summary[persist(root, label, payload)] += 1
            summary["current"] += 1
        else:
            summary["detached_only" if case["local"] else "invalid"] += 1
    need(summary == {"stored": 8, "record-limit": 1, "transport-limit": 1,
                     "detached_only": 4, "current": 10, "invalid": 27,
                     "reissued": 5, "controls": 65}, "fixtures",
         "Investigate any missing, moved or unexpectedly successful cases.")
    pin = digest(json.dumps(receipts, sort_keys=True).encode())
    need(pin == MANIFEST["comparisons"], "fixture manifest",
         "Recheck the exact order, statuses and output bytes.")
    return dict(summary, comparisons=len(receipts), observations=pin)


def audit(name, log):
    expected = MANIFEST["clients"][name]["declarations"]
    records = {}
    for symbol, message in re.findall(r"^'([^']+)' (.+)$", log, re.M):
        need(symbol not in records, symbol, "Disambiguate duplicate audit results.")
        if message == "does not depend on any axioms":
            records[symbol] = []
        else:
            match = re.fullmatch(r"depends on axioms: \[([\w., ]+)\]", message)
            need(match, symbol, "Recheck this declaration on the exact Lean release.")
            records[symbol] = sorted(match[1].split(", "))
        need(set(records[symbol]) <= {"propext", "Quot.sound", "Classical.choice"},
             symbol, "Remove placeholder proofs and unsupported assumptions.")
    need(records == expected, name, "Inspect missing roots, changed assumptions and extra exports.")
    return records


def challenge(root):
    need(json.loads((root / "out.key").read_bytes()) == [1, 0, 17], "out.key",
         "Check the version, generation and slot of the new question.")
    expected = MANIFEST["checked_by_separate_reader"]
    for key, pin in expected.items():
        value = get(root, key)
        need(value is not None and digest(value) == pin, key,
             "Recheck the exact bytes against the separate receiver.")
    for form in ("literal", "application"):
        need(get(root, form + ".reference") == get(root, form + ".received")
             and get(root, form + ".swapped") is None and get(root, form + ".wrong") is None,
             form, "Hold the other history and changed endpoint.")
    need(get(root, "literal.received") != get(root, "application.received"), "proof identity",
         "Retain the proof term as well as its normal value.")
    return expected


def read_one(root, invoke, history, request, proof, permit, result):
    """The caller supplies the authority independently. Never choose a key from the proposal."""
    need(all(type(k) is int and k >= 0 for k in permit) and len(permit) == 3, "permit",
         "Supply three nonnegative integers from the receiving policy.")
    for name, path in (("history", history), ("request", request), ("fragment", proof)):
        (root / name).write_bytes(path.read_bytes())
    invoke(root, "--run", "FileClient.lean", "receive", *map(str, permit))
    value = get(root, "result")
    need(value is not None, "current proof",
         "Confirm the issuer history, version, generation, key and complete request and fragment.")
    # Link a complete private file into place. An existing result always wins.
    with TemporaryDirectory(dir=result.parent) as scratch:
        staged = Path(scratch) / "answer"
        fd = os.open(staged, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
        need(staged.read_bytes() == value, result, "Check the private staging file before accepting a result.")
        os.link(staged, result)
        need(result.read_bytes() == value, result, "Keep the transfer pending and check storage.")
    return {"bytes": len(value), "sha256": digest(value)}


def reproduce(root, raw, invoke):
    jobs = stage(root, fixtures(raw))
    invoke(root, "--run", "FileClient.lean", "fixtures", str(len(jobs)))
    return {"inbound": reconcile(root, jobs), "outbound": challenge(root)}

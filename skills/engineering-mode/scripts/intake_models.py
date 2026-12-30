"""Inspect isolated native models without adding their dependencies to ordinary search paths."""

import re

from engine_io import key, sha
from intake_records import (COINDUCTIVE, NATIVE, NAME, PREFIX, SOURCE_NOTICES, check, client_text,
                            import_lines, names, native_text, order, table, validate_notices, validate_proofs)
from lean_environment import LOCK_SHA256
from proof_optional import dependencies, digest

MODELS = {"relax": ("IntakeRelax", "C11", {"aeneas"}, {"Wrap", "Infinity"}),
          "neural": ("IntakeNeural", "C73", {"floatlib", "torchlean", "leancert"}, {"Coverage", "Discount"})}
ROOTS = {"relax": "NyeStack.Intake.Relaxation.rustRelaxRefines", "neural": "NyeStack.Intake.neuralBellman"}


def validate(data, kind):
    focus, question, owners, rejects = MODELS[kind]
    site = "model-" + kind
    check(type(data) is dict and data.keys() == set(
        "schema name lock focus question providers modules proofs rejections extraction claim limit".split())
        and data["schema"] == "nyestack.lean-model/1" and data["lock"] == LOCK_SHA256
        and data["name"] == kind and data["focus"] == focus and data["question"] == question
        and data["providers"].keys() == owners and data["rejections"].keys() == rejects
        and ROOTS[kind] in data["proofs"] and all(names(row) and row for row in data["proofs"].values())
        and (digest(data["extraction"]) if kind == "relax" else data["extraction"] is None)
        and all(type(data[k]) is str and data[k].strip() for k in ("claim", "limit")), site,
        "Restore the receiving question, scope, suppliers, proof references, controls and extraction boundary.")
    for name, src in data["providers"].items():
        check(src.keys() == set("repo rev license license_sha256 manifest toolchain mathlib notices".split())
              and src["license"] == ("MIT" if name in {"torchlean", "floatlib"} else "Apache-2.0")
              and re.fullmatch(r"[-\w.]+/[-\w.]+", src["repo"])
              and re.fullmatch(r"leanprover/lean4:v[0-9]+\.[0-9]+\.[0-9]+", src["toolchain"])
              and all(re.fullmatch("[0-9a-f]{40}", src[v]) for v in ("rev", "mathlib"))
              and set(src["notices"]) <= {"CITATION.cff", "NOTICE", "NOTICE.md"}
              and all(digest(d) for d in (src["manifest"], src["license_sha256"], *src["notices"].values())),
              name, "Restore the original compiler, manifest, source commit, license and notice pins.")
    graph, modules = {}, data["modules"]
    external = NATIVE | {"Aesop"}
    for m, row in modules.items():
        check(NAME.fullmatch(m) and m.split(".")[0] not in external and type(row) is list and len(row) == 3
              and (row[0] in owners or row[0] == "local" or
                   (kind == "relax" and m == "Relax" and row[0] == "extracted"))
              and digest(row[1]) and type(row[2]) is list and all(
                  NAME.fullmatch(n) and (n in modules or n.split(".")[0] in external) for n in row[2]),
              m, "Pin the original file and every ordered import in this isolated profile.")
        graph[m] = list(dict.fromkeys(n for n in row[2] if n in modules))
    order(graph)
    check(focus in modules and modules[focus][0] == "local"
          and (kind != "relax" or modules.get("Relax", [None])[0] == "extracted")
          and owners <= {row[0] for row in modules.values()} and dependencies(graph, focus) == modules.keys(),
          focus, "Reach all sources from the actual receiver. Restore the generated model where required.")
    for label, source in data["rejections"].items():
        check(import_lines(source.encode()) == [focus], label, "Challenge the exact model application.")
    return graph


def local(lib, data, name):
    owner, pin, imports = data["modules"][name]
    check(owner == "local", name, "Use only the installed, reviewed receiving sources.")
    if name.startswith("Intake"):
        base = "model-" + data["name"] if name == data["focus"] else name
        return client_text(name, dict(sha256=pin, imports=imports), lib.asset(PREFIX + base + ".md"))
    raw = native_text(lib, name, lib.table("advanced-clients.json")["modules"])
    check(sha(raw) == pin and import_lines(raw) == imports, name, "Rebuild from the exact native dependency.")
    return raw


def policy(lib, kind):
    data = table(lib, "model-" + kind)
    graph = validate(data, kind)
    validate_notices(lib, data["providers"])
    shared = table(lib, "sources")
    clients = table(lib, "clients")
    for name, row in data["modules"].items():
        if row[0] == "local":
            local(lib, data, name)
            if name in clients:
                check(row[1:] == [clients[name]["sha256"], clients[name]["imports"]], name,
                      "Use one exact revision of the existing receiving module.")
        if name in shared["modules"]:
            check(row == shared["modules"][name], name,
                  "Reconcile both copies of the shared provider before replay.")
    for name in data["providers"].keys() & shared["providers"].keys():
        check(all(data["providers"][name][field] == shared["providers"][name][field]
                  for field in ("repo", "rev", "manifest", "license_sha256")), name,
              "Use one provider revision in both builds.")
    return data, graph


def verify(data, result):
    """Recheck value references against the observer, separately from the compile and source inventory."""
    m, where = data["focus"], "model-" + data["name"] + "-receipt.json"
    check(result.keys() == set("inputs objects fresh receiver rejections".split()) and result["inputs"] == key(data)
          and digest(result["objects"]) and result["fresh"] == sha(f"replaying {m} with --fresh\n".encode()),
          where, "Replay the receiver and imported constants in a fresh kernel under these exact pins.")
    exports, _, refs, _ = validate_proofs({m}, {m: result["receiver"]}, {m: data["modules"][m][1]})
    for root, requested in data["proofs"].items():
        check(exports.get(root, {}).get("kind") == "theorem", root, "Export this receiving theorem.")
        missing = set(requested) - dependencies(refs, root)
        check(not missing, root, f"Restore proof term references {sorted(missing)} and replay the application.")
    check(result["rejections"].keys() == data["rejections"].keys(), where, "Retain every rejection.")
    for label, value in result["rejections"].items():
        source = data["rejections"][label]
        check(value.keys() == {"source", "diagnostic", "location"} and digest(value["diagnostic"])
              and value["source"] == sha(source.encode()) and
              value["location"].startswith(f"Reject{label}.lean:{len(source.rstrip().splitlines())}:"),
              label, "Reject this variant by type mismatch on the final application.")
    return key(result)


def lookup(lib, kind, include=False):
    data, _ = policy(lib, kind)
    check(PREFIX + "model-" + kind + "-receipt.json" in lib.resources, kind,
          "No approved replay in this installation. Keep this model isolated pending a reviewed receipt.")
    record = table(lib, "model-" + kind + "-receipt")
    stamp = verify(data, record)
    receiver = record["receiver"]
    rows = {n: dict(**receiver["exports"][n], requires=links, references=receiver["proofs"][n])
            for n, links in data["proofs"].items()}
    result = dict(model=kind, question=data["question"], module=data["focus"], claim=data["claim"],
                  notices=[SOURCE_NOTICES, COINDUCTIVE] if kind == "relax" else [SOURCE_NOTICES],
                  limit=data["limit"], lock=data["lock"], inputs=record["inputs"], receipt=stamp,
                  source_modules=len(data["modules"]), providers=data["providers"], proofs=rows,
                  extraction=data["extraction"], rejections=record["rejections"], objects=record["objects"],
                  status="separate receiving profile", policy=PREFIX + "model-" + kind + ".json")
    if include:
        result["source"] = local(lib, data, data["focus"]).decode()
    return result

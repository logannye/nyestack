"""Join public Lean source choices to exact, separately checked client routes."""

from copy import deepcopy

from engine_io import key as digest
import intake_models
from intake_records import check
import lean_environment


TABLE = "intake/opportunities.json"
# Canonical section pins preserve the reviewed population, including sources outside the replay.
SECTIONS = {
    "versions": "e71dd2bfc1939052b91e1852dbfb20807fb4da4e5d873af81ee13972b350cd95",
    "methods": "987c518e4aed5fdbb27fe6416e92b8a87ddc248df60fd1f224f58fb1e332544d",
    "pilots": "f90ba6f5cbf1d0c2e9ef68c73954d77402eb00d3d6a2469dd46626e7d9bf8e0c",
    "opportunities": "17089a6a24aaddb01d2d0c59ee20c8965c371ce66f6c81fb35c0d8e4573d9160",
}
GROUPS = ("pilots", "opportunities")
NOTICE = ("Discovery only. Source and question links are leads. Check dependencies on each scoped route. "
          "Original targets retain their own status. Inspect each separate profile. No release or reuse decision.")


def check_versions(versions, index):
    lock = lean_environment.POLICY
    shared = lock["optional"]["mathlib"]
    mathlib = versions["mathlib"]
    check(not lock["external"] and mathlib["lean"] == lock["version"]
          and mathlib["commit"] == mathlib["mathlib"] == shared["commit"]
          and "https://github.com/" + mathlib["repo"] == shared["repo"],
          TABLE + "/versions/mathlib", "Restore the optional shared revision and leave the core unchanged.")
    providers = index.policy["providers"]
    linked = {v["provider"]: code for code, v in versions.items() if "provider" in v}
    check(linked.keys() == providers.keys(), TABLE + "/versions",
          "Reconcile each selected provider and each reference with sources.json. Keep separate models isolated.")
    for name, code in linked.items():
        row, spec = versions[code], providers[name]
        check(row["commit"] == spec["rev"] and all(row[k] == spec[k] for k in ("repo", "lean", "mathlib", "license"))
              and bool(spec["roots"]) == (row["role"] == "slice"), TABLE + "/versions/" + code,
              "Restore the exact upstream pin, license and import disposition from sources.json.")


def check_model(lib, row, versions, site):
    """Compare isolated input policies only. A separate profile owns each model replay."""
    model, _ = intake_models.policy(lib, row["profile"])
    check(model["focus"] == row["model"] and [model["question"]] == row["questions"]
          and row["model_target"] in model["proofs"] and model["providers"].keys() == set(row["sources"]),
          site, "Restore the separate model, receiver, target and supplier list.")
    for name, spec in model["providers"].items():
        version = versions[name]
        check(version["commit"] == spec["rev"] and spec["toolchain"] == "leanprover/lean4:v" + version["lean"]
              and all(version[k] == spec[k] for k in ("repo", "mathlib", "license"))
              and spec["notices"].keys() <= set(version["files"]), TABLE + "/versions/" + name,
              "Reconcile the source pin and notices with the isolated model policy.")


def migrations(lib, versions, index):
    """Reconstruct original inputs from reviewed source hashes, before applying any port."""
    source = "intake/migrations.json"
    rows = lib.table(source)
    check(digest(rows) == "98d54fd0e7225e7c1320430bffb2d7752f39ed1fffbf709d6a983a845f7c0808",
          source, "Review changed upstream observations separately from receiving results.")
    fields = "repo rev manifest lean mathlib notices license_sha256".split()
    for label, record in rows.items():
        origin = lib.table("intake/model-neural.json") if label == "neural" else index.policy
        projects = {}
        for name in record["sources"]:
            owner = versions[name].get("provider", name)
            spec = origin["providers"][owner]
            upstream = dict(spec, lean=versions[name]["lean"])
            # The separate native replay also pins CITATION.cff for TorchLean.
            if owner == "torchlean":
                upstream["notices"] = {}
            projects[owner] = {k: upstream[k] for k in fields}
        raw = {m: row[:2] for m, row in origin["modules"].items() if row[0] in projects}
        inputs = dict(compiler=record["compiler"], digest=record["distribution"],
                      mathlib=record["mathlib"], projects=projects, modules=raw)
        check(len(raw) == record["modules"] and set(record["roots"]) <= raw.keys()
              and digest(inputs) == record["inputs"], source + "/" + label,
              "Restore original bytes, manifest and release pins. Replay the changed source before porting.")
    return rows


def validate(lib, index):
    """Validate against the same Library and intake_records.Index used for the public lookup."""
    data = lib.table(TABLE)
    check(type(data) is dict and data.keys() == SECTIONS.keys() | {"lock", "receipt", "routes_sha256"},
          TABLE, "Restore the complete opportunity table without additional fields.")
    check(data["lock"] == lean_environment.LOCK_SHA256, TABLE + "/lock",
          "Recheck all affected consumers against the approved Lean environment.")
    check(index.release == lib.release and data["receipt"] == index.receipt, TABLE + "/receipt",
          "Review client changes and rebind the portable receipt from the same installation.")
    for name, pin in SECTIONS.items():
        check(digest(data[name]) == pin, TABLE + "/" + name,
              "Reconcile the original IDs, source pins, limitations and holds before updating this section pin.")
    check_versions(data["versions"], index)
    model = lib.table("research-questions.json")["questions"].get("P25")
    check(model and model["scope"] == "Scientific model" and "P25" not in index.questions,
          TABLE + "/pilots/oscillator-completeness", "Keep P25 outside the theory index and link via M50.")
    selected = set(data["methods"])
    for group in GROUPS:
        for name, row in data[group].items():
            site = f"{TABLE}/{group}/{name}"
            check(set(row["questions"]) <= index.questions.keys() and set(row["sources"]) <= data["versions"].keys(),
                  site, "Use original theory IDs and exact version keys for related leads.")
            check(row["state"] != "scoped" or row["routes"], site,
                  "Attach a checked receiving route or retain the unmet target as a follow-up.")
            if "model" in row:
                check(row["state"] in {"separate-profile", "separate-review"} and row["model"] not in index.clients
                      and row["model_target"] not in index.terms, site,
                      "Keep isolated external models separate from the joint client profile.")
                check_model(lib, row, data["versions"], site)
                if row["state"] == "separate-profile":
                    intake_models.lookup(lib, row["profile"])
            for label in row["routes"]:
                check(label in index.routes and set(row["questions"]).intersection(index.routes[label]["questions"]),
                      site + "/" + label, "Restore a related receiving route with its own question ID.")
                selected.add(label)
    check(selected <= index.routes.keys(), TABLE + "/methods", "Restore the named transfer methods in routes.json.")
    routes = {label: index.routes[label] for label in selected}
    check(digest(routes) == data["routes_sha256"], TABLE + "/routes_sha256",
          "Reconcile changed claims, limits, proof alternatives, dependencies and controls with their receivers.")
    proofs = {}
    for label, route in routes.items():
        for name in [*route["proofs"], *route["challenges"]]:
            check(name in index.terms and index.exports.get(name, {}).get("kind") == "theorem"
                  and index.origins.get(name) in index.clients, TABLE + "/" + label,
                  "Restore each named theorem and control in the checked client profile.")
        proofs[label] = sorted(route["proofs"])
    return dict(data, proofs=proofs, originals=migrations(lib, data["versions"], index))


def source(versions, name):
    row = versions[name]
    root = f"https://github.com/{row['repo']}/blob/{row['commit']}/"
    result = deepcopy(row)
    result["urls"] = [root + path for path in result.pop("files")]
    related = sorted(k for k, other in versions.items() if k != name and other["repo"] == row["repo"])
    if related:
        result["other_versions"] = related
    return result


def query(data, key=None):
    """Summarize the validated inventory or expand an exact topic, version, model, route or question."""
    result = dict(notice=NOTICE, lock=data["lock"], receipt=data["receipt"])
    versions = data["versions"]
    if key is None:
        for group in GROUPS:
            result[group] = {name: row["state"] for name, row in data[group].items()}
        result["versions"] = {name: row["role"] for name, row in versions.items()}
        result["methods"] = list(data["methods"])
        return result
    check(type(key) is str and key, "opportunity", "Use an exact nonempty lookup key.")
    sources = {key} if key in versions else set()
    labels = {key} if key in data["methods"] else set()
    for group in GROUPS:
        result[group] = {}
        for name, row in data[group].items():
            aliases = (name, row.get("model"), row.get("model_question"), row.get("profile"), row.get("model_target"))
            if key in aliases or key in row["questions"] or key in row["sources"] or key in row["routes"]:
                result[group][name] = deepcopy(row)
                sources.update(row["sources"])
                labels.update(row["routes"])
    check(sources or labels, "opportunity", "Choose an exact ID from the opportunity inventory.")
    result["versions"] = {name: source(versions, name) for name in sorted(sources)}
    result["originals"] = {k: deepcopy(v) for k, v in data["originals"].items() if sources.intersection(v["sources"])}
    result["proofs"] = {label: list(data["proofs"][label]) for label in sorted(labels)}
    return result

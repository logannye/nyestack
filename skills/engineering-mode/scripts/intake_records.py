"""Join immutable Lean declarations, their proof dependencies and receiving obligations."""

import re
from collections import defaultdict
from graphlib import TopologicalSorter

import formal
import intake_probe
import lean_environment
import proof_optional
import proof_shapes
from engine_io import MIB, encode, key, sha
from proof_catalog import REF, identifier
from proof_explore import validate

PREFIX = REF + "intake/"
SOURCE_NOTICES = PREFIX + "source-notices.md"
COINDUCTIVE = PREFIX + "Coinductive-BSD-3-Clause.txt"
SCHEMA = "nyestack.intake/1"
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)*")
NATIVE = {"Std", "Lean", "Init", "Mathlib", "Batteries"}
NO_MATHLIB = {"hexarith", "hexbasic", "hexmodarith", "hexmvpoly", "hexpoly"}
SCOPE = "Source and proof leads only. Check the exact project application and authorization separately."


def check(ok, location, fix):
    if not ok:
        raise ValueError(f"{location}: NYE-INTAKE-01 lookup held. {fix} Rerun intake.py check.")


def names(seq):
    return type(seq) is list and all(type(v) is str and v for v in seq) and len(seq) == len(set(seq))


def compact(term):
    """Use a local table for repeated application trees. Negative integers refer to earlier lists."""
    if not isinstance(term, list) or len(encode(term)) <= 16384:
        return term
    nodes, refs = [], {}

    def intern(value):
        if type(value) is not list:
            return value
        node = tuple(map(intern, value))
        if node not in refs:
            nodes.append(list(node))
            refs[node] = -len(nodes)
        return refs[node]

    intern(term)
    return {"nodes": nodes}


def expand(term, site, budget):
    if type(term) is not dict:
        return term
    check(set(term) == {"nodes"} and type(term["nodes"]) is list and term["nodes"], site,
          "Use the ordered node table from the checked telescope.")
    table, sizes = [], []
    for i, row in enumerate(term["nodes"]):
        here = f"{site}/nodes/{i}"
        check(type(row) is list and 0 < len(row) <= 2048, here, "Restore a nonempty subterm.")
        node, size = [], len(row) + 1
        for item in row:
            check(type(item) in (str, int), here, "Use only constants, argument positions or references.")
            if type(item) is int and item < 0:
                j = -item - 1
                check(j < i, here, "Reference a strictly earlier node.")
                node.append(table[j])
                size += sizes[j]
            else:
                node.append(item)
                size += len(encode(item))
        check(size <= min(MIB, budget), here, "Reduce the expanded telescope or split the source.")
        table.append(node)
        sizes.append(size)
    return table[-1]


def table(lib, name):
    rows = lib.table("intake/" + name + ".json")
    if name != "terms":
        return rows
    result, budget = {}, 8 * MIB
    for n, sig in rows.items():
        site = "terms.json/" + n
        term = expand(sig["term"], site, budget)
        check(compact(term) == sig["term"], site, "Restore the canonical telescope from replay.")
        result[n] = dict(sig, term=term)
        budget -= len(encode(result[n]))
        check(budget >= 0, site, "Split the checked term profile.")
    return result


def validate_sources(policy):
    check(set(policy) == {"schema", "providers", "modules", "ports"}
          and policy["schema"] == "nyestack.lean-sources/2", "sources.json", "Use the pinned intake schema.")
    providers, modules, ports = (policy[k] for k in ("providers", "modules", "ports"))
    check(providers and modules and ports.keys() <= modules.keys(), "sources.json",
          "Register all ports against their original module.")
    required = set()
    for owner, spec in providers.items():
        check(re.fullmatch("[a-z]+", owner) and re.fullmatch(r"[-\w.]+/[-\w.]+", spec["repo"])
              and set(spec) == set("repo rev license lean mathlib license_sha256 manifest roots references notices".split())
              and re.fullmatch("[a-f0-9]{40}", spec["rev"])
              and (spec["mathlib"] is None if owner in NO_MATHLIB else
                   type(spec["mathlib"]) is str and re.fullmatch("[a-f0-9]{40}", spec["mathlib"]))
              and re.fullmatch(r"\d+\.\d+\.\d+(-rc\d+)?", spec["lean"]) and spec["license"] == "Apache-2.0"
              and names(spec["roots"]) and (spec["references"] or spec["roots"])
              and all(NAME.fullmatch(m) for m in spec["references"])
              and set(spec["notices"]) == ({"NOTICE", "NOTICE.extra.yml"} if owner == "pool" else set())
              and all(proof_optional.digest(h) for h in
                      (spec["license_sha256"], spec["manifest"], *spec["references"].values(), *spec["notices"].values())),
              owner, "Pin upstream code, license, notices, manifest, release and imported or inspected targets.")
        for m in spec["roots"]:
            check(m in modules and modules[m][0] == owner, m, "Connect each supplier root to its own pinned source.")
            required.add(m)
    for m, row in modules.items():
        check(NAME.fullmatch(m) and m.split(".")[0] not in NATIVE and type(row) is list
              and len(row) == 3 + int(m in ports) and row[0] in providers
              and proof_optional.digest(row[1]) and type(row[2]) is list
              and all(type(n) is str and NAME.fullmatch(n) for n in row[2]), m,
              "Use one owner, source digest and ordered imports. Preserve repeated public and private imports.")
        for dep in row[2]:
            if dep.split(".")[0] in NATIVE:
                continue
            check(dep in modules, f"{m}/{dep}", "Include the full source closure.")
            upstream = modules[dep][0]
            check(upstream == row[0] or dep in providers[upstream]["roots"], f"{m}/{dep}",
                  "Register each cross-package dependency as an explicit supplier root.")
        if m in ports:
            check(proof_optional.digest(row[3]) and row[3] != row[1] and type(ports[m]) is list and ports[m],
                  m, "Record the original and changed hashes and reviewed edits.")
            last = 0
            for edit in ports[m]:
                check(type(edit) is list and len(edit) == 3 and type(edit[0]) is int and edit[0] > last
                      and edit[1] != edit[2] and all(type(lines) is list and lines and
                      all(type(s) is str and "\n" not in s and "\r" not in s for s in lines) for lines in edit[1:]),
                      m, "Record disjoint, ordered source ranges with the original and replacement lines.")
                last = edit[0] + len(edit[1]) - 1
    graph = {m: [n for n in v[2] if n in modules] for m, v in modules.items()}
    order(graph)
    reached = {n for m in required for n in proof_optional.dependencies(graph, m)}
    check(reached == modules.keys(), "sources.json", "Remove unreachable supplier modules.")


def migrate(raw, module, edits):
    """Apply exact hunks to the pinned originals. Offsets always refer to original lines."""
    if not edits:
        return raw
    lines = raw.decode().split("\n")
    for line, before, after in reversed(edits):
        start = line - 1
        check(lines[start:start + len(before)] == before, f"{module}:{line}",
              "Restore the original lines before applying this port.")
        lines[start:start + len(before)] = after
    return "\n".join(lines).encode()


def native_text(lib, name, advanced):
    if name in advanced:
        resource = REF + "advanced-" + name.lower() + ".md"
        return proof_optional.unpack(lib.asset(resource), advanced[name], name)
    path = REF + name + ".lean"
    check(path in lib.modules, path, "Restore this existing native proof and its audited contract.")
    return lib.source(path)


def order(graph):
    try:
        return tuple(TopologicalSorter(graph).static_order())
    except ValueError as problem:
        check(False, str(problem), "Break the import cycle and check all downstream clients.")


def project(report):
    """Separate portable observations from the platform-specific object inventory and transcripts."""
    check(report["schema"] == "nyestack.lean-replay/1", "report", "Use the current complete replay.")
    terms, leads = {}, {}
    for q, row in sorted(report["index"].items()):
        sig = row["signature"]
        name = sig["name"]
        check(terms.setdefault(name, sig) == sig, name, "Reconcile the elaborated statement across questions.")
        leads[q] = dict(name=name, axioms=row["axioms"])
    for name, sig in report["signatures"].items():
        check(name not in terms, name, "Keep recipient names distinct from existing symbols.")
        terms[name] = sig
    modules = report["modules"]
    receipts = dict(schema=SCHEMA, profile=report["profile"], clients=report["clients"], catalog=report["catalog"],
                    lock=report["objects"]["lock"], imports=report["imports"],
                    modules=modules, leads=leads, signatures=key(terms),
                    rejections=report["rejections"])
    return {"receipts": receipts, "terms": terms}


def compare(lib, report):
    projected = project(report)
    for name, value in projected.items():
        expected = table(lib, name)
        for k in sorted(value.keys() | expected.keys()):
            if expected.get(k) != value.get(k):
                where = f"{name}.json/{k}"
                if type(value.get(k)) is dict and type(expected.get(k)) is dict:
                    diff = sorted(x for x in value[k].keys() | expected[k].keys()
                                  if expected[k].get(x) != value[k].get(x))
                    where += "/" + diff[0]
                check(False, where, "Review changed terms, proofs and every affected receiver before updating pins.")
        check(value == expected, name, "Restore every reviewed declaration and control.")
    return key(projected)


def import_lines(raw):
    """Read the reviewed import header only, preserving order and import multiplicity."""
    text = raw.decode()
    clean = []
    depth = 0
    for line in text.splitlines():
        tokens, pos = [], 0
        while pos < len(line):
            if line.startswith("/-", pos):
                depth += 1
                tokens.append(" ")
                pos += 2
            elif depth and line.startswith("-/", pos):
                depth -= 1
                pos += 2
            elif not depth and line.startswith("--", pos):
                break
            else:
                if not depth:
                    tokens.append(line[pos])
                pos += 1
        part = "".join(tokens).strip()
        if not part or part in {"module", "prelude"}:
            continue
        if clean and clean[-1].endswith("import"):
            clean[-1] += " " + part
        elif re.match(r"^(?:(?:public|meta|private|protected)\s+)*import(?:\s|$)", part):
            clean.append(part)
        else:
            break
    return [line.split()[-1] for line in clean]


def client_text(name, row, data):
    check(NAME.fullmatch(name) and "." not in name and name.startswith("Intake") and
          set(row) == {"sha256", "imports"} and names(row["imports"]), name,
          "Choose one fresh local name and list every direct import once.")
    text = data.split(b"\x60\x60\x60")
    check(len(text) == 3 and text[1].startswith(b"lean\n") and text[1].endswith(b"\n"),
          name, "Restore one complete fenced Lean source.")
    raw = text[1][5:]
    check(sha(raw) == row["sha256"] and import_lines(raw) == row["imports"], name,
          "Review client code and register imports and source hash together.")
    return raw


def validate_notices(lib, providers):
    """Match each supplier to its exact license bytes, including any final blank line."""
    if "aeneas" in providers:
        check(sha(lib.asset(COINDUCTIVE)) == "50b53cdfa84b311a0637f81f984781be7fc57b6a7ea9dbcaba20272943e1ae91",
              COINDUCTIVE, "Restore the nested Aeneas/Data/Coinductive/LICENSE without a final newline.")
    licenses = {}
    if "statlib" in providers:
        licenses["statlib"] = sha(lib.asset(PREFIX + "Apache-2.0.txt"))
    for group, body in re.findall(rb"(?ms)^~~~text ([a-z ]+)\n(.*?)^~~~$", lib.asset(SOURCE_NOTICES)):
        digest = sha(body)
        for name in group.decode().split():
            check(name not in licenses and name != "statlib", SOURCE_NOTICES + "/" + name,
                  "Keep exactly one copy of each supplier's original license.")
            licenses[name] = digest
    for name, spec in providers.items():
        check(licenses.get(name) == spec["license_sha256"], SOURCE_NOTICES + "/" + name,
              "Restore the pinned license, provider label and exact line endings.")


def verify_files(lib, policy, clients):
    validate_sources(policy)
    validate_notices(lib, policy["providers"])
    files = {m: (spec[-1] if len(spec) == 4 else spec[1], spec[2]) for m, spec in policy["modules"].items()}
    expected = {PREFIX + m + ".md" for m in clients}
    check(expected == {p for p in lib.resources if p.startswith(PREFIX + "Intake") and p.endswith(".md")},
          "clients.json", "Register every receiving module, including the consumers.")
    advanced = proof_optional.profile(lib)["modules"]
    todo = list(clients)
    while todo:
        m = todo.pop()
        if m in files:
            continue
        check(NAME.fullmatch(m) and "." not in m and m not in proof_optional.RESERVED, m,
              "Use a pinned provider module or registered native module.")
        if m in clients:
            raw = client_text(m, clients[m], lib.asset(PREFIX + m + ".md"))
        else:
            raw = native_text(lib, m, advanced)
        deps = import_lines(raw)
        files[m] = (sha(raw), deps)
        todo.extend(n for n in deps if n.split(".")[0] not in NATIVE)
    joint = "".join(f"import {name}\n" for name in sorted(clients)).encode()
    files["Combined"] = (sha(joint), sorted(clients))
    imports = {m: list(dict.fromkeys(n for n in deps if n in files)) for m, (_, deps) in files.items()}
    order(imports)
    check(proof_optional.dependencies(imports, "Combined") == files.keys(), "Combined",
          "Connect every compiled module to an actual receiver or retain it only as a reference.")
    return {m: pin for m, (pin, _) in files.items()}, imports


def unique_join(acc, block, where):
    check(not acc.keys() & block.keys(), where, "Disambiguate duplicate declarations across the combined profile.")
    acc.update(block)


def validate_proofs(clients, modules, digests):
    exports, edges, values, origins = {}, {}, {}, {}
    for m, pin in digests.items():
        row = modules[m]
        expected = {"sha256", "kernel"} | ({"exports", "edges", "proofs"} if m in clients else set())
        check(row.keys() == expected and row["sha256"] == pin and
              row["kernel"] == sha(f"replaying {m}\n".encode()), m,
              "Rebuild all enabled imports and require the exact fresh kernel replay transcript.")
        if m not in clients:
            continue
        check(row["exports"] and row["exports"].keys() <= row["edges"].keys() == row["proofs"].keys(), m,
              "Bind each exported declaration and retain the complete local proof graph.")
        for n, spec in row["exports"].items():
            check(set(spec) == {"kind", "shape", "axioms"} and spec["kind"] != "axiom" and
                  proof_optional.digest(spec["shape"]) and names(spec["axioms"])
                  and set(spec["axioms"]) <= formal.CORE, n, "Restore the checked expression and allowed axioms.")
        for n, all_refs in row["edges"].items():
            used = row["proofs"][n]
            check(names(all_refs) and names(used) and set(used) <= set(all_refs), n,
                  "Bind both type and value dependencies and the separate proof term references.")
        unique_join(exports, row["exports"], m)
        unique_join(edges, row["edges"], m)
        unique_join(values, row["proofs"], m)
        origins.update(dict.fromkeys(row["edges"], m))
    return exports, edges, values, origins


def check_routes(routes, questions, terms, exports, proofs):
    check(type(routes) is dict and routes, "routes.json", "Register at least one tested receiving application.")
    linked = defaultdict(list)
    for label, row in routes.items():
        check(identifier(label) and set(row) == {"questions", "claim", "limit", "proofs", "challenges"}
              and all(type(row[k]) is str and row[k].strip() and row[k].isprintable()
                      for k in ("claim", "limit")) and names(row["questions"])
              and row["questions"] and set(row["questions"]) <= questions.keys(), label,
              "Supply the receiving statement, scope limit and linked original IDs.")
        for q in row["questions"]:
            linked[q].append(label)
        check(row["proofs"] and type(row["proofs"]) is dict and names(row["challenges"])
              and row["challenges"] and set(row["challenges"]).isdisjoint(row["proofs"]), label,
              "Separate the proof witnesses from the checked boundary examples.")
        roots = set(row["proofs"]) | set(row["challenges"])
        check(all(n in terms and n in exports and exports[n]["kind"] == "theorem" for n in roots), label,
              "Use only replayed theorems with complete telescopes.")
        check(len({exports[n]["shape"] for n in row["proofs"]}) == 1, label,
              "Keep only alternatives proving exactly the same elaborated statement.")
        for n, rule in row["proofs"].items():
            check(set(rule) == {"requires", "excludes"} and names(rule["requires"]) and rule["requires"]
                  and names(rule["excludes"]) and n not in rule["requires"], n,
                  "Supply the distinct joint premises for this proof and any excluded dependencies.")
            closure = proof_optional.dependencies(proofs, n)
            missing = set(rule["requires"]) - closure
            wrong = set(rule["excludes"]) & closure
            check(not missing and not wrong and set(rule["excludes"]) <= exports.keys(), n,
                  f"Restore the proof term references {sorted(missing)} and remove the forbidden uses {sorted(wrong)}.")
    return dict(linked)


class Index:
    def __init__(self, lib):
        self.release = lib.release
        registry = lib.table("research-questions.json")
        validate(lib, registry)
        self.questions = {q: row for q, row in registry["questions"].items()
                          if row["scope"] == "Theory or specification"}
        self.catalog = table(lib, "catalog")
        intake_probe.validate_catalog(self.catalog, self.questions)
        self.policy = table(lib, "sources")
        self.clients = table(lib, "clients")
        digests, imports = verify_files(lib, self.policy, self.clients)
        self.imports = imports
        self.digests = digests
        receipt = table(lib, "receipts")
        self.terms = table(lib, "terms")
        self.leads = receipt["leads"]
        rejects = table(lib, "rejections")
        check(receipt.keys() == set("schema profile clients catalog lock imports modules leads signatures rejections".split())
              and receipt["schema"] == SCHEMA and receipt["profile"] == key(self.policy)
              and receipt["catalog"] == key(self.catalog) and receipt["clients"] == key(self.clients) and receipt["lock"] == lean_environment.LOCK_SHA256
              and receipt["imports"] == imports and digests.keys() == receipt["modules"].keys()
              and self.questions.keys() == self.leads.keys() and receipt["signatures"] == key(self.terms)
              and set(rejects) == set("Activation Agreement Balance Branching Converse Damping Feasibility Hermite Identity "
                                      "Inclusion Independence Prior Recovery Reverse Risk Seed Sign Support Weight Zero".split())
              and receipt["rejections"].keys() == rejects.keys()
              and all(r["source"] == sha(rejects[n].encode()) and proof_optional.digest(r["diagnostic"])
                      and r["location"].startswith(f"Reject{n}.lean:{len(rejects[n].rstrip().splitlines())}:")
                      for n, r in receipt["rejections"].items()),
              "receipts.json", "Recompute all proof, source, signature and rejection records from a joint replay.")
        self.exports, self.edges, self.proofs, self.origins = validate_proofs(self.clients, receipt["modules"], digests)
        for q, row in self.leads.items():
            name = row["name"]
            spelling = self.catalog[q][1]
            check((name == spelling or name.endswith("." + spelling)) and names(row["axioms"])
                  and set(row["axioms"]) <= formal.CORE, q, "Recheck the qualified name and upstream axiom closure.")
        witnesses = {n for n, r in self.exports.items() if r["kind"] == "theorem" and
                     n.startswith(("NyeStack.", "IntakeTarget.")) and not re.search(r"\.eq_[0-9]+$", n)}
        check(self.terms.keys() == witnesses | {d["name"] for d in self.leads.values()}, "terms.json",
              "Retain the reviewed telescopes of every lead and every public client theorem.")
        for n, sig in self.terms.items():
            proof_shapes.validate(sig, n, "terms.json/" + n)
        self.routes = table(lib, "routes")
        self.linked = check_routes(self.routes, self.questions, self.terms, self.exports, self.proofs)
        self.rejections = sorted(rejects)
        self.receipt = key(receipt)

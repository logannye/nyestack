"""Resolve scoped proofs by full repository path in one immutable installation."""

from pathlib import PurePosixPath
import re

from engine_io import Inputs, MIB, decode, key, sha
from engine_read import INDEX, SKILLS, provider
from formal import import_order, registry

SCHEMA = "nyestack.proof-library/1"
REF = "skills/engineering-mode/references/"
TABLES = ("proof-foundations.json", "proof-discrete.json", "proof-transfer.json", "proof-systems.json",
          "proof-models.json", "proof-inference.json", "proof-arithmetic.json", "proof-science.json")
FIELDS = "topic guides direction goal claim requires observable rejection limit law application challenge related"
ROOTS = ("law", "application", "challenge")
MODES = ("construct", "transport", "equivalence", "bound", "obstruction", "guard")
SCOPE = "Named laws under their stated hypotheses. A project application and authority each need separate evidence."


def require(ok, location, repair):
    if not ok:
        raise ValueError(f"{location}: NYE-LIB-01 proof reuse held. {repair} Rerun proof_library.py describe.")


def fields(row, names, where):
    require(type(row) is dict and row.keys() == set(names.split()), where, f"Supply exactly {names}.")


def identifier(name):
    return type(name) is str and re.fullmatch("[a-z][a-z0-9-]{0,95}", name)


def labels(items):
    return (type(items) is list and 0 < len(items) <= 128 and all(map(identifier, items))
            and len(items) == len(set(items)))


def module_name(path):
    name = PurePosixPath(path).stem
    require(re.fullmatch("[A-Z][A-Za-z0-9_]*", name) and name not in ("ProofReview", "Lean", "Init", "Std"),
            path, "Use a simple unambiguous Lean module name.")
    return name


def references(row):
    return [row[k] for k in ROOTS] + row["related"]


def validate(row, where, modules, resources):
    fields(row, FIELDS, where)
    for field in ("topic", "goal", "claim", "observable", "rejection", "limit"):
        text = row[field]
        require(type(text) is str and text.isprintable() and text.strip() == text and 0 < len(text) <= 1024,
                where + "." + field, "State the precise decision and its boundary.")
    require(row["direction"] in MODES, where, "Choose a supported conclusion.")
    for field in ("guides", "requires"):
        require(labels(row[field]), where + "." + field, "List the distinct required names.")
    for guide in row["guides"]:
        require(f"skills/{guide}/SKILL.md" in resources, where, "Restore the owning guide.")
    require(type(row["related"]) is list and len(row["related"]) <= 64, where, "Bound the supporting roots.")
    seen = set()
    for i, ref in enumerate(references(row)):
        at = f"{where}.root[{i}]"
        fields(ref, "path theorem", at)
        path, name = ref["path"], ref["theorem"]
        require(type(path) is str and path in modules and type(name) is str and
                re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+", name),
                at, "Select an exact registered module and a qualified public declaration.")
        target = modules[path]["exports"].get(name)
        require(target and target["kind"] == "theorem" and target["axioms"] == [], at,
                "Supply a theorem with an empty recorded axiom set in this module.")
        require(name not in seen, at, "Separate the law, receiving application and counterexample.")
        seen.add(name)


class Library:
    def __init__(self):
        self.files = Inputs()
        self.status = provider(SKILLS)
        require(self.status["state"] == "available", INDEX, "Restore the complete pinned installation.")
        self.release = self.status["provider"]
        index = self.files.read(SKILLS / INDEX, 4 * MIB, INDEX, self.release)
        self.resources = decode(index, INDEX)["resources"]
        targets, _ = registry(self.asset, self.resources)
        self.modules = targets["modules"]
        self.copies = self.table("proof-sources.json")
        examples = {p for p in self.modules if p.startswith("examples/verification/")}
        require(self.copies.keys() == examples, "proof-sources.json",
                "Package every external example once with proof_pack.py.")
        for path in examples:
            copy = self.copies[path]
            fields(copy, "source sha256", path)
            require(type(copy["source"]) is str and sha(copy["source"].encode()) == copy["sha256"]
                    == self.resources.get(path), path, "Regenerate the package from the reviewed source.")
        self.entries = {}
        for name in TABLES:
            table = self.table(name)
            fields(table, "schema entries", name)
            require(table["schema"] == SCHEMA and type(table["entries"]) is dict and table["entries"],
                    name, "Choose a nonempty supported table.")
            for label, row in table["entries"].items():
                require(identifier(label) and label not in self.entries, name, "Use distinct stable identifiers.")
                validate(row, name + "/" + label, self.modules, self.resources)
                self.entries[label] = row

    def asset(self, path):
        parts = PurePosixPath(path).parts
        require(path in self.resources and parts[0] == "skills" and ".." not in parts,
                "asset", "Use a registered skill resource.")
        return self.files.read(SKILLS.joinpath(*parts[1:]), 2 * MIB, path, self.resources[path])

    def table(self, name):
        return decode(self.asset(REF + name), name)

    def source(self, path):
        require(path in self.modules, "module", "Choose a registered path including its directory.")
        if path in self.copies:
            return self.copies[path]["source"].encode()
        return self.asset(path)

    def select(self, names):
        require(names and len(names) == len(set(names)) and set(names) <= self.entries.keys(),
                "entries", "Select distinct installed entries.")
        return {name: self.entries[name] for name in names}

    def inventory(self, entries):
        """Check every advertised transitive import against its target and provider pin."""
        paths = {}
        ordered = {}
        sources = {}

        def fetch(path):
            if path not in sources:
                sources[path] = self.source(path)
            return sources[path]

        def add(name, path):
            require(name == module_name(path) and paths.setdefault(name, path) == path, path,
                    "Replay colliding module names separately or supply a checked renaming.")
            ordered[name] = fetch(path)

        pending = list(dict.fromkeys(ref["path"] for row in entries.values() for ref in references(row)))
        done = set()
        while pending:
            path = pending.pop()
            if path in done:
                continue
            done.add(path)
            imports = self.modules[path]["imports"]
            buffers = {}
            for name, ref in imports.items():
                child = ref["path"]
                require(child in self.modules and sha(fetch(child)) == ref["sha256"] and child != path,
                        path + "/" + name, "Restore the approved import closure.")
                buffers[name] = fetch(child)
                pending.append(child)
            for name in import_order(fetch(path), buffers, path):
                add(name, imports[name]["path"])
            add(module_name(path), path)
        require(len(ordered) <= 128 and sum(map(len, ordered.values())) <= 16 * MIB,
                "inputs", "Select a smaller independent set of proof obligations.")
        return ordered, paths

    def recheck(self):
        self.files.recheck()
        require(provider(SKILLS) == self.status, INDEX, "The provider changed. Start at a stable revision.")


def lookup(entries, *, query="", guide=None, direction=None, have=()):
    require(all(map(identifier, have)), "have", "Use declared premise identifiers.")
    words = query.casefold().split()
    found = {}
    for name, row in sorted(entries.items()):
        if guide and guide not in row["guides"] or direction and direction != row["direction"]:
            continue
        text = " ".join([name, *row["guides"], *row["requires"],
                         *(row[k] for k in ("topic", "goal", "claim", "observable", "limit", "rejection"))])
        if all(w in text.casefold() for w in words):
            found[name] = dict(row, missing=[v for v in row["requires"] if v not in have], entry=key(row))
    return found

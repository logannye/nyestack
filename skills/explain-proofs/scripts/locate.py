"""Locate Lean source passages without executing the project or inferring proof dependencies."""

import argparse
from collections import deque
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys


NAME = r"[^\W\d][\w'!?]*"
QUALIFIED = rf"{NAME}(?:\.{NAME})*"
IMPORT = re.compile(rf"^\s*(?:public\s+)?(?:meta\s+)?import\s+({QUALIFIED}(?:\s+{QUALIFIED})*)\s*$")
DECL = re.compile(
    r"^\s*(?:@\[[^\]]*\]\s*)*(?:(?:private|protected|noncomputable|unsafe|public|meta)\s+)*"
    rf"(theorem|lemma|def|abbrev|structure|class|inductive|axiom|opaque)\s+({QUALIFIED})"
)
TOKEN = re.compile(r"--|/-|-/|\"|\\.")
DEMO = {
    "Main.lean": b"import A\nimport Extra\ntheorem conclusion : True := step\n",
    "A.lean": b"/- import Ghost -/\ntheorem step : True := True.intro\n",
    "Extra.lean": b"def unused := 3\n",
    "Other.lean": b"theorem independent : True := True.intro\n",
}


def visible(text, path):
    """Blank ordinary strings and nested comments, keeping source line numbers."""
    depth = 0
    quoted = False
    for number, line in enumerate(text.split("\n"), 1):
        pieces = []
        start = 0
        for match in TOKEN.finditer(line):
            token = match.group()
            if depth:
                depth += (token == "/-") - (token == "-/")
            elif quoted:
                if token == '"':
                    quoted = False
            elif token in ('"', "--", "/-"):
                pieces.append(line[start:match.start()])
                if token == "--":
                    start = len(line)
                    break
                depth = int(token == "/-")
                quoted = not depth
            else:
                continue
            start = match.end()
        if not (depth or quoted):
            pieces.append(line[start:])
        yield number, " ".join(pieces)
    if depth or quoted:
        raise ValueError(f"{path}:{number}: unfinished comment or string in lexical scan. "
                         "Check the source and string syntax before retrying.")


def sources(root):
    if not root.is_dir() or root.is_symlink():
        raise ValueError(f"{root}: supply the actual directory containing the Lean modules")

    def fail(error):
        raise error

    for folder, dirs, files in os.walk(root, onerror=fail):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in dirs + sorted(files):
            path = Path(folder) / name
            if name.startswith("."):
                continue
            if path.is_symlink():
                raise ValueError(f"{path}: link encountered. Supply a regular source tree.")
            if name.endswith(".lean") and name not in dirs:
                if not path.is_file():
                    raise ValueError(f"{path}: supply a regular Lean file")
                yield path.relative_to(root).as_posix(), path.read_bytes()


def locate(inputs, entry, names, inventory):
    rows = {}
    wanted = set(names)
    hits = {name: {"declarations": [], "mentions": []} for name in names}
    for path, raw in sorted(inputs):
        module = path[:-5].replace("/", ".")
        if module in rows:
            raise ValueError(f"{path}: duplicate module {module}. Choose an unambiguous source root.")
        imports = []
        for number, line in visible(raw.decode("utf-8-sig"), path):
            if re.match(r"^\s*(?:(?:public|meta)\s+)*import\b", line):
                found = IMPORT.fullmatch(line)
                if not found:
                    raise ValueError(f"{path}:{number}: unsupported import. Check the header manually.")
                imports.extend(found[1].split())
                continue
            if not wanted:
                continue
            decl = DECL.match(line)
            if decl:
                name = decl[2].split(".")[-1]
                if name in wanted:
                    hits[name]["declarations"].append(dict(module=module, line=number, spelling=decl[2],
                                                           kind=decl[1]))
                line = line[decl.end():]
            for name in wanted.intersection(re.findall(NAME, line)):
                hits[name]["mentions"].append([module, number])
        rows[module] = dict(path=path, sha256=sha256(raw).hexdigest(), imports=imports)
    if entry not in rows:
        raise ValueError(f"{entry}: entry not found. Check the source root and dotted module name.")
    paths = {entry: [entry]}
    pending = deque([entry])
    unresolved = set()
    while pending:
        current = pending.popleft()
        for child in rows[current]["imports"]:
            if child not in rows:
                unresolved.add(child)
            elif child not in paths:
                paths[child] = paths[current] + [child]
                pending.append(child)
    for match in hits.values():
        for site in match["declarations"]:
            module = site["module"]
            site.update(path=rows[module]["path"], sha256=rows[module]["sha256"],
                        import_path=paths.get(module))
    manifest = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
    result = dict(scope="Lexical candidates and explicit imports only. No proof dependencies verified.",
                  entry=entry, manifest_sha256=sha256(manifest).hexdigest(), modules=len(rows),
                  reachable=len(paths), outside=sorted(rows.keys() - paths.keys()),
                  missing_or_external=sorted(unresolved), matches=hits)
    if inventory:
        result["inventory"] = rows
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, help="One directory of Lean source modules")
    parser.add_argument("--entry", help="Module at which to start following imports")
    parser.add_argument("--find", action="append", default=[], help="Simple final name to locate, repeatable")
    parser.add_argument("--inventory", action="store_true", help="Include every file hash and import list")
    parser.add_argument("--demo", action="store_true", help="Use the in-memory example")
    args = parser.parse_args()
    if len(sys.argv) == 1:
        args.demo = True
    if args.demo:
        if args.root or args.entry:
            parser.error("Use --demo alone or supply ROOT and --entry MODULE")
        inputs, entry, names = DEMO.items(), "Main", args.find or ["step", "unused"]
    else:
        if not args.root or not args.entry:
            parser.error("Supply ROOT and --entry MODULE, or use --demo")
        inputs, entry, names = sources(args.root), args.entry, args.find
    for name in names:
        if not re.fullmatch(NAME, name):
            parser.error(f"{name!r}: use a simple final name such as step")
    try:
        report = locate(inputs, entry, names, args.inventory)
        print(json.dumps(dict(demo=args.demo, **report), indent=2, ensure_ascii=False))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

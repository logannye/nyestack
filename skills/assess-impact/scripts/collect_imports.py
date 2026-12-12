"""Inventory static imports from two Git trees for a closed set of flat Python modules.

Require UTF-8 files at the repository root with simple absolute imports and no
external packages, dynamic loading, import hooks, path changes or generated code.
The controller must establish these assumptions. AST inspection cannot establish
them for arbitrary Python. All syntactic imports count, even in dead branches.
"""

import argparse
import ast
import json
import keyword
from pathlib import Path
import re
from runpy import run_path
import subprocess
import sys


MODULE = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,119}")
DYNAMIC = {"__import__", "__builtins__", "__loader__", "import_module", "exec", "eval", "compile"}
GATE = Path(__file__).resolve().parents[2] / "engineering-mode/scripts/verification_gate.py"


def module_path(name, where):
    if (not MODULE.fullmatch(name) or keyword.iskeyword(name)
            or name in sys.stdlib_module_names or name in {"__init__", "__main__"}):
        raise ValueError(f"{where}: {name!r} must name a flat local module without standard-library shadowing")
    return name + ".py"


def imports(source, path):
    # Treat the bytes as UTF-8 only. Never ask a candidate to select a codec.
    lines = source.removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n").replace(b"\r", b"\n").split(b"\n", 2)
    if any(re.match(rb"^[ \t\f]*#.*?coding[:=]", line) for line in lines[:2]):
        raise ValueError(f"{path}: remove the source encoding declaration and use plain UTF-8")
    for node in ast.walk(ast.parse(source.decode("utf-8-sig"), filename=path)):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            at = f"{path}:{node.lineno}"
            if isinstance(node, ast.ImportFrom):
                if node.level or any(alias.name == "*" for alias in node.names):
                    raise ValueError(f"{at}: use an explicit absolute import")
                yield module_path(node.module, at)
            else:
                for alias in node.names:
                    yield module_path(alias.name, at)
        elif ((isinstance(node, ast.Name) and node.id in DYNAMIC)
              or (isinstance(node, ast.Attribute) and node.attr in DYNAMIC)):
            raise ValueError(f"{path}:{node.lineno}: replace dynamic loading with static imports")


def collect_tree(git, repo, revision, roots, inputs):
    listing = git(repo, "ls-tree", "--full-tree", "-z", revision)
    files, shadows = {}, set()
    for item in listing.split(b"\0"):
        if not item:
            continue
        meta, raw = item.split(b"\t", 1)
        name = raw.decode("utf-8")
        mode, kind, oid = meta.decode("ascii").split()
        if name.endswith(".py") and mode in ("100644", "100755") and kind == "blob":
            files[name] = oid
        elif kind != "blob" or name.endswith((".so", ".pyd", ".pyc", ".py")) or mode == "120000":
            shadows.add(name.partition(".")[0])
    graph = {}
    remaining = 4 * 1024 * 1024
    for owner, entries in roots.items():
        pending, seen = set(entries), set()
        while pending:
            path = min(pending)
            pending.remove(path)
            if path in seen:
                continue
            seen.add(path)
            if path not in graph:
                if path not in files or path[:-3] in shadows:
                    raise ValueError(f"{revision}:{path}: restore a unique regular root module in this tree")
                if len(graph) >= 128:
                    raise ValueError("more than 128 reachable files per tree. Split the assignment")
                raw = git(repo, "cat-file", "blob", files[path], limit=min(remaining, 128 * 1024))
                remaining -= len(raw)
                graph[path] = set(imports(raw, path))
                if len(graph[path]) > 128:
                    raise ValueError(f"{path}: split the source closure into at most 128 files")
            pending.update(graph[path] - seen)
        inputs[owner].update(seen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    for name in ("base", "head", "candidate"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--entry", action="append", required=True, metavar="GUARANTEE=MODULE.py")
    args = parser.parse_args()
    gate = run_path(str(GATE))
    roots = {}
    if len(args.entry) > 64:
        raise ValueError("--entry: split assignments into at most 64 roots")
    for entry in args.entry:
        owner, _, path = entry.partition("=")
        gate["check_id"](owner, "--entry")
        if not path.endswith(".py"):
            raise ValueError("--entry: supply a guarantee and root file, for example quota=entry.py")
        roots.setdefault(owner, set()).add(module_path(path[:-3], "--entry"))
    gate["subject"](args.repo, args.base, args.head, args.candidate)
    inputs = {name: set() for name in roots}
    for revision in (args.base, args.candidate):
        collect_tree(gate["git"], args.repo, revision, roots, inputs)
    result = json.dumps({"base": args.base, "candidate": args.candidate,
                         "inputs": {k: sorted(v) for k, v in inputs.items()}}, sort_keys=True)
    if len(result) >= gate["LIMIT"]:
        raise ValueError("inventory exceeds 1 MiB. Split the guarantees")
    print(result)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, SyntaxError, OSError, RecursionError, subprocess.SubprocessError) as error:
        sys.exit(f"NYE-IMPORT-001: {error}. Resolve the unsupported input or supply a trusted "
                 "dependency inventory. Rerun collect_imports.py on both revisions.")

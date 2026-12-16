"""Report a pinned downstream Git change without importing, checking out or executing candidate files."""

import ast
from hashlib import sha1, sha256
import os
from pathlib import Path, PurePosixPath
import re
from runpy import run_path
import subprocess

HERE = Path(__file__).resolve().parent
S = run_path(str(HERE / "knowledge_store.py"))
need, sha = S["need"], S["sha"]
OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
WRITERS = {"open", "write", "write_text", "write_bytes", "replace", "rename", "unlink", "save",
           "savefig", "to_csv", "to_parquet", "dump", "publish", "post", "put", "execute", "commit",
           "run", "system", "Popen", "send", "push", "upload", "install", "remove", "move", "copy"}


def git(root, *args):
    env = {"PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "", "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"}
    result = subprocess.run(["git", "--no-replace-objects", "-C", root, *args], env=env,
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=15)
    need(result.returncode == 0, args[0], "use the complete local repository with both original revisions")
    return result.stdout


def path_name(name):
    S["short"](name, "Git path")
    path = PurePosixPath(name)
    need(path.parts and not path.is_absolute() and str(path) == name and ".." not in path.parts
         and "\\" not in name, name, "use a canonical, relative, printable Git path")
    return name


def manifest(root, rev):
    need(type(rev) is str and OID.fullmatch(rev) and git(root, "cat-file", "-t", rev) == b"commit\n",
         "revision", "pin the full commit ID")
    listing = git(root, "ls-tree", "-r", "-z", "-l", "--full-tree", rev)
    need(len(listing) <= S["MAX_TOTAL"], rev, "partition this inventory before enrollment")
    entries = {}
    for line in listing.split(b"\0")[:-1]:
        info, path = line.decode("utf8").split("\t", 1)
        mode, kind, oid, size = info.split()
        need(path_name(path) not in entries and OID.fullmatch(oid), path, "require unique unambiguous entries")
        entries[path] = {"mode": mode, "kind": kind, "oid": oid, "size": int(size) if size != "-" else None}
    return entries


def blob(root, item):
    need(item["mode"] in ("100644", "100755") and item["kind"] == "blob"
         and item["size"] <= S["LIMIT"], item["oid"], "require a regular Git blob up to 2 MiB")
    data = git(root, "cat-file", "blob", item["oid"])
    digest = sha1 if len(item["oid"]) == 40 else sha256
    need(len(data) == item["size"] and digest(b"blob %d\0" % len(data) + data).hexdigest() == item["oid"],
         item["oid"], "recover the original Git object")
    return data


def signals(path, data):
    """Static leads for review. Coverage always uses complete path differences, even on parser failure."""
    found = set()
    ext = PurePosixPath(path).suffix.lower()
    if ext in (".jpg", ".jpeg", ".png", ".svg", ".pdf", ".webp"):
        found.add("figure")
    if ext == ".ipynb":
        found.add("notebook")
    if ext in (".json", ".md", ".tex", ".csv", ".rst", ".lean", ".tla", ".yaml", ".yml"):
        found.add("claim or export")
    if ext in (".py", ".pyi"):
        try:
            tree = ast.parse(data)
        except (ValueError, SyntaxError, RecursionError):
            return ["unknown Python syntax"]
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                found.add("interface " + node.name)
                if node.name == "main":
                    found.add("entry point")
            if isinstance(node, ast.ImportFrom):
                found.add("import " + "." * node.level + (node.module or ""))
            if isinstance(node, ast.Import):
                found.update("import " + alias.name for alias in node.names)
            if isinstance(node, ast.Name) and node.id == "__name__":
                found.add("entry point")
            if isinstance(node, ast.Call):
                name = getattr(node.func, "attr", getattr(node.func, "id", ""))
                if name in WRITERS:
                    found.add(f"possible writer {name} at line {node.lineno}")
    elif re.search(rb"\b(write|publish|post|upload|save|push|deploy|INSERT|UPDATE)\b", data):
        found.add("possible writer")
    return sorted(found)[:128] or ["unclassified contents"]


def inspect(root, base, candidate, outputs):
    root = Path(root).resolve(strict=True)
    need(Path(git(root, "rev-parse", "--show-toplevel").decode().rstrip("\n")).resolve() == root, "root",
         "use the Git project root")
    before, after = manifest(root, base), manifest(root, candidate)
    git(root, "merge-base", "--is-ancestor", base, candidate)
    changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    unknown = sorted(set(changed) - set(outputs))
    missing = sorted(set(outputs) - after.keys())
    inspected = set(changed) | set(outputs)
    need(len(inspected) <= 4096, "change", "split the candidate into at most 4096 inspected paths")
    reserved = 0
    details, files, unsupported = {}, {}, []
    for path in sorted(inspected):
        path_name(path)
        old, new = before.get(path), after.get(path)
        record = {"base": old, "candidate": new, "enrolled": path in outputs, "changed": path in changed}
        details[path] = record
        if not new:
            record["signals"] = ["deletion"]
            continue
        if new["kind"] != "blob" or new["mode"] not in ("100644", "100755") or new["size"] > S["LIMIT"]:
            unsupported.append(path)
            continue
        reserved += new["size"]
        need(reserved <= S["MAX_TOTAL"], path, "partition the inspected data below 32 MiB")
        raw = blob(root, new)
        record.update(sha256=sha(raw), signals=signals(path, raw))
        if new["mode"] == "100755":
            record["signals"].append("executable entry point")
        if path in outputs:
            files[path] = raw
    report = {"base": base, "candidate": candidate, "changed": changed, "enrolled": sorted(outputs),
              "unknown": unknown, "missing": missing, "unsupported": unsupported, "paths": details,
              "scope": "Git blobs only. Unchanged base files are inherited. Dynamic calls, free text, working files, "
                       "generated files outside Git and external systems require separate inspection."}
    return report, files

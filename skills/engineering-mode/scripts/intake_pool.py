"""Offline lexical discovery from one public Lean Pool snapshot. Never load its code."""

from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
from runpy import run_path
import stat
import subprocess
import sys

GateParser = run_path(str(Path(__file__).resolve().with_name("gate_arguments.py")))["GateParser"]
COMMIT = "4f82eb743c301b39ec5e78b1d8860497b2e22cb0"
POOL = "https://github.com/LeanPool/lean-pool"
HEADINGS = {
    "Projects originally licensed under the Apache License, Version 2.0": "Apache-2.0",
    "Projects originally licensed under the MIT License": "MIT",
    "Projects relicensed by their original author": "relicensed, review NOTICE",
}
MIB = 1024 * 1024
ID = re.compile(r"[A-Za-z0-9_]+")
MODULE = re.compile(r"[\w']+(?:\.[\w']+)*")
UPSTREAM = re.compile(r"https://github\.com/[\w.-]+/[\w.-]+", re.ASCII)


class Refusal(ValueError):
    """Only caller-independent diagnostics may cross the process boundary."""


def require(ok, field, fix):
    """Emit one stable refusal without copying caller input into the diagnostic."""
    if not ok:
        raise Refusal(f"{field}: NYE-POOL-01 lookup held. {fix} Rerun intake_pool.py.")


def digest(kind, data):
    """Git object identity includes its type and exact byte count."""
    return sha1(f"{kind} {len(data)}\0".encode() + data).hexdigest()


class Snapshot:
    """Read immutable trees by object ID. Never ask Git to transform worktree content."""

    def __init__(self, checkout):
        """Bind the manifest to the pinned commit before parsing any working bytes."""
        self.root = Path(checkout).absolute()
        self.blobs = set()
        git = self.root / ".git"
        require(self.root.resolve() == self.root and git.is_dir() and not git.is_symlink(),
                "checkout", "Supply a physical shallow or sparse clone with a local .git directory.")
        self.verify_head()
        commit, = self.objects("commit", [COMMIT])
        tree = re.match(rb"tree ([0-9a-f]{40})\n", commit)
        require(tree, "commit", "Restore the pinned commit object.")
        root, = self.trees([tree[1].decode()])
        self.pool, = self.trees([root["LeanPool"][1]])
        self.files = {k: root[k] for k in ("NOTICE", "lean-toolchain", "lake-manifest.json", "LICENSE")}

    def git(self, *args, data=b""):
        """Use read-only Git plumbing with system executables, no helpers, writes or transports."""
        env = dict(PATH=os.defpath, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1",
                   GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1", LC_ALL="C")
        cmd = ["git", "--no-lazy-fetch", "--no-replace-objects", "-c", "core.fsmonitor=false",
               "-c", f"core.hooksPath={os.devnull}", "-C", str(self.root), *args]
        result = subprocess.run(cmd, input=data, env=env, capture_output=True, timeout=20)
        require(result.returncode == 0 and not result.stderr, "git",
                "Use Git with --no-lazy-fetch and restore the required local objects.")
        return result.stdout

    def verify_head(self):
        """Detect a different checkout at the start and end of a lookup."""
        require(self.git("rev-parse", "--verify", "HEAD").strip() == COMMIT.encode(), "HEAD",
                f"Select the pinned checkout at {COMMIT}.")

    def objects(self, kind, ids):
        """Rehash even local objects. Missing promisor objects never trigger a fetch."""
        raw = self.git("cat-file", "--batch", data="".join(k + "\n" for k in ids).encode())
        offset = 0
        for oid in ids:
            end = raw.find(b"\n", offset)
            head = raw[offset:end].split()
            require(len(head) == 3 and head[:2] == [oid.encode(), kind.encode()], "object",
                    "Restore missing pinned Git objects from a complete local source.")
            offset = end + 1 + int(head[2])
            body = raw[end + 1:offset]
            require(raw[offset:offset + 1] == b"\n" and digest(kind, body) == oid, "object",
                    "Replace damaged objects with the pinned bytes.")
            yield body
            offset += 1
        require(offset == len(raw), "object", "Restore an unambiguous object inventory.")

    def trees(self, ids):
        """Decode immediate child names and modes from the verified binary Git tree format."""
        for raw in self.objects("tree", ids):
            rows = {}
            pos = 0
            while pos < len(raw):
                end = raw.index(b"\0", pos)
                mode, name = raw[pos:end].decode().split(" ", 1)
                require(name not in rows and name not in {"", ".", ".."} and "/" not in name,
                        "tree", "Restore unique Git path components.")
                rows[name] = mode, raw[end + 1:end + 21].hex()
                pos = end + 21
            yield rows

    def index(self, selectors, expected):
        """Check staged identity separately from sparse presence and working bytes."""
        actual = {}
        for item in self.git("ls-files", "-v", "--stage", "-z", "--", *selectors).split(b"\0"):
            if not item:
                continue
            meta, name = item.decode().split("\t", 1)
            flag, mode, oid, stage = meta.split()
            require(name not in actual and stage == "0" and flag in ("H", "S") and
                    expected.get(name) == (mode, oid), "index",
                    "Restore pinned paths and clear staged changes, conflicts or hidden flags.")
            actual[name] = flag
        require(actual.keys() == expected.keys(), "index", "Restore missing pinned entries.")
        return actual

    def read(self, name, entry):
        """Accept only regular local content whose Git blob identity matches the pin."""
        path = self.root / name
        require(entry[0] == "100644" and path.resolve() == path and path.is_file(), f"blob {name}",
                "Materialize the selected files as regular files without links.")
        with path.open("rb") as stream:
            info = os.fstat(stream.fileno())
            require(stat.S_ISREG(info.st_mode) and not info.st_mode & 0o111 and info.st_size <= 4 * MIB,
                    f"blob {name}", "Use nonexecutable source files of at most 4 MiB.")
            data = stream.read(4 * MIB + 1)
        require(digest("blob", data) == entry[1], f"blob {name}", "Restore modified files to the pinned bytes.")
        self.blobs.add(entry[1])
        return data.decode("utf-8-sig")

    def verify_blobs(self):
        """Also require every consumed object in the local store, including in partial clones."""
        ids = sorted(self.blobs)
        for i in range(0, len(ids), 16):
            for _ in self.objects("blob", ids[i:i + 16]):
                pass


def notice(text):
    """The second list of additional attributions can repeat the original project keys."""
    projects = {}
    license_name = None
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line == "Additional upstream attribution and citation notices":
            break
        if line.startswith("Projects "):
            require(line in HEADINGS, f"NOTICE:{i + 1}", "Review the new license section before use.")
        if line in HEADINGS:
            license_name = HEADINGS[line]
        if not line.startswith("  LeanPool/"):
            continue
        entry = line.split()
        name = entry[0][len("LeanPool/"):]
        url = entry[1] if len(entry) == 2 else lines[i + 1].strip()
        require(license_name and len(entry) <= 2 and ID.fullmatch(name) and UPSTREAM.fullmatch(url)
                and name not in projects, f"NOTICE:{i + 1}", "Restore one origin and license section per project.")
        projects[name] = dict(project=name, upstream=url, notice_line=i + 1, original_license=license_name)
    return projects


def metadata(text, row):
    """Recognize only the plain project title and a matching upstream tree link."""
    title = re.search(r"(?m)^project:\n  name: (.+)$", text)
    revisions = set(re.findall(r"(?m)^  id: " + re.escape(row["upstream"]) + r"/tree/([0-9a-f]{40})$", text))
    require(len(revisions) <= 1, "formalization.yaml", "Resolve conflicting upstream revisions.")
    license_text = re.search(r"(?m)^  license: (.+)$", text)
    row.update(title=title[1][:200] if title else None, upstream_revision=next(iter(revisions), None),
               card_license=license_text[1][:80] if license_text else None)


def inventory(repo):
    """Join the license table, project trees, entry points and sparse card inventory by exact key."""
    files = repo.files
    repo.index(list(files), files)
    data = {name: repo.read(name, entry) for name, entry in files.items()}
    projects = notice(data["NOTICE"])
    names = sorted(k for k, row in repo.pool.items() if row[0] == "40000" and k != "projects")
    entries = {k[:-5] for k in repo.pool if k.endswith(".lean")}
    require(projects and set(names) == projects.keys() == entries, "NOTICE",
            "Reconcile project directories, Lean entry modules and the license inventory.")
    dirs = dict(zip(names, repo.trees([repo.pool[k][1] for k in names]), strict=True))
    cards = {f"LeanPool/{k}/formalization.yaml": tree["formalization.yaml"] for k, tree in dirs.items()}
    flags = repo.index([":(glob)LeanPool/*/formalization.yaml"], cards)
    for name in names:
        row = projects[name]
        path = f"LeanPool/{name}/formalization.yaml"
        row.update(tree=repo.pool[name][1], entry_blob=repo.pool[name + ".lean"][1], upstream_revision=None,
                   card_blob=cards[path][1], card_local=flags[path] == "H")
        if row["card_local"]:
            metadata(repo.read(path, cards[path]), row)
    manifest = json.loads(data["lake-manifest.json"])
    mathlib, = [pkg["rev"] for pkg in manifest["packages"] if pkg["name"] == "mathlib"]
    summary = dict(repository=POOL, commit=COMMIT, lean=data["lean-toolchain"].strip(), mathlib=mathlib,
                   notice_blob=files["NOTICE"][1], projects=len(names), local_cards=list(flags.values()).count("H"))
    return projects, dirs, summary


def source_files(repo, name, tree):
    """Build the denominator from the pinned trees, never from successful local reads."""
    base = f"LeanPool/{name}"
    files = {base + ".lean": repo.pool[name + ".lean"]}
    todo = {base: tree}
    while todo:
        children = {}
        for parent, entries in todo.items():
            for part, entry in entries.items():
                path = parent + "/" + part
                if entry[0] == "40000":
                    children[path] = entry[1]
                else:
                    files[path] = entry
        todo = dict(zip(children, repo.trees(children.values()), strict=True)) if children else {}
    flags = repo.index([base + ".lean", base], files)
    require(not repo.git("ls-files", "--others", "-z", "--", base + ".lean", base),
            "project", "Use a clean checkout without untracked files in this project.")
    modules = {}
    for path, entry in files.items():
        if path.endswith(".lean"):
            module = path[:-5].replace("/", ".")
            require(module not in modules and MODULE.fullmatch(module), "module",
                    "Resolve ambiguous or unsupported module paths before lookup.")
            modules[module] = path, entry, flags[path]
    return modules


TOKEN = re.compile(r"""(?:/-|--|r#+"|'(?:\\.|[^'\\\n])'|")""")
BLOCK = re.compile(r"/-|-/")


def mask(text):
    """Hide comments and literals while preserving source line numbers and string offsets."""
    output = []
    pos = 0
    while token := TOKEN.search(text, pos):
        begin, end = token.span()
        output.append(text[pos:begin])
        value = token[0]
        if value == "/-":
            depth = 1
            while depth:
                marker = BLOCK.search(text, end)
                require(marker, "comment", "Inspect an unterminated block in the chosen module.")
                depth += 1 if marker[0] == "/-" else -1
                end = marker.end()
        elif value == "--":
            end = text.find("\n", end)
            if end < 0:
                end = len(text)
        elif value == '"':
            close = re.compile(r'(?:\\.|[^"\\])*"', re.S).match(text, end)
            require(close, "string", "Inspect an unsupported string literal in the chosen module.")
            end = close.end()
        elif value.startswith("r"):
            suffix = '"' + value[1:-1]
            close = text.find(suffix, end)
            require(close >= 0, "string", "Inspect the raw string delimiter in the chosen module.")
            end = close + len(suffix)
        output.append(re.sub(r"[^\n]", " ", text[begin:end]))
        pos = end
    return "".join(output) + text[pos:]


HEADER = re.compile(r"(?:#![^\n]*\n)?\s*(?:module\s+)?(?:prelude\s+)?")
IMPORT = re.compile(r"(?:(?:public|private|meta|protected)\s+)*import\s+(?:all\s+)?(\S+)\s*")
DECL = re.compile(r"(?m)^[ \t]*(?:@\[[^\n]*?\][ \t]*)*"
                  r"(?P<mods>(?:(?:private|public|protected|noncomputable|unsafe)[ \t]+)*)"
                  r"(?P<kind>theorem|lemma)[ \t]+(?P<name>[\w'.?!]+)(?=[ \t\n:({\[⦃])")


def read_source(repo, record):
    """Keep uncertain file licensing separate from the project-level attribution."""
    path, entry, flag = record
    require(flag == "H", "sparse source", "Materialize the project or select one local --module.")
    text = repo.read(path, entry)
    code = mask(text)
    imports = []
    pos = HEADER.match(code).end()
    while clause := IMPORT.match(code, pos):
        imports.append(clause[1])
        pos = clause.end()
    header = re.match(r"\s*/-(.*?)-/", text, re.S)
    signals = [] if not header else sorted(set(re.findall(
        r"Apache(?: License,? Version)?[- ]2\.0|\bMIT\b", header[1], re.I)))
    return dict(source=path, blob=entry[1], bytes=len(text.encode()), text=text, code=code,
                imports=imports, header_license_signals=signals)


def statement(code, text, start, stop):
    """Return binder and result text only for a bounded, unambiguous lexical header."""
    depth = 0
    for token in re.finditer(r":=|=>|\b(?:let|where)\b|[()\[\]{}⦃⦄]", code[start:min(stop, start + 4096)]):
        if token[0] in ("let", "where", "=>", ":="):
            if not depth:
                prefix = text[start:start + token.start()].strip()
                return prefix if token[0] == ":=" and ":" in prefix else None
        else:
            depth += 1 if token[0] in "([{⦃" else -1
            if depth < 0:
                return None
    return None


def dependencies(module, sources):
    """Count each reachable local module once and leave the rest of the graph open."""
    seen, outside, todo = set(), set(), [module]
    while todo:
        name = todo.pop()
        if name not in sources:
            outside.add(name)
        elif name not in seen:
            seen.add(name)
            todo.extend(sources[name]["imports"])
    return dict(local_modules=len(seen), local_bytes=sum(sources[k]["bytes"] for k in seen),
                unresolved_imports=len(outside), full_cost=None)


def declarations(repo, row, tree, query, module):
    """Keep literal source spellings and reject ambiguous exact references."""
    files = source_files(repo, row["project"], tree)
    require(module is None or module in files, "module", "Choose an exact module in the selected project.")
    roots = [module] if module else sorted(files)
    sources = {}
    total = 0
    for name in roots:
        source = read_source(repo, files[name])
        total += source["bytes"]
        require(total <= 32 * MIB, "scope", "Choose one --module to keep source under 32 MiB.")
        sources[name] = source
    matches = []
    for name, source in sources.items():
        code = source["code"]
        headers = list(DECL.finditer(code))
        for i, head in enumerate(headers):
            spelling = head["name"]
            if not contains(spelling, query):
                continue
            end = headers[i + 1].start() if i + 1 < len(headers) else len(code)
            matches.append(dict(module=name, spelling=spelling, kind=head["kind"], modifiers=head["mods"].split(),
                                line=code.count("\n", 0, head.start()) + 1,
                                raw_type=statement(code, source["text"], head.end(), end)))
    exact = [m for m in matches if m["spelling"] == query]
    require(len(exact) < 2, "declaration", "Disambiguate this spelling by --module or inspect the source directly.")
    scope = dict(project=row, project_modules=len(files), scanned=len(sources), original_file=None,
                 type_scope="Lexical theorem and lemma headers. Includes no inherited context or elaboration.",
                 cost_scope="Selected source modules, including the defining module. No external build estimate.")
    return matches, sources, scope


def contains(text, query):
    """Treat the query as plain text with no expression language."""
    return query.casefold() in text.casefold()


def page_token(args, summary, projects, hits):
    """Bind the search, materialized cards and ordered matches before slicing a page."""
    query = [args.mode, args.term]
    if args.mode == "declarations":
        query.extend([args.project, args.module])
    cards = sorted(name for name, row in projects.items() if row["card_local"])
    stamp = sha256(json.dumps(["pool-page/1", summary, query, cards], sort_keys=True).encode())
    for row in hits:
        stamp.update(b"\n" + json.dumps(row, sort_keys=True).encode())
    return stamp.hexdigest()


def lookup(args):
    """Verify the full selected scope before returning a bounded page."""
    require(args.term.strip() and len(args.term) <= 128 and 1 <= args.limit <= 20 and args.offset >= 0,
            "search", "Use a nonempty term up to 128 characters, limit 1–20 and a nonnegative offset.")
    previous = getattr(args, "snapshot", None)
    require(not args.offset or previous, "snapshot",
            "Pass --snapshot with the preceding page's snapshot.token or restart at offset 0.")
    repo = Snapshot(args.checkout)
    projects, dirs, summary = inventory(repo)
    if args.mode == "projects":
        hits = [row for name, row in sorted(projects.items()) if any(
            contains(row.get(key) or "", args.term) for key in ("project", "title", "upstream", "original_license"))]
        scope = dict(search="NOTICE and pinned Git inventory. Titles and upstream revisions only from local cards.")
    else:
        require(args.project in projects and ID.fullmatch(args.project), "project",
                "Use an exact case-sensitive project key from the projects search.")
        hits, sources, scope = declarations(repo, projects[args.project], dirs[args.project], args.term, args.module)
    hits.sort(key=lambda item: item.get("spelling", item.get("project")) != args.term)
    summary["token"] = page_token(args, summary, projects, hits)
    require(previous is None or previous == summary["token"], "snapshot",
            "Restart this exact search at offset 0 after a query or checkout change.")
    require(args.offset < max(1, len(hits)), "offset", "Use the preceding page's next_offset.")
    page = hits[args.offset:args.offset + args.limit]
    end = args.offset + len(page)
    if args.mode == "declarations":
        for hit in page:
            source = sources[hit["module"]]
            hit.update({k: source[k] for k in ("source", "blob", "imports", "header_license_signals")})
            hit.update(cost=dependencies(hit["module"], sources), file_license=None,
                       url=f"{POOL}/blob/{COMMIT}/{hit['source']}#L{hit['line']}")
    repo.verify_blobs()
    repo.verify_head()
    return dict(authority="none", evidence=False, discovery_only=True, mode=args.mode,
                license_review="Required per file. No permission inferred from project notices or headers.",
                clean_scope="Pinned metadata and selected sources only.",
                snapshot=summary, scope=scope, total=len(hits), offset=args.offset,
                next_offset=end if end < len(hits) else None, hits=page)


class Parser(GateParser):
    def error(self, message):
        """Keep paths and search terms out of argument failures."""
        raise Refusal("arguments: NYE-POOL-01 invalid or repeated input. Run intake_pool.py --help and retry.")


def main():
    """Return bounded public discovery records or a diagnostic with no partial result."""
    parser = Parser(prog="intake_pool.py", allow_abbrev=False, description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for mode in ("projects", "declarations"):
        command = sub.add_parser(mode, allow_abbrev=False)
        command.add_argument("checkout")
        if mode == "declarations":
            command.add_argument("project")
            command.add_argument("--module", help="Exact pooled module to scan alone")
        command.add_argument("term", help="Literal case-insensitive substring")
        command.add_argument("--limit", type=int, default=8)
        command.add_argument("--offset", type=int, default=0, help="Use next_offset from the preceding page")
        command.add_argument("--snapshot", help="Pass snapshot.token for every nonzero offset")
    try:
        result = lookup(parser.parse_args())
    except Refusal as exc:
        print(exc, file=sys.stderr)
        return 2
    except (OSError, ValueError, IndexError, KeyError, RuntimeError, subprocess.SubprocessError):
        print("snapshot: NYE-POOL-01 missing or malformed input. Restore a clean pinned local clone and rerun "
              "intake_pool.py.", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

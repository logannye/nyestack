"""Deliver mandatory skill guides to workers and independently check revision-bound handoffs."""

import argparse
import ast
import collections
import fnmatch
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

from runpy import run_path

GUIDES = Path(__file__).resolve().parents[2]
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
CHECKS = {"python-comments", "skill-catalog", "route-index", "handoff"}
MAX_BLOB = 2 * 1024 * 1024


def fail(message):
    """Stop a dispatch or acceptance decision with a diagnostic the operator can act on."""
    raise ValueError(message)


def unique(pairs):
    """Reject duplicate JSON fields before a later copy can change policy meaning."""
    obj = {}
    for k, v in pairs:
        if k in obj:
            fail(f"duplicate JSON field {k!r}")
        obj[k] = v
    return obj


def sha(data):
    """Identify the precise scope or guide bytes across otherwise independent processes."""
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    """Read Git objects without interpreting paths as shell fragments or invoking external diffs."""
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if p.returncode:
        fail(f"Git {args[0]} failed: {p.stderr.decode(errors='replace').strip()}")
    return p.stdout


def resolve(repo, revision, kind):
    """Resolve a trusted input ref to an immutable tree or commit ID before later reads."""
    return (
        git(repo, "rev-parse", "--verify", "--end-of-options", f"{revision}^{{{kind}}}")
        .decode()
        .strip()
    )


def changes(repo, base, tip):
    """Bind additions, edits, deletions and both sides of renames to their modes and blob IDs."""
    fields = git(
        repo,
        "diff-tree",
        "--no-commit-id",
        "-r",
        "--no-renames",
        "--no-abbrev",
        "--raw",
        "-z",
        base,
        tip,
    ).split(b"\0")
    records = {}
    for header, raw_path in zip(fields[0:-1:2], fields[1:-1:2]):
        path = raw_path.decode("utf-8")
        old_mode, new_mode, before, after, status = header.decode().lstrip(":").split()
        records[path] = [old_mode, new_mode, before, after, status]
    return records


def blob(repo, object_id):
    """Bound reads from the candidate tree and never execute or follow its files."""
    size = int(git(repo, "cat-file", "-s", object_id))
    if size > MAX_BLOB:
        fail(f"candidate blob {object_id} exceeds the static review limit")
    return git(repo, "cat-file", "blob", object_id).decode("utf-8")


def file_at(repo, tree, path):
    """Read a regular file by exact Git path. A symlink cannot stand in for checked evidence."""
    entry = git(repo, "ls-tree", "-z", tree, "--", path)
    if not entry:
        fail(f"missing candidate file {path}")
    header, found = entry[:-1].split(b"\t", 1)
    mode, kind, oid = header.decode().split()
    if found.decode() != path or kind != "blob" or mode not in ("100644", "100755"):
        fail(f"expected one regular candidate file at {path}")
    return blob(repo, oid)


def rules(path):
    """Read operator-owned path rules, rejecting unrecognized skills, checks and malformed selectors."""
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if (
        not isinstance(data, dict)
        or set(data)
        not in ({"version", "rules"}, {"version", "rules", "require_delivery"})
        or type(data["version"]) is not int
        or data["version"] != 1
        or not isinstance(data["rules"], list)
    ):
        fail("expected a version 1 policy with a rules list")
    for r in data["rules"]:
        if (
            not isinstance(r, dict)
            or set(r) != {"skill", "paths", "check"}
            or not isinstance(r["skill"], str)
            or not NAME.fullmatch(r["skill"])
            or not isinstance(r["check"], str)
            or r["check"] not in CHECKS
            or not isinstance(r["paths"], list)
            or not r["paths"]
            or any(not isinstance(x, str) or not x.strip() for x in r["paths"])
        ):
            fail("invalid path rule")
    if type(data.get("require_delivery", False)) is not bool:
        fail("require_delivery must be a boolean in the trusted policy")
    return data["rules"], data.get("require_delivery", False)


def required(spec, paths, extra):
    """Union trusted path triggers with required skills supplied by the assigning operator."""
    selected = {name: {} for name in extra}
    for rule in spec:
        matches = {
            p for p in paths if any(fnmatch.fnmatchcase(p, g) for g in rule["paths"])
        }
        if matches:
            selected.setdefault(rule["skill"], {}).setdefault(
                rule["check"], set()
            ).update(matches)
    return selected


def guides(root, selected):
    """Load every assigned guide before a worker can launch, and validate its declared identity."""
    result = {}
    for name in sorted(selected):
        if not NAME.fullmatch(name):
            fail(f"invalid skill name {name!r}")
        p = root / name / "SKILL.md"
        contents = p.read_bytes()
        body = contents.decode()
        lines = body.splitlines()
        if not lines or lines[0] != "---" or "---" not in lines[1:]:
            fail(f"invalid guide frontmatter for {name}")
        end = lines.index("---", 1)
        identities = [line for line in lines[1:end] if line.startswith("name:")]
        if identities != [f"name: {name}"] or not any(
            line.strip() for line in lines[end + 1 :]
        ):
            fail(f"missing guide body or wrong guide identity for {name}")
        result[name] = (sha(contents), body)
    return result


def useful_comment(text, name):
    """Recognize an explanation candidate, excluding obvious placeholders and interpreter directives."""
    text = text.strip().removeprefix("#").strip().strip(".").strip()
    return (
        any(c.isalnum() for c in text)
        and text.lower() not in {name.lower(), "todo", "tbd", "fixme"}
        and not re.match(
            r"(?i)^(!|coding[:=]|-\*-|SPDX-|copyright|noqa|type:|pragma:|ruff:)", text
        )
    )


def python_comments(repo, change, paths):
    """Check explanations on changed shipped Python modules and named functions without executing them."""
    checked = 0
    for path in sorted(paths):
        _, mode, _, oid, status = change[path]
        if status == "D":
            continue
        if mode not in ("100644", "100755"):
            fail(f"{path!r}: a shipped Python source must be a regular file")
        source = blob(repo, oid)
        lines = source.splitlines()
        tree = ast.parse(source, filename=path)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef)):
                doc = ast.get_docstring(node) or ""
                name = getattr(node, "name", "<module>")
                if not useful_comment(doc, name):
                    if isinstance(node, ast.Module):
                        leading = []
                        for line in lines:
                            if line.strip() and not line.lstrip().startswith("#"):
                                break
                            leading.append(line)
                    else:
                        first = (
                            min([node.lineno] + [d.lineno for d in node.decorator_list])
                            - 1
                        )
                        leading = []
                        for line in reversed(lines[:first]):
                            if (
                                not line.lstrip().startswith("#")
                                or len(line) - len(line.lstrip()) != node.col_offset
                            ):
                                break
                            leading.append(line)
                    if any(useful_comment(line, name) for line in leading):
                        checked += 1
                        continue
                    fail(
                        f"{path!r}:{getattr(node, 'lineno', 1)}: explain {name} and its purpose"
                    )
                checked += 1
    return f"{checked} Python modules and named functions have explanations; meaning needs review"


def catalog_names(repo, tree):
    """Enumerate actual candidate package entries for checking the README and route coverage."""
    items = git(repo, "ls-tree", "-z", f"{tree}:skills").split(b"\0")
    names = set()
    for entry in filter(None, items):
        meta, raw = entry.split(b"\t", 1)
        name = raw.decode()
        if meta.split()[1] != b"tree" or not NAME.fullmatch(name):
            fail("invalid entry in skills directory")
        file_at(repo, tree, f"skills/{name}/SKILL.md")
        names.add(name)
    if not names:
        fail("empty skill catalog")
    return names


def static_checks(repo, tree, changed, selected):
    """Replay protected structural checks once per kind and report their observable limits."""
    paths = collections.defaultdict(set)
    for checks in selected.values():
        for kind, matches in checks.items():
            paths[kind].update(matches)
    observed = {}
    names = (
        catalog_names(repo, tree)
        if paths.keys() & {"skill-catalog", "route-index"}
        else set()
    )
    if "python-comments" in paths:
        observed["python-comments"] = python_comments(
            repo, changed, paths["python-comments"]
        )
    if "skill-catalog" in paths:
        readme = file_at(repo, tree, "README.md")
        entries = re.findall(
            r"^\| \[([^]]+)\]\(skills/([^/)]+)/SKILL\.md\)", readme, re.M
        )
        count = re.search(r"collection of (\d+) skills\b", readme)
        if (
            not count
            or int(count[1]) != len(names)
            or any(a != b for a, b in entries)
            or collections.Counter(a for a, _ in entries) != collections.Counter(names)
        ):
            fail("README catalog differs from the candidate skills")
        observed["skill-catalog"] = (
            f"{len(names)} candidate skill entrypoints match README"
        )
    if "route-index" in paths:
        idx = json.loads(
            file_at(repo, tree, "skills/engineering-mode/references/skill-routes.json"),
            object_pairs_hook=unique,
        )
        if (
            not isinstance(idx, dict)
            or set(idx) != names - {"engineering-mode"}
            or any(
                not isinstance(row, dict)
                or any(
                    not isinstance(row.get(k), str) or not row[k].strip()
                    for k in ("when", "evidence", "distinguish")
                )
                for row in idx.values()
            )
        ):
            fail(
                "candidate routing index must describe every specialist, evidence and close alternative"
            )
        observed["route-index"] = (
            f"{len(idx)} specialists have a condition, evidence and distinction"
        )
    if "handoff" in paths:
        observed["handoff"] = (
            "handoff required; enforce the project's substantive check separately"
        )
    return observed


def handoff_digest(changed, loaded):
    """Bind the handoff to the actual delta and the ordered identities of the trusted guides."""
    content = [changed, {k: v[0] for k, v in loaded.items()}]
    return sha(
        json.dumps(
            content, sort_keys=True, ensure_ascii=True, separators=(",", ":")
        ).encode()
    )


def trailers(repo, commit):
    """Read Git trailers from the final head commit separately from its unstructured prose."""
    fmt = "%(trailers:only,unfold)"
    msg = git(repo, "show", "-s", f"--format={fmt}", commit).decode()
    return [
        line
        for line in msg.splitlines()
        if line.startswith(("NyeStack-Scope:", "NyeStack-Use:"))
    ]


def notes(scope, loaded, values):
    """Require one concrete evidence reference per required skill when generating or validating notes."""
    pairs = {}
    for entry in values:
        name, sep, value = entry.partition("=")
        if (
            not sep
            or name in pairs
            or len(value.strip()) < 8
            or len(value) > 1000
            or any(ord(c) < 32 for c in value)
        ):
            fail(
                "use one --evidence 'skill=check or artifact and observation' per required skill"
            )
        pairs[name] = value.strip()
    if set(pairs) != set(loaded):
        fail(
            f"evidence coverage differs; required={sorted(loaded)}, supplied={sorted(pairs)}"
        )
    if not loaded:
        return []
    return [f"NyeStack-Scope: {scope}"] + [
        f"NyeStack-Use: {k} {v[0]} {pairs[k]}" for k, v in loaded.items()
    ]


def delivery_api():
    """Load the pinned sibling by exact path without writing a bytecode cache into an installed skill."""
    return run_path(str(Path(__file__).with_name("worker_delivery.py")))


def worker(args, spec):
    """Pass actual selected guide text and the task through the chosen worker's standard input."""
    paths = []
    for value in args.path:
        path = PurePosixPath(value)
        if path.is_absolute() or ".." in path.parts or not path.parts or "\\" in value:
            fail("planned paths must be relative to the repo root without traversal")
        paths.append(path.as_posix())
    selected = required(spec, paths, args.require)
    loaded = guides(args.guides, selected)
    task = args.task.read_text(encoding="utf-8")
    if not task.strip():
        fail("worker task is empty")
    if not args.path and not args.require and not args.ordinary:
        fail(
            "declare planned paths or required skills, or explicitly select ordinary project checks"
        )
    if args.ordinary and selected:
        fail("ordinary checks cannot waive a matching path or assigned skill")
    sections = [
        f"Required guide {k} (sha256 {v[0]})\n{v[1]}" for k, v in loaded.items()
    ]
    packet = "\n\n".join([*sections, "Assigned task\n" + task])
    if args.command == "brief":
        print(packet)
        return 0
    runner = args.runner[1:] if args.runner[:1] == ["--"] else args.runner
    if not runner:
        fail("dispatch requires a worker command that consumes its task on stdin")
    if args.delivery_log or args.assignment or args.result_repo:
        if not (args.delivery_log and args.assignment and args.result_repo):
            fail(
                "receipt dispatch needs --delivery-log, --assignment and --result-repo"
            )
        delivery_api()["assignment_id"](args.assignment)
        git_root = Path(
            git(args.result_repo, "rev-parse", "--show-toplevel").decode().strip()
        ).resolve()
        if (
            args.delivery_log.resolve().is_relative_to(git_root)
            or args.delivery_log.exists()
            or args.delivery_log.is_symlink()
            or not args.delivery_log.parent.is_dir()
        ):
            fail("use a new controller-owned receipt outside the worker checkout")
    rc = subprocess.run(runner, input=packet.encode()).returncode
    if rc == 0 and args.delivery_log:
        if git(args.result_repo, "status", "--porcelain", "--untracked-files=normal"):
            fail(
                "worker output must be committed and clean before the controller binds a delivery record"
            )
        tree = resolve(args.result_repo, "HEAD", "tree")
        delivery_api()["write_delivery"](
            args.delivery_log,
            args.assignment,
            task.encode(),
            {k: v[0] for k, v in loaded.items()},
            tree,
        )
    return rc


def main():
    """Handle dispatch, evidence generation and protected acceptance using the same selection logic."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--policy",
        type=Path,
        required=True,
        help="policy from the trusted project base",
    )
    parser.add_argument(
        "--guides", type=Path, default=GUIDES, help="installed or trusted skills root"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("brief", "dispatch", "requirements", "trailers", "check"):
        p = sub.add_parser(cmd)
        p.add_argument(
            "--require",
            action="append",
            default=[],
            help="skill required by the assigning operator",
        )
        if cmd in ("brief", "dispatch"):
            p.add_argument("--path", action="append", default=[])
            p.add_argument("--task", required=True, type=Path)
            p.add_argument("--ordinary", action="store_true")
            if cmd == "dispatch":
                p.add_argument(
                    "--assignment", help="unique controller-assigned work ID"
                )
                p.add_argument(
                    "--delivery-log",
                    type=Path,
                    help="new file only the controller can write",
                )
                p.add_argument(
                    "--result-repo",
                    type=Path,
                    help="worker checkout whose final committed tree is bound",
                )
                p.add_argument("runner", nargs=argparse.REMAINDER)
        else:
            p.add_argument("--repo", type=Path, default=Path.cwd())
            p.add_argument("--base", required=True)
            p.add_argument(
                "--candidate",
                required=True,
                help="candidate ref or INDEX for staged changes",
            )
            if cmd == "trailers":
                p.add_argument("--evidence", action="append", default=[])
            if cmd == "check":
                p.add_argument(
                    "--head", required=True, help="PR head commit carrying the handoff"
                )
                p.add_argument(
                    "--assignment", help="expected controller-assigned work ID"
                )
                p.add_argument(
                    "--delivery-log",
                    type=Path,
                    help="trusted record retrieved by the controller",
                )
    args = parser.parse_args()
    spec, must_deliver = rules(args.policy)
    if args.command in ("dispatch", "brief"):
        if args.command == "dispatch" and must_deliver and not args.delivery_log:
            fail("trusted policy requires controller-recorded dispatch")
        return worker(args, spec)
    base = resolve(args.repo, args.base, "tree")
    tip = (
        git(args.repo, "write-tree").decode().strip()
        if args.candidate == "INDEX"
        else resolve(args.repo, args.candidate, "tree")
    )
    change = changes(args.repo, base, tip)
    selected = required(spec, change, args.require)
    rows = []
    head = None
    if args.command == "check":
        head = resolve(args.repo, args.head, "commit")
        base_commit = resolve(args.repo, args.base, "commit")
        candidate = resolve(args.repo, args.candidate, "commit")
        if candidate == head:
            if (
                git(args.repo, "merge-base", base_commit, head).decode().strip()
                != base_commit
            ):
                fail(
                    "head does not contain this base; check their actual combined candidate"
                )
        elif git(
            args.repo, "show", "-s", "--format=%P", candidate
        ).decode().split() != [base_commit, head]:
            fail("candidate is not the merge of this base and head")
        rows = trailers(args.repo, head)
        # A worker may add semantic obligations, without removing protected path or operator rules.
        for row in rows:
            if row.startswith("NyeStack-Use: "):
                name, _, _ = row.removeprefix("NyeStack-Use: ").split(" ", 2)
                selected.setdefault(name, {})
    loaded = guides(args.guides, selected)
    scope = handoff_digest(change, loaded)
    if args.command == "requirements":
        # Show the contributor which paths activated a check and which requirements came from dispatch.
        reasons = {
            name: {
                "assigned_by_operator": name in args.require,
                "matched_checks": {
                    kind: sorted(paths) for kind, paths in sorted(checks.items())
                },
            }
            for name, checks in sorted(selected.items())
        }
        print(
            json.dumps(
                {"required": sorted(loaded), "scope": scope, "reasons": reasons},
                indent=2,
            )
        )
    elif args.command == "trailers":
        print("\n".join(notes(scope, loaded, args.evidence)))
    else:
        if loaded or rows:
            observations = []
            for row in rows:
                if row.startswith("NyeStack-Use: "):
                    name, _hash, evidence = row.removeprefix("NyeStack-Use: ").split(
                        " ", 2
                    )
                    observations.append(f"{name}={evidence}")
            if sorted(rows) != sorted(notes(scope, loaded, observations)):
                fail(
                    "missing, stale or conflicting skill trailers; regenerate against the actual delta and trusted guides"
                )
        if (loaded and must_deliver) or args.delivery_log or args.assignment:
            if not args.delivery_log or not args.assignment:
                fail(
                    "trusted policy requires the controller's delivery record and assignment"
                )
            delivery_api()["verify_delivery"](
                args.delivery_log,
                args.assignment,
                {k: v[0] for k, v in loaded.items()},
                resolve(args.repo, head, "tree"),
            )
        observed = static_checks(args.repo, tip, change, selected)
        print(
            json.dumps(
                {
                    "base_tree": base,
                    "candidate_tree": tip,
                    "head": head,
                    "scope": scope,
                    "required": sorted(loaded),
                    "observations": observed,
                    "controller_delivery_verified": bool(args.delivery_log),
                },
                indent=2,
            )
        )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, SyntaxError, TypeError, RecursionError) as exc:
        print(f"Skill gate refused: {exc}", file=sys.stderr)
        raise SystemExit(2)

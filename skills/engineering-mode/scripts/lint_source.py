"""Check shipped Python for mistakes that hide cancellation or leak per-call state. Never import the source."""

import argparse
import ast
from pathlib import Path
import shlex
import sys


MAX_BYTES = 2 * 1024 * 1024
SCRIPT = "skills/engineering-mode/scripts/lint_source.py"


def diagnostics(name, data):
    """Use the same source bytes and rule definitions for a working file and a protected Git blob."""
    if len(data) > MAX_BYTES:
        raise ValueError(f"{name!r} exceeds the {MAX_BYTES}-byte source limit")
    try:
        source = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeDecodeError as exc:
        line = 1 + data[: exc.start].count(b"\n")
        return [
            (
                line,
                1,
                "NYE000",
                "Source is not valid UTF-8. The parser cannot check it.",
                "Save the project source in UTF-8 and rerun the check.",
            )
        ]
    try:
        tree = ast.parse(source, filename=name)
    except (SyntaxError, ValueError) as exc:
        return [
            (
                getattr(exc, "lineno", None) or 1,
                max(getattr(exc, "offset", None) or 1, 1),
                "NYE000",
                f"Python parsing failed ({getattr(exc, 'msg', str(exc))}). Lint coverage is incomplete.",
                "Repair the reported syntax or run the project-supported Python version.",
            )
        ]
    lines = source.split("\n")
    found = []

    def report(node, code, issue, remedy):
        """Convert the AST's UTF-8 byte offset into a one-based source character column for editors."""
        column = 1 + len(
            lines[node.lineno - 1].encode("utf-8")[: node.col_offset].decode("utf-8")
        )
        found.append((node.lineno, column, code, issue, remedy))

    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            report(
                node,
                "NYE001",
                "Bare except catches cancellation and interpreter exit along with normal errors.",
                "Catch the specific recoverable exception. Use finally for unconditional cleanup.",
            )
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            for value in (*node.args.defaults, *node.args.kw_defaults):
                if isinstance(value, (ast.List, ast.Dict, ast.Set)):
                    report(
                        value,
                        "NYE002",
                        "Mutable literal default is shared across calls and can leak caller state.",
                        "Use a sentinel and allocate a fresh value inside the function. Make intentional shared state explicit.",
                    )
    return sorted(found)


def render(name, problem, root=None):
    """Keep a diagnostic directly actionable when the path contains shell metacharacters or spaces."""
    line, col, code, message, fix = problem
    root = Path(root or Path.cwd())
    helper = (
        SCRIPT
        if (root / SCRIPT).resolve() == Path(__file__).resolve()
        else str(Path(__file__).resolve())
    )
    command = shlex.join(["python3", "-B", helper, "--", name])
    return f"{name}:{line}:{col}: {code} {message}\n  Fix: {fix}\n  Recheck: {command}"


def check_path(name):
    """Canonicalize a repository-relative diagnostic path without following anything in a candidate tree."""
    path = Path(name)
    if (
        path.is_absolute()
        or not path.parts
        or ".." in path.parts
        or not name.isprintable()
    ):
        raise ValueError(
            f"expected a printable repository-relative source path: {name!r}"
        )
    return path.as_posix()


def main():
    """Read named working files, including unstaged edits, and return nonzero when their lint fails."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "paths", nargs="+", help="Python files relative to the repository root"
    )
    names = sorted({check_path(name) for name in parser.parse_args().paths})
    failed = False
    for name in names:
        path = Path(name)
        if (
            path.suffix != ".py"
            or any(p.is_symlink() for p in (path, *path.parents))
            or not path.is_file()
        ):
            raise ValueError(
                f"expected a regular .py file inside the repository: {name!r}"
            )
        with path.open("rb") as stream:
            findings = diagnostics(name, stream.read(MAX_BYTES + 1))
        for item in findings:
            print(render(name, item), file=sys.stderr)
        failed |= bool(findings)
    if not failed:
        print(f"Python lint passed on {len(names)} file(s) [NYE001, NYE002].")
    return int(failed)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Python lint could not complete: {exc}", file=sys.stderr)
        raise SystemExit(2)

"""Measure visible NyeStack names and descriptions in Codex debug prompt input.

Pipe JSON directly to stdin. Only the trusted reference checkout is read from
disk. A displayed path cannot establish an installed guide's identity or use.
"""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys


SKILLS = Path(__file__).resolve().parents[2] / "skills"
OPEN, CLOSE = "<skills_instructions>", "</skills_instructions>"
ENTRIES = "### Available skills"
ROOT = re.compile(r"- `(r[0-9]+)` = `[^`]+`")
ROW = re.compile(r"- (\S+): (.*?)\(file: (.+/SKILL\.md)\)")


def descriptions(root):
    """Read the trusted checkout's single-line frontmatter."""
    result = {}
    for path in sorted(root.glob("*/SKILL.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        if (len(lines) < 4 or lines[0] != "---" or lines[1] != "name: " + path.parent.name
                or not lines[2].startswith("description: ") or lines[3] != "---"):
            raise ValueError("Unexpected skill metadata. Check the trusted checkout.")
        result[path.parent.name] = lines[2].partition(": ")[2].strip()
    if "engineering-mode" not in result:
        raise ValueError("Supply the skills directory of a complete NyeStack checkout.")
    return result


def catalog(items):
    """Only a dedicated developer message can supply the catalog."""
    if not isinstance(items, list):
        raise ValueError("Expected a list of Codex input items.")
    blocks = []
    for item in items:
        if not isinstance(item, dict) or item.get("role") != "developer" or item.get("type") != "message":
            continue
        parts = item.get("content")
        if not isinstance(parts, list):
            raise ValueError("Unsupported developer message format.")
        for part in parts:
            if isinstance(part, dict) and part.get("type") == "input_text":
                text = part.get("text")
                if isinstance(text, str) and (OPEN in text or CLOSE in text):
                    blocks.append(text.strip())
    if len(blocks) != 1:
        raise ValueError("Expected exactly one developer skills section.")
    lines = blocks[0].splitlines()
    if (lines[0] != OPEN or lines[-1] != CLOSE or blocks[0].count(OPEN) != 1
            or blocks[0].count(CLOSE) != 1 or lines.count(ENTRIES) != 1):
        raise ValueError("Incomplete or ambiguous skills section.")
    start = lines.index(ENTRIES)
    aliases = set()
    if "### Skill roots" in lines:
        roots = lines.index("### Skill roots")
        if roots >= start:
            raise ValueError("Misplaced skill roots section.")
        for line in lines[roots + 1:start]:
            if not line.strip():
                continue
            match = ROOT.fullmatch(line)
            if not match or match.group(1) in aliases:
                raise ValueError("Unsupported or duplicate skill root alias.")
            aliases.add(match.group(1))
    return aliases, [line for line in lines[start + 1:-1] if line.strip()]


def audit(items, expected):
    """Report only sizes, counts and names from the reference checkout."""
    aliases, lines = catalog(items)
    found = defaultdict(list)
    for i, line in enumerate(lines, 1):
        match = ROW.fullmatch(line)
        if not match or line.count("(file: ") != 1:
            raise ValueError(f"Unsupported catalog row {i}. Check the client format.")
        name, desc, location = match.groups()
        if name in expected:
            found[name].append((desc.strip(), location, len(line.encode()) + 1))
    counts = Counter()
    ambiguous = []
    for name, rows in found.items():
        desc, location, _ = rows[0]
        parts = location.split("/")
        known_root = parts[0] in aliases or location.startswith("/")
        if (len(rows) != 1 or parts[-2] != name or not known_root
                or any(part in ("", ".", "..") for part in parts[1:])):
            ambiguous.append(name)
        elif not desc:
            counts["name_only"] += 1
        elif desc == expected[name]:
            counts["full"] += 1
        else:
            counts["shortened_or_different"] += 1
    return {"expected": len(expected), "listed": len(found), "full": counts["full"],
            "name_only": counts["name_only"], "shortened_or_different": counts["shortened_or_different"],
            "missing": sorted(set(expected) - set(found)), "ambiguous": sorted(ambiguous),
            "nye_entry_bytes": sum(row[2] for rows in found.values() for row in rows),
            "all_entry_bytes": sum(len(row.encode()) + 1 for row in lines)}


def unique_fields(pairs):
    """A later field must never replace earlier evidence."""
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate JSON field in prompt input.")
    return fields


def invalid_constant(value):
    raise ValueError("Nonstandard JSON number in prompt input.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skills", nargs="?", type=Path, default=SKILLS, help="trusted reference skills directory")
    args = parser.parse_args()
    try:
        items = json.load(sys.stdin, object_pairs_hook=unique_fields, parse_constant=invalid_constant)
        result = audit(items, descriptions(args.skills))
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(2, f"Cannot assess visibility. {error}\nCheck the CLI format and rerun the audit.\n")
    print(json.dumps(result, indent=2))
    if result["missing"] or result["ambiguous"]:
        parser.exit(1, "Check sources, overrides and catalog limits for the listed names. Rerun the audit.\n")


if __name__ == "__main__":
    main()

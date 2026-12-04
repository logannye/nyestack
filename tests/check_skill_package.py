"""Check README catalog coverage, installer listings, and both agents' installed skill files."""

import argparse
import collections
import json
from pathlib import Path
import re


def require_names(actual, expected, where):
    """Report missing, extra and repeated skill names separately for each catalog or listing."""
    counts = collections.Counter(actual)
    missing = sorted(expected - counts.keys())
    extra = sorted(counts.keys() - expected)
    duplicates = sorted(name for name, count in counts.items() if count > 1)
    if missing or extra or duplicates:
        raise ValueError(f"{where}: missing={missing}, extra={extra}, duplicates={duplicates}")


def inventory(directory):
    """Read the small skill files by relative path so missing, extra and changed resources differ."""
    return {path.relative_to(directory): path.read_bytes()
            for path in directory.rglob("*") if path.is_file()}


def check_package(arena):
    """Compare the documented collection, each agent listing, and each install location to source."""
    repo = Path(__file__).resolve().parents[1]
    source = repo / "skills"
    expected = {path.name for path in source.iterdir() if path.is_dir()}
    readme = (repo / "README.md").read_text(encoding="utf-8")
    count = re.search(r"collection of (\d+) skills\b", readme)
    if not expected or not count or int(count[1]) != len(expected):
        raise ValueError(f"README collection size does not match {len(expected)} source directories")
    catalog = re.findall(r"^\| \[([^]]+)\]\(skills/([^/)]+)/SKILL\.md\)", readme, re.MULTILINE)
    if any(label != directory for label, directory in catalog):
        raise ValueError("README skill name and linked directory disagree")
    require_names([label for label, _ in catalog], expected, "README skill directory")

    # The CLI can report the shared canonical path even when the Claude-specific link is missing.
    # Read each installed tree independently through the path used by the selected adapter.
    for agent, target in (("codex", ".agents/skills"), ("claude-code", ".claude/skills")):
        entries = json.loads((arena / f"{agent}.json").read_text(encoding="utf-8"))
        require_names([entry["name"] for entry in entries if entry["scope"] == "global"],
                      expected, f"{agent} global installer listing")
        installed = arena / "home" / target
        require_names([path.name for path in installed.iterdir() if path.is_dir()],
                      expected, f"{agent} installed directories")
        files = 0
        for name in sorted(expected):
            original, actual = inventory(source / name), inventory(installed / name)
            if Path("SKILL.md") not in original or actual != original:
                differences = sorted(str(p) for p in original.keys() | actual.keys()
                                     if original.get(p) != actual.get(p))
                raise ValueError(f"{agent}/{name}: missing SKILL.md or differing files {differences}")
            files += len(actual)
        print(f"{agent}: listed {len(expected)} global skills and matched {files} installed files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arena", type=Path, help="isolated home and installer listing directory")
    check_package(parser.parse_args().arena)

"""Run one mixed-version report against the customer's accepted observation."""

import argparse
import json
from pathlib import Path

import variants

NAMES = {"directory", "lookup", "duration", "render"}


def main():
    """Run the selected mix on one input and print all mismatches before failing."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", required=True)
    selected = ap.parse_args().candidate
    chosen = (
        NAMES
        if selected == "all"
        else (set() if selected == "none" else set(selected.split(",")))
    )
    if not chosen <= NAMES:
        ap.error(f"component names must be chosen from {sorted(NAMES)}")
    functions = {
        n: getattr(variants, ("candidate_" if n in chosen else "reference_") + n)
        for n in NAMES
    }
    data = json.loads(Path(__file__).with_name("report_contract.json").read_text())
    directory = functions["directory"](data["directory"])
    owners, total = [], 0
    for row in data["measurements"]:
        total += functions["duration"](row["whole_seconds"], row["extra_ms"])
        owners.append(functions["lookup"](directory, row["component"]))
    report = functions["render"](total, data["budget_ms"], owners)
    gaps = {
        name: [expected, report[name]]
        for name, expected in data["accepted_report"].items()
        if expected != report[name]
    }
    print(
        json.dumps(
            {"candidate": sorted(chosen), "observed": report, "mismatches": gaps},
            sort_keys=True,
        )
    )
    return int(bool(gaps))


if __name__ == "__main__":
    raise SystemExit(main())

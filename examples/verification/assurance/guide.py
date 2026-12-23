"""Render the guide map from the installed declaration catalog."""

from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
API = run_path(str(HERE.parents[2] / "skills/engineering-mode/scripts/assurance.py"))

# This review roster is independent of the export inventory.
AREAS = {
    "Question formation and reuse": (
        "certify-results", "integrate-formal-theories", "maintain-proofs", "map-formal-prerequisites",
        "map-guarantees", "verify-relative-consistency"),
    "Certificates and bounds": (
        "certify-numerical-computation", "certify-optimization", "lift-computational-certificates",
        "solve-constraints", "verify-computational-models", "verify-exhaustive-search", "verify-numerics"),
    "Discovery and proof planning": (
        "discover-conjectures", "search-formal-proofs", "transfer-proof-methods"),
    "Evidence and research operations": (
        "audit-data-exposure", "evaluate-reasoning-agents", "reconcile-data"),
    "Observation and control": (
        "bound-inverse-problems", "design-representations", "verify-regulation", "verify-differential-equations"),
    "Authorization and information flow": ("enforce-authority", "protect-data-flow"),
    "Implementation checks": ("design-interface", "validate-boundaries", "verify-journey"),
    "State and concurrency": ("design-retries", "verify-failure-atomicity", "verify-protocol"),
    "Coordination and evaluation": ("coordinate-workers", "qualify-agent-workflows"),
    "Transfer trial": ("analyze-strategic-interactions",),
}


def render(data):
    names = [name for group in AREAS.values() for name in group]
    if len(names) != 34 or sorted(names) != sorted(data["entries"]):
        raise ValueError("assurance.json: NYE-A2-09 coverage changed. Reconcile the 33 guides and trial. Rerun guide.py.")

    def link(symbol):
        module = data["declarations"][symbol]["module"]
        path = data["modules"][module]["path"]
        return f"[`{symbol.removeprefix('NyeStack.')}`](../../../{path})"

    lines = ["# Formal examples by guide", "",
             "The first 33 guides each contribute a checkable claim. The final guide tests a new use of the "
             "shared library. Names below omit the common `NyeStack.` prefix. "
             "[Replay the examples](README.md) before using a result.", "",
             "Run `python3 -IB skills/engineering-mode/scripts/assurance.py show GUIDE` from the repository "
             "root for the exact type, source files, dependencies and axiom sets.", "",
             "| Area | Guides |", "|---|---|"]
    for area, tasks in AREAS.items():
        links = " · ".join(f"[{name}](#{name})" for name in tasks)
        lines.append(f"| {area} | {links} |")
    for area, tasks in AREAS.items():
        lines += ["", "## " + area]
        for name in tasks:
            entry = data["entries"][name]
            lines += ["", "### " + name, "",
                      entry["outcome"] + " " + entry["limits"], "",
                      "| Use | Source |", "|---|---|",
                      f"| Decision | [{name}](../../../skills/{name}/SKILL.md) |",
                      f"| Inputs | {entry['inputs']} |"]
            for key, label in zip(API["GROUPS"], ("Method", "Law", "Application", "Challenge"), strict=True):
                links = " · ".join(link(n) for n in entry[key])
                lines.append(f"| {label} | {links} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(render(API["catalog"]()), end="")

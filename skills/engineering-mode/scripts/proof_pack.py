"""Reproduce the installed copy of each registered Lean example from its public source."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

ROOT = Path(__file__).resolve().parents[3]
REF = "skills/engineering-mode/references/"
PACK = REF + "proof-sources.json"


def require(condition, path, remedy):
    if not condition:
        raise ValueError(f"{path}: NYE-PACK-01 installed proofs would diverge. {remedy} Rerun proof_pack.py --check.")


def pack(root):
    require((root / "examples/verification").is_dir(), root, "Use the reviewed repository checkout.")
    formal = run_path(str(Path(__file__).with_name("formal.py")))
    targets = formal["disk_registry"](root / REF)[0]["modules"]
    examples = {}
    for path in sorted(targets):
        if path.startswith("skills/"):
            continue
        p = root / path
        require(path.startswith("examples/verification/") and p.suffix == ".lean" and
                p.resolve() == p and p.is_file() and ".." not in p.parts,
                path, "Choose an in-tree, regular Lean source under examples/verification.")
        raw = p.read_bytes()
        examples[path] = {"sha256": sha256(raw).hexdigest(), "source": raw.decode("utf-8")}
    require(bool(examples), "formal-targets.json", "Restore the reviewed examples.")
    return (json.dumps(examples, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="Compare with the committed package.")
    args = cli.parse_args()
    try:
        data = pack(ROOT)
        if args.check:
            require((ROOT / PACK).read_bytes() == data, PACK,
                    f"Rebuild with python3 -IB {REF}../scripts/proof_pack.py > {PACK} and regenerate the registry.")
        else:
            sys.stdout.buffer.write(data)
    except (OSError, ValueError, KeyError) as error:
        cli.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()

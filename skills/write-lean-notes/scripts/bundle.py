"""Build a local, single-source ZIP from the exact reviewed pair. Never execute TeX or upload."""

import argparse
from datetime import date
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import re
from zipfile import ZipFile, ZipInfo

SCREEN = Path(__file__).resolve().parents[2] / "select-atlas-results" / "scripts" / "screen.py"
FLAGS = re.compile(
    r"\\slot\b|\\(?:input|include|includegraphics|bibliography|addbibresource|write18|openin|openout)\b"
    r"|/Users/|/home/|file://|NyeStack Research Atlas|\\(?:todo|missing)\b|\b(?:TODO|FIXME|TBD)\b"
)


def bundle(args):
    selector = run_path(str(SCREEN))
    mapping = (args.case / "manuscript.json").read_bytes()
    if sha256(mapping).hexdigest() != args.map_sha256:
        raise ValueError("manuscript.json differs from the reviewed claim map")
    record = json.loads(mapping.decode(), object_pairs_hook=selector["SCAN"]["unique"])
    if not isinstance(record, dict) or not isinstance(record.get("review_sha256"), str):
        raise ValueError("manuscript.json needs a reviewed case digest")
    review = selector["screen"](args.catalog, args.case, args.as_of, record["review_sha256"])
    if args.source.is_symlink() or not args.source.is_file():
        raise ValueError("select a regular reviewed TeX file")
    raw = args.source.read_bytes()
    if sha256(raw).hexdigest() != record.get("source_sha256"):
        raise ValueError("source differs from the reviewed bytes")
    text = raw.decode("utf-8")
    for number, line in enumerate(text.splitlines(), 1):
        if FLAGS.search(line):
            raise ValueError(f"{args.source}:{number}: remove unfinished text, private paths or external inputs")
    claims = record.get("claims")
    required = ("title", "abstract", "theorem", "proof", "comparison", "consequence")
    if not isinstance(claims, dict) or not set(required).issubset(claims):
        raise ValueError("manuscript.json must map " + ", ".join(required))
    for name, entry in claims.items():
        if not isinstance(entry, dict) or not all(isinstance(entry.get(k), str) and entry[k].strip()
                                                 for k in ("excerpt", "support")):
            raise ValueError(f"manuscript.json claims.{name} needs an exact TeX excerpt and support")
        if entry["excerpt"] not in text:
            raise ValueError(f"manuscript.json claims.{name} absent from source")
    for marker in (r"\documentclass", r"\begin{document}", r"\end{document}"):
        if text.count(marker) != 1:
            raise ValueError(f"restore exactly one {marker} in the source")
    if not text.rstrip().endswith(r"\end{document}"):
        raise ValueError("remove trailing material after the document")
    payload = BytesIO()
    with ZipFile(payload, "w") as output:
        output.writestr(ZipInfo("main.tex"), raw)
    data = payload.getvalue()
    with ZipFile(BytesIO(data)) as check:
        if check.namelist() != ["main.tex"] or check.read("main.tex") != raw:
            raise ValueError("ZIP member or source mismatch")
    with args.destination.open("xb") as out:
        out.write(data)
    if args.destination.read_bytes() != data:
        raise ValueError("saved ZIP differs from the checked archive")
    return {"archive_sha256": sha256(data).hexdigest(), "main_sha256": record["source_sha256"],
            "review_sha256": review["review_sha256"], "scope": "local source archive only"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("catalog", "case", "source", "destination"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    parser.add_argument("--map-sha256", required=True, help="reviewed private manuscript.json digest")
    args = parser.parse_args()
    try:
        print(json.dumps(bundle(args), indent=2))
    except (ValueError, KeyError, TypeError, OSError, EOFError, RecursionError) as exc:
        parser.error(f"{args.source}: NOTE001 hold archive ({exc}). Review the case and source together, "
                     "then rerun bundle.py with the reviewed map digest and a fresh destination.")


if __name__ == "__main__":
    main()

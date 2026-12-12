"""Check safe Rust consumers of a small typed API on hosted CI. No linking or execution."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile


API = """mod api {
    pub struct Bytes(pub usize);
    pub struct Elements { count: usize }
    pub struct Draft(pub Elements);
    pub struct Ready(Elements);

    pub const fn elements(n: Bytes) -> Option<Elements> {
        if n.0 % 4 == 0 { Some(Elements { count: n.0 / 4 }) } else { None }
    }
    pub fn validate(draft: Draft) -> Option<Ready> {
        let Draft(n) = draft;
        if n.count > 0 { Some(Ready(n)) } else { None }
    }
    pub fn submit(job: Ready) -> usize { job.0.count }

    const _: () = {
        assert!(matches!(elements(Bytes(8)), Some(Elements { count: 2 })));
        assert!(elements(Bytes(9)).is_none());
    };
}
use api::*;
pub fn consumer() {
"""


CONSUMER_LINE = API.count("\n") + 1
CASES = [
    ("checked", "let _ = submit(validate(Draft(elements(Bytes(8)).unwrap())).unwrap());", None),
    ("units", "let _ = Draft(Bytes(8));", "E0308"),
    ("opaque", "let _ = Elements { count: 2 };", "E0451"),
    ("state", "let _ = submit(Draft(elements(Bytes(8)).unwrap()));", "E0308"),
]


def check(directory, name, statement, expected):
    source = directory / f"{name}.rs"
    source.write_text(API + "    " + statement + "\n}\n", encoding="utf-8")
    target = source.with_suffix(".rmeta")
    result = subprocess.run(
        ["rustc", "--edition=2021", "--crate-type=lib", "--emit=metadata", "--error-format=json",
         source.name, "-o", target.name],
        cwd=directory, text=True, encoding="utf-8", capture_output=True, timeout=30,
    )
    if expected is None:
        ok = result.returncode == 0 and target.is_file() and target.stat().st_size > 0
    else:
        diagnostics = [json.loads(line) for line in result.stderr.splitlines()]
        errors = [d for d in diagnostics if d["level"] == "error" and not d["message"].startswith("aborting due to ")]
        ok = (result.returncode == 1 and len(errors) == 1
              and (errors[0]["code"] or {}).get("code") == expected
              and any(span["is_primary"] and span["file_name"] == source.name
                      and span["line_start"] == CONSUMER_LINE for span in errors[0]["spans"]))
    if not ok:
        raise RuntimeError(f"{source.name}:{CONSUMER_LINE} expected {expected or 'success'} "
                           f"for {statement} but got exit {result.returncode}. "
                           f"Check the consumer contract and rerun the hosted type checks.\n{result.stderr}")
    print(f"{name} control passed ({expected or 'accepted'})")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--hosted", action="store_true", required=True)
    parser.parse_args()
    if os.environ.get("CI") != "true":
        parser.error("Run the Rust checks on the authorized hosted CI runner")
    with tempfile.TemporaryDirectory() as scratch:
        subprocess.run(["rustc", "-vV"], cwd=scratch, check=True, timeout=30)
        for case in CASES:
            check(Path(scratch), *case)


if __name__ == "__main__":
    main()

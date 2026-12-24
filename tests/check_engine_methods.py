"""Verify that an ordinary public install declines unapproved methods before running an external verifier."""

import argparse
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/engineering-mode/scripts"))

import engine_methods as methods
from engine_io import Inputs, Refusal, encode, key, sha, tools


def check(ok, field):
    if not ok:
        raise ValueError(f"{field}: unexpected outcome. Restore the reviewed reader and rerun the method checks.")


def expect(name, run, *args):
    try:
        run(*args)
    except Refusal as exc:
        check(exc.field == name, f"{name} diagnostic")
        return
    check(False, name)


def verify(lean):
    info = methods.describe(methods.SKILLS)
    check(info["state"] == "available" and info["authority"] == "none" and info["read_only"], "scope")
    check(info["module_names"] == ("PhaseZeroComplete", "Writer", "Method", "Use", "Record") and
          (info["record"], info["reply"], info["order"]) == (21, 22, "newest-first"), "profile")
    policy = dict(schema=methods.SCHEMA, provider=info["provider"], engine=info["engine"],
                  tools=tools(lean, Inputs()), run=key("run"), consumer=key("client"), purpose=key("replay"),
                  input=key("record"), request=key("request"), external=key("question"),
                  head=key("head"), epoch=1, allow=True)
    methods.validate(policy, info)
    future = dict(policy, schema=methods.STAGE, stage=key("stage"), target=key("target"), child=key("child"))
    methods.validate(future, info, True)
    expect("policy", methods.validate, future, info)
    expect("policy", methods.validate, policy, info, True)
    for field, value in [("epoch", False), ("input", "short"), ("schema", "unapproved"),
                         ("engine", key("other")), ("provider", key("other"))]:
        expect(field, methods.validate, dict(policy, **{field: value}), info)
    expect("permission", methods.validate, dict(policy, allow=1), info)
    expect("target", methods.validate, dict(future, target=None), info, True)
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        lib = root / "reviewed"
        lib.mkdir()
        for name in methods.MODULES:
            (lib / (name + ".lean")).write_text("-- no approved source\n")
            (lib / (name + ".olean")).write_bytes(b"invalid external object")
        for operation, plan in (("read", policy), ("advance", future)):
            args = [sys.executable, "-IB", methods.__file__, operation, "--lean", lean, "--trusted-local",
                    "--reviewed", lib, "--policy", root / "policy", "--pin", sha(encode(plan))]
            fields = ["record", "request"] if operation == "read" else ["record", "request", "stage", "target"]
            for field in fields:
                args += ["--" + field, root / field]
                (root / field).write_bytes(encode(field))
            (root / "policy").write_bytes(encode(plan))
            p = subprocess.run(args, cwd=root, capture_output=True, timeout=90)
            check(p.returncode == 2 and not p.stdout and b"theory: NYE-READ-01" in p.stderr,
                  f"{operation} library hold {p.stderr[:240]!r}")
            check(b"invalid external" not in p.stderr, "object content")
    print("Checked role, version, scope and missing-library refusals. External method replay requires a separate provider.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lean", type=Path, required=True)
    verify(parser.parse_args().lean)

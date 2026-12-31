"""Run only explicitly reviewed Lean requests. Read the cold result outside the search process."""

import os
from pathlib import Path
import re
import select
import subprocess
import tempfile
import time

import formal
import intake_replay
import lean_environment
import proof_optional
from discovery_probe import PROBE
import discovery_search as ds
from discovery_search import require
from engine_io import MIB, encode, decode, sha, key

HERE = Path(__file__).resolve().parent
OPTIONS = ["-j1", "-Dweak.cega.nativeCertificates=false", "-DwarningAsError=true"]


class Environment:
    """One authorized, immutable provider closure shared across independent private jobs."""

    def __init__(self, lean, mathlib=None, objects=None):
        self.lean = Path(lean)
        self.mathlib = mathlib
        self.objects = objects
        self.active = False
        self.pins = None

    def asset(self, name):
        require(name == formal.OBSERVER, "observer", "Read only the pinned declaration observer.")
        return self.observer

    def verify(self):
        release = lean_environment.verify(self.lean)
        observer = (HERE.parents[2] / formal.OBSERVER).read_bytes()
        require(sha(observer) == formal.disk_registry()[0]["observer"], "observer",
                "Restore the reviewed formal observer.")
        paths, extra = [], None
        if self.mathlib is not None:
            policy = decode((HERE.parent / "references/advanced-clients.json").read_bytes(), "clients")
            # Inventory every object, license and reserved namespace. A project
            # needs only the imports of the selected request, not unrelated clients.
            policy["modules"] = {name: dict(row, imports=[]) for name, row in policy["modules"].items()}
            paths, extra = proof_optional.environment(Path(self.mathlib).resolve(strict=True), policy)
            require(extra["objects"] == self.objects and all(os.pathsep not in p for p in paths),
                    "objects", "Supply the independently approved optional object hash and physical library roots.")
        else:
            require(self.objects is None, "objects", "Remove the optional hash for bundled replay.")
        pins = dict(release=release, observer=sha(observer), optional=extra)
        if self.pins is not None:
            require(self.pins == pins and paths == self.paths, "environment", "Rebuild after dependency drift.")
        self.pins, self.paths, self.observer = pins, paths, observer

    def __enter__(self):
        self.verify()
        self.active = True
        return self

    def __exit__(self, *unused):
        self.active = False
        self.verify()

    def authorize(self, q, approved):
        require(self.active and (self.mathlib is not None) == (q["profile"] == "mathlib"), "environment",
                "Match the explicit profile and enter the verified environment.")
        require(ds.plan(q)["approval"] == approved, "approval",
                "Inspect every executable source, tactic, import and budget. Supply its reviewed approval digest.")
        if self.mathlib is not None:
            imports = set(q["imports"])
            for provider in q["providers"]:
                imports.update(ds.imports(provider["source"]))
            for name in imports:
                if name.startswith("Mathlib."):
                    module = name.replace(".", "/") + ".olean"
                    require(sum((Path(p) / module).is_file() for p in self.paths) == 1, name,
                            "Restore the selected direct Mathlib import in the approved inventory.")
            for name in [*(p["module"] for p in q["providers"]), "NyProbe", "NyProof", "NyUse", "NyReject"]:
                require(not any((Path(p) / (name + ".olean")).exists() or (Path(p) / name).exists()
                                for p in self.paths), name, "Use a module name distinct from installed packages.")


def _head(q, proof=False):
    modules = ["NyProof"] if proof else q["imports"]
    return "".join(f"import {m}\n" for m in modules) + "".join(f"open {n}\n" for n in q["opens"]) + "set_option autoImplicit false\n"


def _reader(folder, env):
    reader = proof_optional.Reader(folder, env.lean)
    require(os.pathsep not in str(folder), "scratch", "Use a private path without search separators.")
    reader.env["LEAN_PATH"] = os.pathsep.join([str(folder), *env.paths])
    intake_replay.write_observer(env, folder)
    return reader


def _compile(reader, module, text, cold):
    file = reader.path / (module + ".lean")
    require(not file.exists(), module, "Use an empty, unique private module.")
    file.write_bytes(text.encode())
    reader.invoke(module, reader.lean, *OPTIONS, "-o", module + ".olean", file.name, expected=b"")
    if not cold:
        return None
    reader.invoke(module, reader.lean.with_name("leanchecker"), "-v", module,
                  expected=f"replaying {module}\n".encode())
    raw = reader.observe(module)
    projected, proofs = intake_replay.compact(raw, module)
    direct, exports, edges = proof_optional.observation(module, projected)
    require(direct == ds.imports(text), module, "Reconcile all direct imports with the cold observer.")
    return dict(source=sha(text.encode()), imports=direct, exports=exports,
                kernel=module, edges=edges, values=proofs, observation=sha(raw))


class _Stream:
    """Line-delimited requests with a single deadline and bounded diagnostics."""

    def __init__(self, proc, seconds):
        self.proc = proc
        self.until = time.monotonic() + seconds
        self.buffer = b""

    def read(self):
        while b"\n" not in self.buffer:
            remaining = self.until - time.monotonic()
            if remaining <= 0 or not select.select([self.proc.stdout], [], [], remaining)[0]:
                raise TimeoutError("Lean wall timeout")
            part = os.read(self.proc.stdout.fileno(), 65536)
            if not part:
                raise EOFError(self.buffer[:512].decode(errors="replace"))
            self.buffer += part
            require(len(self.buffer) <= MIB, "probe", "Reduce the visible context or diagnostic.")
        line, self.buffer = self.buffer.split(b"\n", 1)
        if re.search(rb"^NyProbe\.lean:\d+:\d+: error: .{0,30}timeout.*heartbeats", line):
            raise TimeoutError(line[:512].decode(errors="replace"))
        require(line.startswith(b"NYE "), "probe", "Repair the probe or target. " + line[:350].decode(errors="replace"))
        return decode(line[4:], "probe")

    def step(self, command):
        try:
            self.proc.stdin.write(encode(command) + b"\n")
            self.proc.stdin.flush()
            return self.read()
        except (BrokenPipeError, TimeoutError, EOFError) as error:
            return dict(error=f"Stopped before branch response: {error}", terminal=True, cost=command["limit"])


def explore(q, approved, env):
    env.authorize(q, approved)
    with tempfile.TemporaryDirectory(prefix="ny-search-") as place:
        reader = _reader(Path(place), env)
        for p in q["providers"]:
            _compile(reader, p["module"], p["source"], False)
        src = "import Lean\n" + _head(q) + PROBE + "\ntheorem nyAnswer " + q["target"] + " := by nyProbe\n"
        (reader.path / "NyProbe.lean").write_bytes(src.encode())
        with subprocess.Popen([env.lean, "-j1", "-Dweak.cega.nativeCertificates=false",
                               "-DmaxHeartbeats=8000000", "NyProbe.lean"], cwd=place, env=reader.env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as proc:
            try:
                stream = _Stream(proc, q["budget"]["seconds"])
                initial = stream.read()["goals"]
                trace = ds.search(q, initial, stream.step)
                ds.inspect(trace, q)
                return trace
            finally:
                if proc.poll() is None:
                    proc.kill()
                proc.wait()


def mismatch(lines):
    """Accept one Lean mismatch on the changed use, never a timeout or a second error."""
    return (type(lines) is str and len(lines.encode()) <= MIB
            and len(re.findall(r"(?m)^.*?:\d+:\d+: error", lines)) == 1
            and re.match(r"^NyReject\.lean:\d+:\d+: error(?:\([^)]*\))?: (?:[Aa]pplication )?[Tt]ype mismatch\b",
                         lines) is not None)


def _rejection(reader, q, term):
    r = q["receiver"]
    header = _head(q, True)
    # A malformed target is not evidence that a well-formed stronger use was refused.
    level = 0
    for i, ch in enumerate(r["reject"]):
        if ch == ":" and level == 0:
            break
        level += int(ch in "({[⦃") - int(ch in ")}]⦄")
    else:
        raise ValueError("receiver.reject: NYE-SEARCH-02 missing result. Provide a complete type and rerun.")
    good = (header + "set_option linter.unusedVariables false in\ndef nyControl " + r["reject"][:i] +
            ": Prop := " + r["reject"][i + 1:] + "\n")
    check = reader.path / "NyReject.lean"
    check.write_bytes(good.encode())
    reader.invoke("reject.type", reader.lean, *OPTIONS, check.name, expected=b"")
    bad = header + "theorem nyDenied " + r["reject"] + " :=\n  " + term + "\n"
    check.write_bytes(bad.encode())
    result = subprocess.run([reader.lean, *OPTIONS, check.name], cwd=reader.path, env=reader.env,
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    lines = result.stdout.decode(errors="replace")
    require(result.returncode == 1 and not result.stderr and mismatch(lines),
            "receiver.reject", "Change just the receiving type so the same term fails by type mismatch. " + lines[:350])
    return dict(source=sha(bad.encode()), kind="type_mismatch", diagnostic=lines)


def sources(q, proof):
    lines = ["  " + line for tactic in proof for line in tactic.splitlines()]
    target = _head(q) + "theorem nyAnswer " + q["target"] + " := by\n" + "\n".join(lines) + "\n"
    use = q["receiver"]
    term = use["term"].replace("\n", "\n  ")
    receiver = _head(q, True) + "theorem nyReceived " + use["target"] + " :=\n  " + term + "\n"
    return target, receiver, term


def cold(q, proof, approved, env):
    """A trusted owner passes a locally generated or independently reviewed proof, never a JSON trace."""
    env.authorize(q, approved)
    require(type(proof) is list and 0 < len(proof) <= q["budget"]["depth"], "proof",
            "Give the complete reviewed branch within the depth limit.")
    for i, tactic in enumerate(proof):
        ds.source(tactic, f"proof[{i}]", 8192)
    target, receiver, term = sources(q, proof)
    with tempfile.TemporaryDirectory(prefix="ny-cold-") as place:
        reader = _reader(Path(place), env)
        seen, edges = {}, {}
        for name, text in [(p["module"], p["source"]) for p in q["providers"]] + [
                ("NyProof", target), ("NyUse", receiver)]:
            row = _compile(reader, name, text, True)
            require(not edges.keys() & row["edges"].keys(), name, "Resolve conflicting provider declarations.")
            edges.update(row["values"])
            seen[name] = row
        for module, root in (("NyProof", "nyAnswer"), ("NyUse", "nyReceived")):
            require(seen[module]["exports"].get(root, {}).get("kind") == "theorem", module,
                    "Supply a closed theorem with the required name.")
        for name, module in q.get("owners", {}).items():
            require(name in seen[module]["exports"], module, f"Restore the actual owner of {name}.")
        dependencies = proof_optional.dependencies(edges, "nyAnswer") - {"nyAnswer"}
        missing = set(q["requires"]) - dependencies
        require(not missing, "requires", f"Use every claimed dependency. Missing {sorted(missing)}.")
        require("nyAnswer" in proof_optional.dependencies(edges, "nyReceived") and
                "nyAnswer" not in q["receiver"]["target"], "receiver",
                "Apply the checked answer in the receiving proof.")
        refused = _rejection(reader, q, term)
        env.authorize(q, approved)
        return dict(schema="nyestack.discovery.receipt/1", request=key(q), approval=approved, pins=env.pins,
                    proof=proof, modules=seen, dependencies=sorted(dependencies), refusal=refused,
                    grants_reuse=False)


class ColdRefusal(ValueError):
    """Keep an inspectable candidate when an independent check fails."""

    def __init__(self, trace, summary, error):
        super().__init__(f"cold: NYE-SEARCH-03 unverified candidate. {error}")
        self.record = dict(status="held", stage="cold", trace=trace, summary=summary, receipt=None,
                           reason=str(self), grants_reuse=False)


def run(q, approved, env):
    trace = explore(q, approved, env)
    summary = ds.inspect(trace, q)
    try:
        result = None if trace["proof"] is None else cold(q, trace["proof"], approved, env)
    except (ValueError, OSError, EOFError, subprocess.TimeoutExpired) as error:
        raise ColdRefusal(trace, summary, error) from error
    return dict(trace=trace, summary=summary, receipt=result, grants_reuse=False)

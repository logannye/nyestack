"""Authenticate independent observations and bind reusable work to declared inputs."""

import base64
import fnmatch
import json
from pathlib import Path
import subprocess
import tempfile


NAMESPACE = "nyestack-observation-v1"
ED25519 = b"\0\0\0\x0bssh-ed25519\0\0\0\x20"


def validate(gate, observers, registry):
    issuers = {rule["issuer"] for item in registry.values()
               for checks in item["stages"].values() for rule in checks}
    gate["fields"](observers, issuers, "observers")
    keys = set()
    for issuer, config in observers.items():
        gate["fields"](config, ("key", "workflow"), issuer)
        gate["check_id"](config["workflow"], issuer + ".workflow")
        key = config["key"]
        gate["require"](isinstance(key, str) and len(key) == 68, issuer, "pin a base64 Ed25519 public key")
        blob = base64.b64decode(key, validate=True)
        gate["require"](blob.startswith(ED25519) and len(blob) == len(ED25519) + 32 and blob not in keys,
                        issuer, "give each independent issuer a distinct Ed25519 key")
        keys.add(blob)


def reuse_policy(gate, spec, stage, signed):
    policy = spec["reuse"]
    gate["require"](signed and stage == "merge" and spec["rule"]["kind"] in ("static", "bounded", "proof"),
                    "reuse", "limit reuse to signed deterministic merge observations")
    gate["fields"](policy, ("independent", "toolchain_sha256", "oracle_sha256"), "reuse")
    for field in ("toolchain_sha256", "oracle_sha256"):
        gate["check_digest"](policy[field], field)
    paths = policy["independent"]
    gate["require"](isinstance(paths, list) and len(paths) <= 32 and
                    all(isinstance(p, str) and p.isprintable() and 0 < len(p) <= 256 and
                        not set(p.split("/")) & {"", ".", ".."} and p not in ("*", "**") for p in paths),
                    "reuse.independent", "list at most 32 reviewed, unrelated path patterns or use []")


def inventory(gate, repo, candidate):
    listing = gate["git"](repo, "ls-tree", "-rz", "--full-tree", candidate, limit=16 * gate["LIMIT"])
    for item in listing.rstrip(b"\0").split(b"\0"):
        metadata, name = item.split(b"\t", 1)
        mode, kind, oid = metadata.decode("ascii").split()
        path = name.decode("utf-8")
        gate["require"](kind == "blob" and mode in ("100644", "100755") and path.isprintable(),
                        "reuse", "remove reuse for opaque dependencies or provide a regular tracked input")
        yield path, mode, oid


def prepare(gate, repo, identity, info, registry, stage, context, observers, graph):
    """Exclude only explicitly independent blobs outside the transitive provider footprint."""
    need = gate["require"]
    runs = context.get("runs")
    need(isinstance(runs, dict) and runs.keys() <= observers.keys(), "context.runs",
         "pin the authorized run and attempt for each selected observer")
    for name, run in runs.items():
        gate["fields"](run, ("id", "attempt"), name)
        gate["check_id"](run["id"], name + ".id")
        need(type(run["attempt"]) is int and run["attempt"] > 0, name, "pin a positive run attempt")
    info["observers"] = observers
    keys = info["reusable"] = {}
    files = None
    budget = 8_000_000
    for owner, contract in info["contracts"].items():
        for check in registry[owner]["stages"][stage]:
            issuer = check["issuer"]
            need(issuer in runs, issuer, "supply the authorized context.runs entry for this issuer")
            spec = contract["stages"][stage]["checks"][check["id"]]
            if "reuse" not in spec:
                continue
            if files is None:
                files = list(inventory(gate, repo, identity["candidate"]))
            dependencies = {owner}
            queue = [owner]
            while queue:
                unseen = set(graph[queue.pop()]) - dependencies
                queue.extend(unseen)
                dependencies.update(unseen)
            protected = {pat for key in dependencies for pat in registry[key]["paths"]}
            inputs = context.get("dependencies", {}).get("inputs", {})
            mandatory = {path for key in dependencies for path in inputs.get(key, [])}
            exclusions = spec["reuse"]["independent"]
            budget -= len(files) * (1 + len(protected) + len(exclusions))
            need(budget >= 0, "reuse", "reduce the selector inventory or disable reuse for this check")
            selected = [item for item in files if item[0] in mandatory or item[0].startswith(".nyestack/") or
                        not any(fnmatch.fnmatchcase(item[0], pat) for pat in exclusions) or
                        any(fnmatch.fnmatchcase(item[0], pat) for pat in protected)]
            # The current decision still binds the full subject, assignment, runs and plan.
            name = owner + "/" + check["id"]
            keys[name] = gate["canonical_sha"]([NAMESPACE, stage, name, identity["base"], selected, registry, info["registry_sha256"],
                info.get("dependency_inputs_sha256"), info["tools"], gate["sha"](Path(gate["__file__"]).read_bytes()),
                context["target"], context["config_sha256"]])


def verify_signature(gate, issuer, key, signature, raw):
    need = gate["require"]
    need(isinstance(signature, str) and signature.isascii() and len(signature) <= 2048, issuer,
         "supply an armored OpenSSH detached signature")
    with tempfile.TemporaryDirectory() as folder:
        allowed, sig = Path(folder) / "allowed", Path(folder) / "sig"
        allowed.write_text(f"{issuer} ssh-ed25519 {key}\n", encoding="ascii")
        sig.write_text(signature, encoding="ascii")
        result = subprocess.run(["ssh-keygen", "-Y", "verify", "-n", NAMESPACE, "-I", issuer,
                                 "-f", str(allowed), "-s", str(sig)], input=raw, capture_output=True, timeout=10)
        need(result.returncode == 0, issuer, "signature verification failed. Retrieve the authorized signed observation")


def authenticate(gate, plan, bundles):
    """Only synthesize current-plan receipts after validating the signed result and actual report."""
    info = plan["composition"]
    need, fields = gate["require"], gate["fields"]
    expected = {r["guarantee"] + "/" + r["check"]: r for r in plan["obligations"]}
    receipts, evidence, origins = [], [], {}
    need(len(expected) <= 256, "observers", "split signed plans into at most 256 checks")
    for raw in bundles:
        bundle = gate["load"](raw, "attestation")
        fields(bundle, ("statement", "signature", "report"), "attestation")
        row = bundle["statement"]
        fields(row, ("issuer", "workflow", "run", "guarantee", "check", "binding", "status",
                     "facts", "report_sha256"), "statement")
        for field in ("guarantee", "check", "issuer"):
            gate["check_id"](row[field], field)
        name = row["guarantee"] + "/" + row["check"]
        need(name in expected and name not in origins, name, "provide one signed result per selected check")
        rule = expected[name]
        issuer = rule["issuer"]
        config = info["observers"][issuer]
        binding = info["reusable"].get(name, plan["plan_sha256"])
        need(row["binding"] == binding and row["issuer"] == issuer and row["workflow"] == config["workflow"]
             and gate["canonical_sha"](row["run"]) == gate["canonical_sha"](plan["context"]["runs"][issuer]),
             name, "stale subject, workflow or run. Retrieve the assigned observation and attempt")
        data = json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")
        verify_signature(gate, issuer, config["key"], bundle["signature"], data)
        need(isinstance(bundle["report"], str), name, "include the base64 observation report")
        report = base64.b64decode(bundle["report"], validate=True)
        facts = row["facts"]
        need(report and gate["sha"](report) == row["report_sha256"] and isinstance(facts, dict)
             and facts.get("report_sha256", row["report_sha256"]) == row["report_sha256"],
             name, "retrieve the exact nonempty report bytes authenticated by the observer")
        spec = info["contracts"][row["guarantee"]]["stages"][plan["stage"]]["checks"][row["check"]]
        item = {**rule, "plan_sha256": plan["plan_sha256"]}
        obs = json.dumps({**item, "scope": spec["scope"], "kind": spec["rule"]["kind"], "facts": facts}).encode()
        receipts.append({**item, "version": 1, "status": row["status"], "evidence_sha256": gate["sha"](obs)})
        evidence.append(obs)
        origins[name] = {k: row[k] for k in ("issuer", "workflow", "run", "binding", "report_sha256")}
    return receipts, evidence, origins

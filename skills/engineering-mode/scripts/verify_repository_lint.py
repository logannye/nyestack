"""Run NyeStack's base-owned lint observation against a combined Git tree without executing it."""

import fnmatch
import hashlib
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
RULE = {"guarantee": "shipped-python-lint", "check": "all-shipped-python", "issuer": "nyestack-base-verifier"}
REQUIRED_PATHS = {"skills/*.py", "examples/*.py", ".nyestack/guarantees.json", ".github/workflows/skill-evidence.yml"}
MAX_FILES = 4096
MAX_TOTAL = 32 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def observe(repo, candidate):
    lint = run_path(str(HERE / "lint_source.py"))

    gate = run_path(str(HERE / "verification_gate.py"))

    def git(*args, limit=2 * 1024 * 1024):
        return gate["git"](repo, *args, limit=limit)

    policy = ".nyestack/guarantees.json"
    entry = git("ls-tree", "--full-tree", "-z", candidate, "--", policy)
    if not entry.startswith((b"100644 blob ", b"100755 blob ")):
        raise ValueError(f"{policy}: restore the regular policy file and rerun. Removing the policy would disable future planning.")
    next_policy = gate["validate_policy"](gate["load"](git("cat-file", "blob", f"{candidate}:{policy}"), policy))
    if RULE["guarantee"] not in next_policy:
        raise ValueError(f"{policy}: retain the enrolled {RULE['guarantee']} guarantee or coordinate retirement with its protected verifier.")
    registered = next_policy[RULE["guarantee"]]
    expected = {"id": RULE["check"], "issuer": RULE["issuer"]}
    if not (REQUIRED_PATHS <= set(registered["paths"]) and "enforce-lint-rules" in registered["skills"]
            and expected in registered["stages"].get("merge", [])):
        raise ValueError(f"{policy}: restore the enrolled Python selectors, lint skill and required merge check/issuer. "
                         "Coordinate any intentional retirement with a separately reviewed base-verifier update and rerun.")
    listing = git("ls-tree", "-r", "-z", "--full-tree", candidate, "--", "skills", "examples", limit=8 * 1024 * 1024)
    seen = {}
    total_bytes = 0
    for record in listing.split(b"\0"):
        if not record:
            continue
        meta, name = record.split(b"\t", 1)
        if not name.endswith(b".py"):
            continue
        path = lint["check_path"](name.decode("utf-8"))
        mode, kind, oid = meta.decode("ascii").split()
        if mode not in ("100644", "100755") or kind != "blob":
            raise ValueError(f"{path!r}: replace this nonregular Python path with inspectable source and rerun.")
        size = int(git("cat-file", "-s", oid))
        total_bytes += size
        if len(seen) >= MAX_FILES or size > lint["MAX_BYTES"] or total_bytes > MAX_TOTAL:
            raise ValueError(f"{path!r}: full-tree lint inventory exceeds a review bound. Split the input or review the protected limit and rerun.")
        data = git("cat-file", "blob", oid)
        findings = lint["diagnostics"](path, data)
        if findings:
            raise ValueError("\n".join(lint["render"](path, problem, repo) for problem in findings))
        seen[path] = digest(data)
    if not seen:
        raise ValueError("No shipped Python files found under skills/ or examples/. Check the inventory before authorizing an empty scan.")
    return {"files": seen, "rules": ["NYE000", "NYE001", "NYE002"]}


def coverage(repo, candidate, observed):
    """Cross-check inert candidate policy against the actual inventory and independent lint result."""
    gate = run_path(str(HERE / "verification_gate.py"))
    path = ".nyestack/skill-policy.json"
    policy = gate["composition"]()["document"](gate, repo, candidate, path)
    try:
        rules, strict = run_path(str(HERE / "skill_gate.py"))["validate_rules"](policy)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}. Repair the successor policy and rerun verification.") from exc
    if strict:
        raise ValueError(f"{path}: configure a trusted delivery log in the controller before requiring delivery.")
    if len(rules) > 256:
        raise ValueError(f"{path}: restore the source rules and recheck the inventory")
    selectors = {}
    for row in rules:
        gate["array"](row["paths"], path, 128)
        for pattern in row["paths"]:
            if not isinstance(pattern, str) or not 0 < len(pattern) <= 512:
                raise ValueError(f"{path}: supply bounded, nonempty selector strings")
            selectors.setdefault((row["skill"], row["check"]), []).append(pattern)
    listing = gate["git"](repo, "ls-tree", "-rlz", "--full-tree", candidate, "--", "skills", "examples",
                          limit=8 * 1024 * 1024)
    if listing.count(b"\0") * sum(map(len, selectors.values())) > 4_000_000:
        raise ValueError(f"{path}: split the inventory or reduce redundant selectors and retry coverage")
    missing_guides = {row["skill"] for row in rules}
    manifest = gate["composition"]()["document"](gate, repo, candidate, gate["POLICY"])
    for guarantee in gate["validate_policy"](manifest).values():
        missing_guides.update(guarantee["skills"])
    inventory = {}
    totals = {"skills": 0, "examples": 0}
    for item in listing.split(b"\0"):
        if not item:
            continue
        raw, encoded = item.split(b"\t", 1)
        mode, kind, oid, size = raw.decode("ascii").split()
        name = encoded.decode("utf-8")
        suffix = Path(name).suffix
        issue = f"{name!r}: NYE-COVERAGE-001"
        if mode not in ("100644", "100755") or kind != "blob" or not name.isprintable():
            raise ValueError(f"{issue} opaque shipped input. Use a regular file and rerun the protected verifier.")
        if name.startswith("skills/") and name.endswith("/SKILL.md") and name.count("/") == 2 and int(size):
            missing_guides.discard(name.split("/")[1])
        if suffix in (".md", ".csv", ".json", ".txt", ".yaml", ".sha256") and mode == "100644":
            continue
        required = {
            ".py": [("enforce-lint-rules", "python-lint")],
            ".lean": [("enforce-lint-rules", "handoff"), ("verify-contracts", "handoff")],
            ".tla": [("enforce-lint-rules", "handoff"), ("verify-protocol", "handoff")],
            ".cfg": [("verify-protocol", "handoff")],
        }.get(suffix)
        if not required:
            raise ValueError(f"{issue} unclassified shipped input. Register an observer for this format "
                             "in the trusted controller and rerun the protected verifier.")
        for skill, check in required:
            if not any(fnmatch.fnmatchcase(name, pat) for pat in selectors.get((skill, check), [])):
                raise ValueError(f"{issue} missing {skill}/{check}. Restore its selector in {path} so future "
                                 "changes get checked. Recheck with verify_repository_lint.py.")
        if suffix == ".py":
            inventory[name] = oid
            totals[name.split("/", 1)[0]] += int(size)
    if missing_guides:
        raise ValueError(f"{path}: NYE-COVERAGE-003 no installed guide for {sorted(missing_guides)!r}. "
                         "Repair the policy names or restore the tracked SKILL.md files and rerun verification.")
    if inventory.keys() != observed["files"].keys():
        raise ValueError("NYE-COVERAGE-002: lint and shipped Python paths differ. Reconcile both inventories and rerun.")
    report = {"policy": gate["canonical_sha"](policy), "listing": digest(listing), "python": inventory}
    return {"classified-paths": {"report_sha256": gate["canonical_sha"](report)},
            "lint-bytes": {"unit": "bytes", "phases": {"merge": totals}}}


def main():
    parser_type = run_path(str(Path(__file__).resolve().with_name("gate_arguments.py")))["GateParser"]
    parser = parser_type(description=__doc__)
    for name in ("base", "head", "candidate", "target"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        context = tmp / "context.json"
        config_files = ["gate_arguments.py", "lint_source.py", "skill_gate.py", "verification_gate.py", Path(__file__).name]
        migration = run_path(str(HERE / "successor.py"))
        inventory_fact, future, approval = None, False, {}
        marker = migration["CAPS"]["CONTRACTS"]
        base = migration["INV"]["read_tree"](args.repo, args.base, marker)[1]
        if marker in base:
            approval, inventory_fact, future = migration["inspect"](args.repo, args.base, args.candidate)
            config_files.extend(["successor.py", "inventory.py", "formal.py", "registry.py",
                                 "science.py", "capabilities.py"])
        configs = {name: digest((HERE / name).read_bytes()) for name in config_files}
        context.write_text(json.dumps({**approval, "target": args.target, "generation": 1,
                                      "config_sha256": digest(json.dumps(configs, sort_keys=True).encode())}))
        common = ["--repo", str(args.repo), "--base", args.base, "--head", args.head,
                  "--candidate", args.candidate, "--stage", "merge", "--context", str(context)]
        cli = [sys.executable, "-I", "-B", str(HERE / "verification_gate.py")]
        plan = json.loads(subprocess.check_output([*cli, "plan", *common], timeout=120))
        obligations = plan["obligations"]
        if not obligations:
            verdict = subprocess.run([*cli, "verify", *common], capture_output=True, text=True, timeout=120)
            if verdict.returncode != 3 or json.loads(verdict.stdout)["verdict"] != "not-applicable":
                raise ValueError("The expected out-of-scope decision was not confirmed. Inspect the trusted plan and verifier.")
            print("Not applicable for the configured paths on this candidate.", plan["plan_sha256"])
            return
        enrolled = "composition" in plan
        supported = [RULE]
        if enrolled:
            group = plan["composition"]["contracts"]["source-coverage"]["stages"]["merge"]
            checks = set(group["checks"])
            expected = {"classified-paths", "lint-bytes"}
            if migration["REQUIRED"] in checks:
                if not future or not inventory_fact:
                    raise ValueError("Missing trusted resource observation. Restore the controller and rerun.")
                expected.add(migration["REQUIRED"])
            if checks != expected:
                raise ValueError("Unsupported verifier obligations. Install independent observation before enrollment.")
            supported.extend({"guarantee": "source-coverage", "check": name, "issuer": RULE["issuer"]}
                             for name in sorted(expected))
        if obligations != supported:
            raise ValueError(f"Unsupported verifier obligations {obligations!r}. Configure their independent observation before merging.")
        observed = observe(args.repo, args.candidate)
        raw = json.dumps(observed, sort_keys=True).encode()
        facts = {"all-shipped-python": {"report_sha256": digest(raw)}}
        if enrolled:
            facts.update(coverage(args.repo, args.candidate, observed))
            if inventory_fact:
                facts[migration["REQUIRED"]] = inventory_fact
        flags = []
        for index, rule in enumerate(obligations):
            evidence = raw
            if enrolled:
                spec = plan["composition"]["contracts"][rule["guarantee"]]["stages"]["merge"]["checks"][rule["check"]]
                evidence = json.dumps({**rule, "plan_sha256": plan["plan_sha256"], "scope": spec["scope"],
                                       "kind": spec["rule"]["kind"], "facts": facts[rule["check"]]}, sort_keys=True).encode()
                obs = tmp / f"obs-{index}.json"
                obs.write_bytes(evidence)
                flags.extend(["--evidence", str(obs)])
            receipt = tmp / f"receipt-{index}.json"
            receipt.write_text(json.dumps({**rule, "version": 1, "status": "pass",
                                           "plan_sha256": plan["plan_sha256"], "evidence_sha256": digest(evidence)}))
            flags.extend(["--receipt", str(receipt)])
        result = subprocess.run([*cli, "verify", *common, *flags], text=True, stdout=subprocess.PIPE, timeout=120)
        if result.returncode:
            raise ValueError(f"Inspect failed observation and rerun the trusted verifier. {result.stdout}")
        checked = json.loads(result.stdout)
        if checked["verdict"] != "pass" or checked["plan_sha256"] != plan["plan_sha256"]:
            raise ValueError("The trusted decision did not accept the observation. Inspect the plan and rerun.")
        print(json.dumps({**checked, "candidate": args.candidate, "files_checked": len(observed["files"]),
                          "evidence_sha256": digest(raw), "check": RULE["check"],
                          "resource_inventory": inventory_fact, "approved_transition": approval}, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, TypeError, ValueError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        sys.exit(f"NyeStack repository verification held: {exc}")

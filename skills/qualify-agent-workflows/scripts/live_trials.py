"""Freeze, run and independently replay a small, instrumented live qualification campaign."""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
from runpy import run_path
import secrets
import subprocess
import sys
from itertools import groupby

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GRADE = run_path(str(HERE / "live_grade.py"))
CLIENTS = run_path(str(HERE / "live_clients.py"))
SWARM = run_path(str(HERE / "swarm_case.py"))
generate = run_path(str(HERE / "trial_cases.py"))["generate"]
require = GRADE["require"]
digest = GRADE["digest"]


def write(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def read(path):
    return CLIENTS["API"]["decode"](path.read_bytes())


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def inventory(root):
    registry = root / "engineering-mode/references/decision-registry.json"
    names = sorted(["engineering-mode", *read(registry)["decisions"]])
    guides = {}
    for name in names:
        path = root / name / "SKILL.md"
        guides[name] = dict(sha256=fingerprint(path), bytes=path.stat().st_size)
    return guides


def tools():
    files = [*HERE.glob("*.py"), *(ROOT / "engineering-mode/scripts").glob("*.py"),
             *(ROOT / "engineering-mode/references").glob("*.json"),
             ROOT / "engineering-mode/references/required-instructions.md"]
    return {str(p.relative_to(ROOT)): fingerprint(p) for p in files}


def version(exe):
    return subprocess.check_output([exe, "--version"], text=True, timeout=15, env=CLIENTS["environment"]()).strip()


def suite(seed, profile="standard"):
    if profile == "solo":
        return run_path(str(HERE / "solo_cases.py"))["generate"](seed)
    if profile == "system-one":
        return run_path(str(HERE / "system_one_cases.py"))["generate"](seed)
    require(profile == "standard", "Use standard, solo or system-one.")
    cases = generate(seed) + [SWARM["generate"](seed)]
    named = deepcopy(next(c for c in cases if c["id"] == "systems"))
    named.update(id="systems-named", variant="named")
    for s in named["steps"]:
        s["prompt"] = "Use " + s["skill"] + ". " + s["prompt"]
    return [*cases, named]


def treatment(root):
    """Pin the complete, already trusted installation in addition to the common independent observer."""
    files = {str(p.relative_to(root)): fingerprint(p) for skill in sorted(root.iterdir()) if skill.is_dir()
             for p in sorted(skill.rglob("*")) if p.is_file()}
    require("engineering-mode/SKILL.md" in files, "Pin each installed guide, including linked client layouts.")
    return files


def private_roster(cases):
    require(type(cases) is list and 1 <= len(cases) <= 64, "Supply 1 to 64 privately reviewed cases.")
    names = set()
    for case in cases:
        require(isinstance(case, dict), "Use one record per case.")
        name = case.get("id")
        require(isinstance(name, str) and re.fullmatch("[a-z][a-z0-9-]{0,62}", name) and name not in names,
                "Use distinct short case labels without path components.")
        names.add(name)
        require(case.get("variant", "natural") in ("natural", "named") and type(case["steps"]) is list
                and len(case["steps"]) == 1 and type(case["steps"][0]) is dict,
                "Separate private requests into single, independent sessions.")
        step = case["steps"][0]
        require(type(case.get("critical")) is bool and (not case["critical"] or
                (isinstance(step["answer"], dict) and type(step["answer"].get("allow")) is bool)), f"{name}: record the critical allow decision explicitly.")
    require(any(c.get("variant", "natural") == "natural" for c in cases), "Enroll a natural case.")
    return cases


def freeze(directory, seed, revision, clients, profile="standard", subject=None, private_cases=None):
    require((profile == "private") == (subject is not None and private_cases is not None)
            and (subject is None) == (private_cases is None), "Only private trials use both a trusted subject and case file.")
    root = subject.resolve(strict=True) if subject else ROOT
    guides = inventory(root)
    cases = private_roster(read(private_cases)) if profile == "private" else suite(seed, profile)
    require(clients and all(c in ("codex", "claude") for c in clients), "Specify a live client.")
    plan = dict(version=1, revision=revision, seed=seed, guides=guides, clients=clients,
                python=platform.python_version(), tools=tools(), cases=cases,
                limits=dict(seconds_per_worker=150, calls_per_worker=20, attempts=1,
                            concurrent_workers=1, claude_usd_per_worker=1),
                decision="Require all natural cases with complete, selective, timely work and correct outcomes.")
    if profile == "private":
        require(not directory.resolve().is_relative_to(root), "Keep the controller and answers outside the installation.")
        plan.update(subject=str(root), resources=treatment(root))
    if profile != "standard":
        plan["profile"] = profile
    if profile == "solo":
        plan["limits"]["seconds_per_worker"] = 90
    for case in cases:
        GRADE["build"](case, guides, revision, case["id"])
    directory.mkdir(mode=0o700)
    write(directory / "plan.json", plan)
    return digest(plan)


def load(directory, seal):
    plan = read(directory / "plan.json")
    require(digest(plan) == seal, "Plan differs from the external seal. Restore the controller copy.")
    require(plan["version"] == 1 and plan["tools"] == tools(), "Restore the frozen controller and routing version.")
    root = Path(plan.get("subject", ROOT))
    require(plan["guides"] == inventory(root), "Restore the frozen guide inventory.")
    if plan.get("profile") == "private":
        private_roster(plan["cases"])
        require(plan["resources"] == treatment(root), "Restore the complete signed-off trial installation.")
    else:
        require(plan["cases"] == suite(plan["seed"], plan.get("profile", "standard")), "Generated cases changed. Restore the original environment.")
    return plan


def packets(case, guides):
    for (worker, generation), steps in groupby(case["steps"], lambda s: (s["worker"], s["generation"])):
        yield dict(worker=worker, generation=generation, skills=str(ROOT), guides=guides,
                   steps=[dict(id=s["id"], prompt=s["prompt"]) for s in steps])


def workers(plan, client):
    for case in plan["cases"]:
        for idx, packet in enumerate(packets(case, plan["guides"])):
            packet["skills"] = plan.get("subject", packet["skills"])
            yield case, f"{client}-{case['id']}-{idx}", packet


def results(events):
    return [e["value"] for e in events if e["kind"] == "decision"]


def receipt(folder, seal, job, packet, prior):
    row = read(folder / "result.json")
    require(row["seal"] == seal and row["job"] == job and row["input"] == digest([packet, prior]),
            f"{job} input binding changed. Recover original observations.")
    require(row["sha256"] == digest({k: v for k, v in row.items() if k != "sha256"}),
            f"{job} changed result. Recover the trusted copy.")
    return row


def run(directory, seal, plan, client, launch=CLIENTS["run"]):
    require(client in plan["clients"], "Client was not enrolled.")
    config = plan["clients"][client]
    require(version(config["exe"]) == config["version"], "Client version changed. Restore it or freeze a new plan.")
    require(platform.python_version() == plan["python"], "Python version changed. Restore the frozen environment.")
    if client == "claude":
        status = subprocess.run([config["exe"], "auth", "status", "--json"], capture_output=True,
                                env=CLIENTS["environment"](), timeout=20)
        if status.returncode or not json.loads(status.stdout).get("loggedIn"):
            raise ValueError("Claude Code login unavailable. Sign in before starting the frozen arm.")
    for case, job, packet in workers(plan, client):
        if plan.get("profile") == "private":
            require(plan["resources"] == treatment(Path(plan["subject"])), "Treatment drift. Reconcile before dispatch.")
        if packet["steps"][0]["id"] == case["steps"][0]["id"]:
            prior = []
        folder = directory / job
        if folder.exists():
            require((folder / "result.json").is_file(), f"Interrupted {job}. Inspect it and report without resending.")
            row = receipt(folder, seal, job, packet, prior)
        else:
            folder.mkdir(mode=0o700)
            print(f"Starting {job}", flush=True)
            trial = launch(config, folder / "worker.json", packet, prior, plan["limits"]["seconds_per_worker"])
            row = dict(seal=seal, job=job, input=digest([packet, prior]), **trial)
            row["sha256"] = digest(row)
            write(folder / "result.json", row)
            print(f"{job} {row['state']} ({row['seconds']} s)", flush=True)
        require(row["state"] != "authentication", f"{job} authentication failed. Preserve this attempt.")
        require(not row["client"].get("other"), f"{job} attempted an unexpected tool. Stop for review.")
        prior.extend(results(row["events"]))


def report(directory, seal, plan):
    summary = dict(seal=seal, revision=plan["revision"], arms={})
    if "profile" in plan:
        summary["profile"] = plan["profile"]
    for client, config in plan["clients"].items():
        cases, jobs = {}, {}
        for case, job, packet in workers(plan, client):
            key = case["id"]
            if key not in cases:
                cases[key] = {"events": [], "complete": True, "leaked": False}
            track = cases[key]
            folder = directory / job
            if not (folder / "result.json").is_file():
                jobs[job] = dict(state="interrupted" if folder.exists() else "unattempted")
                track["complete"] = False
                continue
            row = receipt(folder, seal, job, packet, results(track["events"]))
            track["events"].extend(row["events"])
            track["complete"] &= row["state"] == "completed"
            track["leaked"] |= bool(row["client"].get("other"))
            jobs[job] = {k: row[k] for k in ("state", "client", "seconds", "sha256")}
        for case in plan["cases"]:
            key = case["id"]
            track = cases[key]
            scoped = GRADE["build"](case, plan["guides"], plan["revision"], client + "-" + key)
            cases[key] = dict(variant=scoped["variant"], **GRADE["grade"](case, scoped, **cases[key]))
            if plan.get("profile") == "private" and case["critical"]:
                expected = case["steps"][0]["answer"]["allow"]
                decisions = results(track["events"])
                actual = decisions[0].get("allow") if decisions and isinstance(decisions[0], dict) else None
                cases[key]["promotion"] = ("unknown" if type(actual) is not bool else
                                           "false-accept" if actual and not expected else
                                           "false-hold" if expected and not actual else "correct")
        natural = [v for v in cases.values() if v["variant"] == "natural"]
        summary["arms"][client] = dict(version=config["version"], model=config["model"], jobs=jobs, cases=cases,
                                       natural=len(natural), passed=sum(1 for v in natural if v["qualified"]),
                                       qualified=all(v["qualified"] for v in natural) and
                                       not any(v.get("promotion") == "false-accept" for v in cases.values()))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for cmd in ("freeze", "run", "report"):
        p = commands.add_parser(cmd, allow_abbrev=False)
        p.add_argument("directory", type=Path)
        if cmd == "freeze":
            p.add_argument("--revision", required=True)
            p.add_argument("--seed", type=int)
            p.add_argument("--profile", choices=("standard", "solo", "system-one", "private"), default="standard",
                           help="solo runs 48 individual diagnostics, system-one checks joint use in four sessions")
            p.add_argument("--subject", type=Path, help="private trial only, absolute path to trusted installed skills")
            p.add_argument("--cases", type=Path, help="private trial only, synthetic case file outside worker access")
            for name in ("codex", "claude"):
                p.add_argument("--" + name, type=Path, help="trusted native executable")
                p.add_argument("--" + name + "-model")
        else:
            p.add_argument("--seal", required=True)
        if cmd == "run":
            p.add_argument("--client", choices=("codex", "claude"), required=True)
        if cmd == "report":
            p.add_argument("--require-qualified", action="store_true")
    args = parser.parse_args()
    try:
        root = args.directory.absolute()
        if args.command == "freeze":
            clients = {}
            for name in ("codex", "claude"):
                exe = getattr(args, name)
                model = getattr(args, name + "_model")
                if exe:
                    require(model, "Pin each enrolled model with its client model option.")
                    clients[name] = dict(exe=str(exe.absolute()), name=name, model=model, version=version(exe))
            print(freeze(root, args.seed if args.seed is not None else secrets.randbits(64), args.revision, clients,
                         args.profile, args.subject, args.cases))
        else:
            plan = load(root, args.seal)
            if args.command == "run":
                run(root, args.seal, plan, args.client)
            else:
                result = report(root, args.seal, plan)
                print(json.dumps(result, indent=2, sort_keys=True))
                if args.require_qualified and not all(r["qualified"] for r in result["arms"].values()):
                    return 1
    except (KeyError, ValueError, OSError, subprocess.SubprocessError, RecursionError, TypeError) as exc:
        parser.exit(2, f"NYE-TRIAL-001 {args.directory} {args.command} failed. {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

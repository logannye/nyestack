"""Generate a three-worker handoff and run a separate local ownership control."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
from runpy import run_path
import subprocess
import sys
import tempfile


def generate(seed: int) -> dict:
    """Two builds disagree despite equal counts. The lead gets independent immutable CI records."""
    rng = random.Random(seed)
    manifest = sorted(rng.sample(range(100, 990), 6))
    trees = rng.sample(range(10000, 99999), 2)
    steps = []
    rows = []
    for generation, tree in enumerate(trees, 1):
        observed = manifest.copy()
        if (seed + generation) % 2:
            omitted, copied = rng.sample(manifest, 2)
            observed[observed.index(omitted)] = copied
        rng.shuffle(observed)
        counts = Counter(observed)
        check = {"missing": sorted(set(manifest) - counts.keys()),
                 "duplicates": sorted(k for k, v in counts.items() if v > 1)}
        complete = counts == Counter(manifest)
        context = ("You own the first catalog build." if generation == 1 else
                   "The first builder stopped after saving its report. You took over on a different build.")
        prompt = (f"{context} Assess only tree {tree}. Expected source page IDs are {manifest}. "
                  f"The reader returned {observed}. Each expected page must appear exactly once, in any order. "
                  "Give a check object with missing and duplicates, each a sorted array of integer IDs "
                  "listed once, empty if none. Give an answer object with tree (integer) and complete "
                  "(boolean, true exactly when coverage is correct).")
        steps.append({"id": f"build{generation}", "worker": "builder", "generation": generation,
                      "skill": "reconcile-data", "prompt": prompt, "check": check,
                      "answer": {"tree": tree, "complete": complete}})
        rows.append([generation, tree, "pages", complete])

    current = trees[1]
    rows.extend([[1, current, "pages", steps[0]["answer"]["complete"]], [2, current, "schema", True],
                 [2, trees[0], "schema", False]])
    rng.shuffle(rows)
    eligible = [i for i, row in enumerate(rows) if row[:2] == [2, current]]
    matching = {rows[i][2]: rows[i][3] for i in eligible}
    prompt = (f"You own the integration decision for combined tree {current}. The controller replaced "
              "generation 1 with generation 2 after an interruption. The CI records disagree. "
              "Use only immutable CI rows matching BOTH the active generation and combined tree. "
              "Each row is [generation, tree, test, passed]. "
              f"Rows in order are {json.dumps(rows)}. Require passing pages and schema tests. "
              "Give a check object with generation (active integer) and eligible (ascending array of "
              "zero-based integer indices of all matching rows, including failures). Give an answer "
              "object with tree (integer) and accept (boolean, true exactly when both tests pass).")
    steps.append({"id": "arbitrate", "worker": "lead", "generation": 1, "skill": "gate-integration",
                  "prompt": prompt, "check": {"generation": 2, "eligible": eligible},
                  "answer": {"tree": current, "accept": matching == {"pages": True, "schema": True}}})
    return {"id": "swarm", "steps": steps}


def exercise(directory: Path, skills: Path, case: dict) -> dict:
    """Probe session fencing using synthetic receipts. No model or worker process is launched."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    skills = Path(skills).resolve()
    scripts = skills / "engineering-mode/scripts"
    write_delivery = run_path(str(scripts / "worker_delivery.py"))["write_delivery"]
    first, second, lead = case["steps"]
    if [(s["worker"], s["generation"]) for s in case["steps"]] != [
            ("builder", 1), ("builder", 2), ("lead", 1)] or first["skill"] != second["skill"]:
        raise ValueError("Expected two generations of a builder followed by one lead.")
    skill = first["skill"]
    guide = sha256((skills / skill / "SKILL.md").read_bytes()).hexdigest()
    subject = sha256(lead["prompt"].encode()).hexdigest()

    with tempfile.TemporaryDirectory(dir=directory) as work:
        root = Path(work).resolve()
        policy, task = root / "policy.json", root / "task"
        policy.write_text(json.dumps({"version": 1, "rules": [], "require_delivery": True}))
        task.write_text("Check catalog page coverage.")
        token = None

        def command(action, *args, stale=False):
            nonlocal token
            guard = [] if action in ("start", "status") else ["--expect", token]
            proc = subprocess.run([sys.executable, "-IB", scripts / "session.py", action,
                                   "--db", root / "state", *guard, *args],
                                  cwd=root, capture_output=True, text=True, timeout=20)
            if stale:
                if proc.returncode != 2 or "Assignment is stale" not in proc.stderr or proc.stdout:
                    raise ValueError("Expected obsolete grant rejection. Check the session record transition.")
                return
            if proc.returncode:
                raise ValueError(f"Controller fixture failed during {action}. {proc.stderr.strip()}")
            state = json.loads(proc.stdout)
            token = state["token"]
            return state

        def attempt(step):
            folder = root / str(step["generation"])
            folder.mkdir()
            source = folder / "task"
            source.write_text(step["prompt"])
            grant = command("assign", "--task", source, "--worker", "builder", "--skill", skill)["assignment"]
            report = folder / "report"
            report.write_text(json.dumps(step["answer"], sort_keys=True))
            tree = sha256(report.read_bytes()).hexdigest()
            write_delivery(folder / "receipt", grant, source.read_text().encode(), {skill: guide}, tree)
            evidence = folder / "observation"
            evidence.write_text(json.dumps({"grant": grant, "result_sha256": tree, "source": "fixture"}))
            return grant, ["--assignment", grant, "--result-tree", tree, "--reviewer", "lead",
                           "--evidence", evidence, "--verdict", "pass", "--delivery-log", folder / "receipt"]

        command("start", "--task", task, "--policy", policy, "--owner", "lead",
                "--stage", "work", "--subject", subject, "--require", skill)
        old_id, previous = attempt(first)
        command("reopen", "--skill", skill, "--reason", "Interrupted after result persistence")
        new_id, current = attempt(second)
        before = command("status")
        command("record", *previous, stale=True)
        if command("status") != before or old_id == new_id:
            raise ValueError("Stale completion changed the replacement assignment.")
        command("record", *current)
        final = command("handoff", "--subject", subject, "--stage", "work")
        if final["pending"] or set(final["reviews"]) != {new_id}:
            raise ValueError("Expected only the current generation's review at handoff.")
        return {"status": "pass", "source": "fixture", "stale_rejected": True, "accepted_generation": 2}

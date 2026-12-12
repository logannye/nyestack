"""Recompute a paired two-model, two-scaffold study from fixed-budget attempts."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def require(condition, where, remedy):
    if not condition:
        raise ValueError(f"{where}: {remedy}")


class ObjectPairs(list):
    """Keep JSON objects distinct from arrays until duplicate keys have been checked."""


def unique(value, path):
    if isinstance(value, ObjectPairs):
        result = {}
        for name, child in value:
            location = f"{path}[{ascii(name)}]"
            require(name not in result, location, "duplicate JSON key hides a record. Recover the unique source entry.")
            result[name] = unique(child, location)
        return result
    if isinstance(value, list):
        return [unique(item, f"{path}[{i}]") for i, item in enumerate(value)]
    return value


def load(path):
    data = path.read_bytes()
    try:
        raw = json.loads(data.decode("utf-8"), object_pairs_hook=ObjectPairs)
        return unique(raw, path.name), sha256(data).hexdigest()
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{path}: repair the UTF-8 JSON. {exc}") from exc


def roster(obj, expected, where):
    require(isinstance(obj, dict), where, "supply an object keyed by the frozen IDs.")
    missing = sorted(set(expected) - obj.keys())
    extra = sorted(obj.keys() - set(expected))
    require(not missing and not extra, where,
            f"missing {missing}, unexpected {extra}. Reconcile the complete roster before scoring.")


def identifier(value, where):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value),
            where, "use a stable ASCII label starting with a letter or digit.")


def validate(plan):
    roster(plan, ["version", "models", "scaffolds", "k", "answers"], "plan")
    require(type(plan["version"]) is int and plan["version"] == 1, "version", "supply a version 1 plan.")
    for axis in ("models", "scaffolds"):
        pair = plan[axis]
        require(isinstance(pair, list) and len(pair) == 2 and pair[0] != pair[1],
                axis, "supply distinct reference and replacement IDs in that order.")
        for key in pair:
            identifier(key, axis)
    require(type(plan["k"]) is int and plan["k"] > 0, "k", "freeze a positive integer attempt count.")
    answers = plan["answers"]
    require(isinstance(answers, dict) and answers, "answers", "supply the independent key for every task.")
    for task, label in answers.items():
        identifier(task, "answers")
        identifier(label, f"answers.{task}")


def score(row, expected, k, path):
    roster(row, ["outputs", "selected", "judge"], path)
    outputs = row["outputs"]
    require(isinstance(outputs, list) and len(outputs) == k, path,
            f"expected {k} attempts. Restore all slots including documented failures.")
    for i, value in enumerate(outputs):
        if value is not None:
            identifier(value, f"{path}.outputs[{i}]")
    chosen = row["selected"]
    judge = row["judge"]
    require(type(judge) is bool, path + ".judge", "supply the observed boolean verdict for the returned answer.")
    if chosen is None:
        require(not judge, path, "an abstention must receive no credit under this protocol. Check the record.")
        delivered = False
    else:
        require(type(chosen) is int and 1 <= chosen <= k and outputs[chosen - 1] is not None,
                path + ".selected", "identify the returned nonfailed attempt from 1 to k, or null for abstention.")
        delivered = outputs[chosen - 1] == expected
    hits = outputs.count(expected)
    return {
        "first": outputs[0] == expected, "any": hits > 0, "all": hits == k,
        "correct_attempts": hits, "failed_attempts": outputs.count(None),
        "delivered": delivered, "missed_available": hits > 0 and not delivered,
        "abstentions": chosen is None, "judge_accepts": judge,
        "false_accepts": judge and not delivered, "false_rejects": delivered and not judge,
    }


def paired(old, new):
    wins = sorted(new - old)
    losses = sorted(old - new)
    return {"wins": wins, "losses": losses, "net_tasks": len(wins) - len(losses)}


def replay(plan, digest, record, log_digest):
    roster(record, ["plan_sha256", "runs"], "record")
    require(record["plan_sha256"] == digest, "plan_sha256",
            "different plan. Recover the frozen plan and its matching run log.")
    runs = record["runs"]
    models, scaffolds, answers = plan["models"], plan["scaffolds"], plan["answers"]
    roster(runs, models, "runs")
    cells, solved = {}, {}
    for model in models:
        roster(runs[model], scaffolds, model)
        cells[model] = {}
        for scaffold in scaffolds:
            rows = runs[model][scaffold]
            path = f"runs/{model}/{scaffold}"
            roster(rows, answers, path)
            totals, correct = {}, set()
            for task, expected in answers.items():
                outcome = score(rows[task], expected, plan["k"], path + "/" + task)
                for metric, value in outcome.items():
                    totals[metric] = totals.get(metric, 0) + value
                if outcome["delivered"]:
                    correct.add(task)
            cells[model][scaffold] = totals
            solved[model, scaffold] = correct

    a, b = models
    x, y = scaffolds
    by_scaffold = {s: paired(solved[a, s], solved[b, s]) for s in scaffolds}
    by_model = {m: paired(solved[m, x], solved[m, y]) for m in models}
    return {
        "plan_sha256": digest, "record_sha256": log_digest,
        "models": models, "scaffolds": scaffolds, "tasks_per_cell": len(answers),
        "attempts_per_cell": plan["k"] * len(answers), "counts": cells,
        "model_changes": by_scaffold, "scaffold_changes": by_model,
        "interaction_net_tasks": by_scaffold[y]["net_tasks"] - by_scaffold[x]["net_tasks"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="frozen version 1 plan and independent answer key")
    parser.add_argument("record", type=Path, nargs="?", help="complete run log. Omit to print the plan hash only")
    args = parser.parse_args()
    try:
        plan, digest = load(args.plan)
        validate(plan)
        result = {"plan_sha256": digest}
        if args.record is not None:
            result = replay(plan, digest, *load(args.record))
    except (OSError, ValueError) as exc:
        print(f"Cannot score {args.record or args.plan}. {exc} Correct the source and rerun replay.py.", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

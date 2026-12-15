"""Find a short implication chain and emit a candidate for formalize-mathematics to replay."""

import argparse
from collections import defaultdict, deque
import json
from pathlib import Path
import re
import sys


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate {key}, keep one field")
        result[key] = value
    return result


def atom(value):
    return isinstance(value, str) and re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,31}", value)


def arrow(value):
    return (isinstance(value, list) and len(value) == 3 and value[0] == "imp"
            and atom(value[1]) and atom(value[2]))


def search(problem, depth):
    if not isinstance(problem, dict) or problem.keys() != {"premises", "goal"}:
        raise ValueError("expected precisely premises and goal")
    premises, goal = problem["premises"], problem["goal"]
    if not isinstance(premises, list) or len(premises) > 64 or not (atom(goal) or arrow(goal)):
        raise ValueError("use up to 64 premises and an atom or implication between atoms as goal")
    paths = {}
    edges = defaultdict(list)
    for index, prop in enumerate(premises):
        if atom(prop):
            paths.setdefault(prop, ["hyp", index])
        elif arrow(prop):
            edges[prop[1]].append((index, prop[2]))
        else:
            raise ValueError(f"premises[{index}] must be an atom or implication between atoms")
    if goal in premises:
        return {"proof": ["hyp", premises.index(goal)]}
    if arrow(goal):
        paths.setdefault(goal[1], ["hyp", len(premises)])
    target = goal[2] if arrow(goal) else goal
    queue = deque((p, 0) for p in paths)
    while queue:
        name, length = queue.popleft()
        if name == target:
            term = paths[name]
            return {"proof": ["intro", goal[1], term] if arrow(goal) else term}
        if length < depth:
            for index, dest in edges[name]:
                if dest not in paths:
                    paths[dest] = ["apply", ["hyp", index], paths[name]]
                    queue.append((dest, length + 1))
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("problem", type=Path)
    parser.add_argument("--depth", type=int, default=12, help="maximum applications, 0 through 39")
    args = parser.parse_args()
    if not 0 <= args.depth <= 39:
        parser.error("use depth 0 through 39 to stay within replay limits")
    try:
        with args.problem.open("rb") as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError("limit input to 65536 bytes")
        problem = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        result = search(problem, args.depth)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"{args.problem}: {exc}. Correct the problem and rerun search.py.", file=sys.stderr)
        return 2
    if result is None:
        print(f"{args.problem}: goal {problem['goal']} unresolved at depth {args.depth}. "
              "Check the missing implication or try another strategy.", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Search for a joint image or distinguishing tree. Only the independently replayed statement is evidence."""

import argparse
from itertools import product
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine_io import Inputs, MIB, Refusal, Replay, decode, encode, exact, natural, pin, require, sha, tools
from engine_read import provider, SKILLS
import ranked_certificate
from work_shape import REFS, array, number, numbers

SCHEMA = "nyestack.ranked/1"
MAX_LAWS = 192


def validate(data):
    exact(data, "schema provider tools request theory ranks left right budget", "question")
    require(data["schema"] == SCHEMA, "schema", "Supply the ordered table profile.")
    for item in ("provider", "request", "theory"):
        pin(data[item], item)
    exact(data["tools"], "lean leanchecker", "tools")
    natural(data["budget"], "budget")
    require(data["budget"] <= 8192, "budget", "Use at most 8192 candidate rows and separating probes.")
    ranks = array(data["ranks"], 16, "ranks")
    for rank in ranks:
        natural(rank, "ranks")
        require(rank <= 8, "ranks", "Use at most eight children per symbol.")
    require(0 in ranks, "ranks", "Include a constant to give a nonempty term language.")
    for tag in ("left", "right"):
        a = data[tag]
        exact(a, "tables read", tag)
        states = len(array(a["read"], 32, tag + ".read"))
        require(states and sum(states**r for r in ranks) <= 1024, tag, "Supply a nonempty carrier and at most 1024 cells.")
        for v in a["read"]:
            natural(v, tag + ".read")
        require(len(array(a["tables"], 16, tag)) == len(ranks), tag, "Supply every symbol in receiver order.")
        for op, (table, rank) in enumerate(zip(a["tables"], ranks)):
            field = f"{tag}.tables[{op}]"
            require(len(array(table, 1024, field)) == states**rank, field, "Supply exactly one cell per ordered tuple.")
            require(all(type(x) is int and 0 <= x < states for x in table), field,
                    "A cell leaves the carrier. Restore the declared state numbering.")


def step(model, op, xs):
    index = 0
    for x in xs:
        index = index * len(model["read"]) + x
    return model["tables"][op][index]


def search(data):
    """Try the requested observation first. Keep an actual context that witnesses loss."""
    validate(data)
    left, right, ranks = data["left"], data["right"], data["ranks"]
    pairs, index, trace = [], {}, []
    image = [{} for _ in ranks]
    seen = {}
    remaining = data["budget"]
    collision = None

    def finish(verdict, reason, **extra):
        return dict(verdict=verdict, reason=reason, pairs=pairs, trace=trace, image=image, collision=collision,
                    charged=data["budget"] - remaining, **extra)

    def parent(op, args):
        return step(left, op, [pairs[k][0] for k in args])

    while True:
        size = len(pairs)
        total = sum(size**arity for arity in ranks)
        if total > MAX_LAWS:
            return finish("open", "certificate-bound")
        for op, rank in enumerate(ranks):
            for args in product(range(size), repeat=rank):
                if args in image[op]:
                    continue
                if remaining == 0:
                    return finish("open", "budget")
                remaining -= 1
                x = parent(op, args)
                y = step(right, op, [pairs[k][1] for k in args])
                if (x, y) not in index:
                    index[(x, y)] = len(pairs)
                    trace.append((op, args))
                    pairs.append((x, y))
                target = index[(x, y)]
                image[op][args] = target
                observed = (left["read"][x], right["read"][y])
                if observed[0] != observed[1]:
                    return finish("refuted", "distinguishing-term", witness=target, output=observed)
                if collision is None:
                    shape = op, tuple(left["read"][pairs[j][0]] for j in args)
                    previous, value = seen.setdefault(shape, (args, observed[0]))
                    if value != observed[0]:
                        # Change a single child at a time. Every sibling is a previously realized term.
                        prefix = list(previous)
                        for i, (a, b) in enumerate(zip(previous, args)):
                            if a == b:
                                continue
                            if remaining == 0:
                                return finish("open", "probe-budget")
                            remaining -= 1
                            prefix[i] = b
                            if left["read"][parent(op, prefix)] != value:
                                collision = op, tuple(prefix), i, a, b, value
                                break
                        require(collision, "probe", "Recompute the first differing child on the ordered inputs.")
        if size == len(pairs):
            require(sum(len(row) for row in image) == total, "image", "Rebuild coverage for every reachable tuple.")
            return finish("proved", "joint-image")


def correspond(data, verdict):
    """Fix the statement independently from the generated code, including unreachable input rows."""
    lines = ["import Result", "open LocalCertificate NyeStack.Ranked", "set_option maxRecDepth 8192",
             "set_option maxHeartbeats 2500000"]
    for op, rank in enumerate(data["ranks"]):
        lines.append(f"example : sig.arity .f{number(op)} = {number(rank)} := rfl")
    for tag in ("left", "right"):
        read = data[tag]["read"]
        for state, observation in enumerate(read):
            lines.append(f"example : {tag}Read {number(state)} = {number(observation)} := rfl")
        for op, table in enumerate(data[tag]["tables"]):
            # Decode an original row by successive divisions. Do not use the producer's flat-index formula.
            rank = data["ranks"][op]
            for row, value in enumerate(table):
                cells = []
                for _ in range(rank):
                    row, digit = divmod(row, len(read))
                    cells.insert(0, digit)
                selector = f"(fun i => ({numbers(cells)} : List Nat).getD i.val 0)"
                lines.append(f"example : {tag} .f{number(op)} {selector} = {number(value)} := rfl")
    goal = "Agrees left right leftRead rightRead"
    lines.append(f"example : {goal} := answer" if verdict == "proved" else f"example : ¬{goal} := distinguish")
    return "\n".join(lines) + "\n"


def certificate(data, result, runner, files):
    source, roots = ranked_certificate.source(data, result)
    require(len(source) <= 2 * MIB, "source", "Reduce the table size for the proof profile.")
    modules = {}
    for name in ("Ranked", "Images"):
        modules[name] = runner.check(name, files.read(REFS / (name + ".lean"), MIB, name), b"")
    runner.check("Result", source, b"")
    check = correspond(data, result["verdict"]) + "".join(f"#print axioms {r}\n" for r in roots)
    expected = "".join(f"'{r}' does not depend on any axioms\n" for r in roots)
    runner.check("ObserveResult", check.encode(), expected.encode())
    return source, dict(roots=roots, modules=modules, source=sha(source), receiver=sha(check.encode()))


def run(args):
    files = Inputs()
    pin(args.pin, "pin")
    data = decode(files.read(args.question, MIB, "question", args.pin), "question")
    validate(data)
    status = provider(SKILLS)
    require(status["state"] == "available" and status["provider"] == data["provider"], "provider",
            "Rebuild the plan for this exact installation.")
    require(args.trusted_local and data["tools"] == tools(args.lean, files), "tools",
            "Use --trusted-local and the independently approved verifier paths.")
    result = search(data)
    receipt = dict(schema=SCHEMA, question=args.pin, request=data["request"], theory=data["theory"],
                   verdict=result["verdict"], charged=result["charged"], reason=result["reason"],
                   budget=data["budget"], states=len(result["pairs"]), authority="none", evidence=None)
    source = None
    if result["verdict"] != "open":
        with TemporaryDirectory() as tmp:
            runner = Replay(Path(tmp).resolve(), args.lean)
            receipt["lean"] = runner.version()
            source, receipt["evidence"] = certificate(data, result, runner, files)
            receipt["trace"] = result["trace"]
            receipt["separating_context"] = result["collision"]
            receipt["witness"] = result.get("witness")
            if result["verdict"] == "proved":
                receipt["maps"] = result["pairs"]
    files.recheck()
    require(provider(SKILLS) == status, "provider", "Repeat with the same installation.")
    if args.source:
        require(source is not None, "source", "An open question has no proof. Inspect the search receipt.")
        return source
    return encode(receipt) + b"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--question", type=Path, required=True)
    parser.add_argument("--pin", required=True)
    parser.add_argument("--lean", type=Path, required=True)
    parser.add_argument("--trusted-local", action="store_true")
    parser.add_argument("--source", action="store_true")
    try:
        sys.stdout.buffer.write(run(parser.parse_args()))
        return 0
    except Refusal as exc:
        message = str(exc).replace("engine_read.py read", "ranked_search.py")
    except (OSError, ValueError, KeyError, TypeError, IndexError, RecursionError):
        message = "question: Check the finite tables and replay a smaller proof with ranked_search.py."
    print("NYE-RANK-01 no accepted result. " + message, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

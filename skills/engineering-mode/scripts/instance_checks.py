"""Replay exact, bounded external inputs against registered operations in the trusted installation."""

from fractions import Fraction
from pathlib import Path
import re
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
S = run_path(str(HERE / "knowledge_store.py"))
need, fields, parse = S["need"], S["fields"], S["parse"]
CONTROLS = HERE.parent / "references/instance-controls.json"
# Dispatch belongs to the reviewed checker. No operator, command, package path or expression comes from a proposal.
OPERATIONS = {
    "analyze-automata-and-words": "shortest_reset",
    "analyze-definability": "adjacent",
    "analyze-geometric-fibers": "fiber",
    "analyze-local-global-obstructions": "roots",
    "analyze-minimal-counterexamples": "graceful",
    "analyze-open-quantum-dynamics": "two_kicks",
    "analyze-orbits-and-recurrence": "orbit",
    "analyze-scattering-amplitudes": "cusp",
    "audit-proof-barriers": "audit",
    "audit-quantum-symmetries": "coefficients",
    "audit-sieve-arguments": "report",
    "bound-arithmetic-sums": "estimate",
    "bound-diophantine-approximation": "norm",
    "bound-inverse-problems": "bounds",
    "bound-many-body-truncation": "diagonal",
    "certify-game-strategies": "assess",
    "certify-geometric-realizations": "packing",
    "compare-algebraic-structures": "compare",
    "construct-derandomizations": "hitting_set",
    "decompose-representations": "analyze",
    "derive-amortized-bounds": "scan",
    "derive-graph-decompositions": "adjacency",
    "design-representations": "signed_turn",
    "evaluate-sequential-decisions": "evaluate",
    "identify-causal-effects": "compare",
    "justify-analytic-transforms": "rectangle",
    "justify-symmetry-reductions": "rotate",
    "lift-computational-certificates": "avoiding",
    "map-formal-prerequisites": "gaps",
    "match-effective-theories": "compare",
    "prove-arithmetic-reductions": "lift",
    "prove-circuit-lower-bounds": "supports",
    "prove-communication-bounds": "inspect_leaf",
    "prove-decidability-reductions": "reachable",
    "prove-extremal-bounds": "cycle",
    "prove-nonlinear-existence": "check",
    "prove-probabilistic-bounds": "law",
    "prove-regularity-estimates": "integrals",
    "resolve-problem-status": "reconcile",
    "stress-test-generalization": "evaluate",
    "study-data-value": "fit_and_test",
    "study-generative-models": "marginal",
    "study-post-training": "flawed_reward",
    "synthesize-auxiliary-lemmas": "value",
    "test-measurement-consistency": "contrast",
    "trace-homological-arguments": "quotient",
    "transfer-proof-methods": "update",
    "validate-ensemble-sampling": "mixture",
    "validate-equations-of-state": "audit",
    "validate-kinetic-closures": "moments",
    "validate-observation-models": "observe",
    "validate-rare-event-rates": "clock",
    "validate-scientific-ml": "advance",
    "verify-algebraic-algorithms": "convolution",
    "verify-conservative-discretizations": "balance",
    "verify-cryptographic-reductions": "analyze",
    "verify-gauge-reductions": "physical",
    "verify-model-simulations": "simulate",
    "verify-quantum-channels": "determinant",
    "verify-quantum-error-correction": "syndrome",
    "verify-radiative-transfer": "rotate",
    "verify-relative-consistency": "transfer",
    "verify-relativistic-evolution": "trace",
    "verify-spacetime-extensions": "chart",
    "verify-topological-invariants": "invariants"
}


def bound(skill, row, where):
    def walk(item, depth):
        need(depth <= 6, where, "split deeply nested inputs")
        if type(item) is int:
            need(-256 <= item <= 256, where, "keep integer inputs within [-256, 256]")
        elif type(item) is str:
            need(item.isascii() and item.isprintable() and 0 < len(item) <= 40
                 and not re.search(r"[0-9][eE][+-]?[0-9]", item), where, "use short literal strings without exponents")
        elif type(item) is list:
            need(len(item) <= 32, where, "split inputs longer than 32 entries")
            for v in item:
                walk(v, depth + 1)
        elif type(item) is dict:
            need(len(item) <= 32, where, "split mappings over 32 entries")
            if "$rational" in item:
                fraction = item["$rational"]
                need(len(item) == 1 and type(fraction) is str and re.fullmatch(r"-?[0-9]{1,5}(/[1-9][0-9]{0,4})?", fraction)
                     and abs(Fraction(fraction)) <= 256, where, "use a bounded exact rational")
            for k, v in item.items():
                walk(k, depth + 1)
                walk(v, depth + 1)
        elif type(item) is bool and skill in ("verify-relative-consistency", "prove-decidability-reductions"):
            return
        else:
            raise ValueError(f"{where}: unsupported value. Use exact values in the registered example domain.")

    need(type(row) is list and row and len(S["encode"](row)) <= 2048, where, "supply up to 2048 bytes of arguments")
    walk(row, 0)
    limits = {"lift-computational-certificates": 6, "prove-extremal-bounds": 15, "prove-circuit-lower-bounds": 8,
              "verify-model-simulations": 256, "match-effective-theories": 10, "prove-nonlinear-existence": 32}
    if skill in limits:
        need(type(row[0]) is int and 0 <= row[0] <= limits[skill], where,
             f"limit the first argument to a nonnegative integer at most {limits[skill]}")
    if skill == "verify-quantum-channels":
        need(type(row[0]) is list and 1 <= len(row[0]) <= 6 and
             all(type(v) is list and len(v) == len(row[0]) for v in row[0]), where, "use a square matrix up to 6 by 6")
    if skill == "analyze-automata-and-words":
        need(type(row[0]) is dict and all(type(v) is list and len(v) <= 10 for v in row[0].values()),
             where, "use at most ten states per letter")
    if skill == "verify-model-simulations":
        need(len(row) == 2 and type(row[1]) is int and row[1] <= 32, where, "use at most 32 simulation steps")
    if skill == "prove-circuit-lower-bounds":
        need(len(row) == 2 and type(row[1]) is int and 0 <= row[1] <= 6, where, "use depth 0 to 6")
    if skill == "audit-proof-barriers":
        need(type(row[0]) is list and all(type(x) is str and len(x) <= 8 for x in row[0]), where,
             "limit the finite oracle to eight bits")


def arguments(skill, value):
    if type(value) is not list or len(value) > 8:
        raise ValueError("arguments: supply an array of up to eight positional inputs")

    def typed(v):
        if type(v) is dict:
            if set(v) == {"$rational"}:
                return Fraction(v["$rational"])
            return {k: typed(x) for k, x in v.items()}
        if type(v) is list:
            return tuple(typed(x) for x in v)
        return v

    args = [typed(v) for v in value]
    if skill == "verify-cryptographic-reductions":
        answers = args[1]
        if not all(str(int(k)) == k for k in answers):
            raise ValueError("answers: supply canonical integer labels")
        args[1] = {int(k): v for k, v in answers.items()}
    return args


def exact(x):
    if x is None or type(x) in (int, bool, str):
        return x
    if type(x) is Fraction:
        return {"$rational": str(x)}
    if isinstance(x, dict):
        if all(type(k) is str for k in x):
            return {k: exact(v) for k, v in x.items()}
        return {"$map": [[exact(k), exact(v)] for k, v in sorted(x.items())]}
    if type(x) in (list, tuple, range):
        return [exact(item) for item in x]
    if type(x) in (set, frozenset):
        return {"$set": sorted((exact(item) for item in x), key=S["encode"])}
    raise ValueError(f"Cannot transfer {type(x).__name__}. Select a supported exact representation.")


def source(skill):
    need(skill in OPERATIONS, skill, "use an enrolled finite example")
    return HERE.parents[1] / skill / "scripts/example.py"


def observe(skill, source_data, inputs):
    path = source(skill)
    need(type(inputs) is list and 1 <= len(inputs) <= 16, skill, "provide one to sixteen input cases")
    module = {"__file__": str(path), "__name__": "installed_example"}
    exec(compile(source_data, str(path), "exec"), module)
    function = module[OPERATIONS[skill]]
    results = []
    for i, row in enumerate(inputs):
        where = f"{skill}.inputs[{i}]"
        try:
            bound(skill, row, where)
            result = exact(function(*arguments(skill, row)))
            need(len(S["encode"](result)) <= 65536, where, "reduce the result size to 64 KiB or less")
            results.append(result)
        except (ArithmeticError, AttributeError, IndexError, KeyError, TypeError, ValueError, RecursionError) as exc:
            raise ValueError(f"{where}: {exc}. Restore supported inputs and replay the finite case.") from exc
    return results


def verify(skill, instances, answers):
    fields(instances, "version skill operation revision inputs", "instances")
    need(type(instances["version"]) is int and instances["version"] == 1 and instances["skill"] == skill
         and instances["operation"] == OPERATIONS.get(skill), skill, "restore this protected operation and version")
    data = S["read"](source(skill))
    need(S["sha"](data) == instances["revision"], skill, "recheck the exact installed example revision")
    actual = observe(skill, data, instances["inputs"])
    need(type(answers) is list and len(answers) == len(actual), skill, "return exactly one answer per case")
    for i, (observed, answer) in enumerate(zip(actual, answers)):
        need(S["encode"](observed) == S["encode"](answer), f"{skill}.answers[{i}]",
             "the supplied value disagrees with replay. Correct this case and rerun the checker")
    return {"skill": skill, "operation": OPERATIONS[skill], "source_sha256": instances["revision"],
            "strength": "finite execution", "count": len(actual), "answers_sha256": S["sha"](S["encode"](actual)),
            "limits": ["registered function on these ordered inputs", "no theorem about the function or other inputs"]}


def qualify():
    rows = parse(S["read"](CONTROLS))
    need(set(rows) == set(OPERATIONS), CONTROLS, "supply exactly one set of controls per registered example")
    cases = 0
    for name, row in rows.items():
        fields(row, "instances expected", name)
        request, outputs = row["instances"], row["expected"]
        need(len(outputs) >= 2 and S["encode"](outputs[0]) != S["encode"](outputs[1]), name, "use separating cases")
        cases += verify(name, request, outputs)["count"]
        try:
            verify(name, request, [outputs[1], *outputs[1:]])
        except ValueError as exc:
            if f"{name}.answers[0]" in str(exc):
                continue
            raise
        raise ValueError(f"{name}: NYE-INSTANCE-01 incorrect neighbor passed. Repair the comparison and repeat controls.")
    return {"skills": len(rows), "cases": cases, "wrong_answers_held": len(rows)}


def main():
    p = run_path(str(HERE / "gate_arguments.py"))["GateParser"](description=__doc__, allow_abbrev=False)
    commands = p.add_subparsers(dest="command", required=True)
    commands.add_parser("qualify")
    demo = commands.add_parser("example")
    demo.add_argument("skill", choices=sorted(OPERATIONS))
    check = commands.add_parser("check", allow_abbrev=False)
    check.add_argument("skill", choices=sorted(OPERATIONS))
    check.add_argument("--instances", required=True, type=Path)
    check.add_argument("--expect", required=True)
    check.add_argument("--answers", required=True, type=Path)
    args = p.parse_args()
    try:
        if args.command == "qualify":
            result = qualify()
        elif args.command == "example":
            result = parse(S["read"](CONTROLS))[args.skill]
        else:
            request = S["read"](args.instances)
            need(S["sha"](request) == args.expect, args.instances, "pin independent instances before checking answers")
            result = verify(args.skill, parse(request), parse(S["read"](args.answers)))
        print(S["encode"](result).decode("ascii"))
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        print(f"NYE-INSTANCE-01 {exc}. Keep the scoped result open and repeat the installed check.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

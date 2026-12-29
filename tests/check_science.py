"""Replay the additional core laws, run their programs and challenge their observations."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from proof_cases import compare, run  # noqa: E402

OWNERS = {'arbitrary-meets': ['formalize-mathematics',
                     'verify-computational-models',
                     'compare-algebraic-structures'],
 'column-balance': ['compose-dynamical-systems',
                    'compare-algebraic-structures',
                    'verify-conservative-discretizations'],
 'cut-elimination': ['formalize-mathematics', 'verify-contracts'],
 'derivation-soundness': ['formalize-mathematics', 'verify-contracts'],
 'invariant-transfer': ['verify-computational-models', 'verify-coarse-graining', 'check-refinement'],
 'subset-construction': ['analyze-automata-and-words', 'verify-computational-models'],
 'terminal-objects': ['compare-algebraic-structures', 'formalize-mathematics'],
 'trace-compilation': ['check-refinement', 'verify-contracts', 'design-verified-core'],
 'typed-substitution': ['formalize-mathematics', 'check-refinement', 'verify-theorem-correspondence']}
IMPORTS = ("Deduction Sequents TypedSubstitution Semantics Extraction TraceCompilation PowersetMachine "
           "FixedPoints Abstraction InvariantTransfer Transfer Transit Weighted ColumnBalance UniversalMaps")


def truth_tables():
    # Evaluate independently of the search code, on both sides of the sequent.
    atoms = [("(.atom 0)", lambda x, y: x), ("(.atom 1)", lambda x, y: y), (".void", lambda x, y: False)]
    operators = {"both": lambda x, y: x and y, "either": lambda x, y: x or y, "imp": lambda x, y: not x or y}
    for name, op in operators.items():
        for (left, a), (right, b) in product(atoms, repeat=2):
            values = [op(a(x, y), b(x, y)) for x, y in product((False, True), repeat=2)]
            for side, closes in (("L", not any(values)), ("R", all(values))):
                signed = f"Sequents.{side} (.{name} {left} {right})"
                yield f"(Sequents.solve [{signed}] []).isNone = {str(closes).lower()}"


def cases(lean, pack):
    goals = [
        *truth_tables(),
        "(Sequents.solve [Sequents.L (.atom 2), Sequents.R (.atom 3)] []).map (fun v => (v 2,v 3)) "
        "= some (true,false)",
        ("Sequents.LK false [Sequents.R (.imp (.atom 2) (.atom 2))]",
         "Sequents.closed (.intro (.hyp (.inl rfl)))"),
        ("TypedSubstitution.Typed [.base] (.lam (.var 1)) (.arr TypedSubstitution.fn .base)",
         "TypedSubstitution.preservation (.more TypedSubstitution.capture.2.1 .done) TypedSubstitution.capture.1"),
        "TypedSubstitution.subst (TypedSubstitution.plug (.var 4)) (.lam (.lam (.var 2))) = .lam (.lam (.var 6))",
        ("¬Nonempty (UniversalMaps.Terminal UniversalMaps.two ())", "UniversalMaps.weak.2"),
        ("∀ p : Bool → Prop, FixedPoints.Sub (FixedPoints.lfp id) p",
         "fun p => (UniversalMaps.recover id (fun h => h)).2 p (fun _ h => h)"),
        ("∀ p, InvariantTransfer.reachable (Transfer.counter 7) p → 0 ≤ p.1 ∧ p.1 ≤ 7",
         "Transfer.interval 7 (Int.NonNeg.mk 7)"),
        ("¬InvariantTransfer.reachable Transfer.signal (false,true,true)",
         "fun h => Transfer.exclusion _ h rfl rfl"),
        ("InvariantTransfer.reachable Transfer.expanded (false,true,false)", "Transfer.extra.1"),
        ("TraceCompilation.behavior 11 (Extraction.compile (.bin .sub .input (.lit 3))) = "
         "some (8,[.get,.constant 3])", "TraceCompilation.compiled 11 (.bin .sub .input (.lit 3))"),
        ("Semantics.Derives 11 (.bin .sub .input (.lit 3)) 8",
         "((TraceCompilation.iffTrace 11 (.bin .sub .input (.lit 3)) 8 [.get,.constant 3]).mp rfl).1"),
        "TraceCompilation.behavior 11 [1] = none",
        "PowersetMachine.check PowersetMachine.fork [] = false",
        ("PowersetMachine.language PowersetMachine.fork [(),()]", "(PowersetMachine.equivalent _ _).mp rfl"),
        "ColumnBalance.flow ColumnBalance.credit [((),6),((),2)] true = 8",
        ("let x := fun b : Bool => if b then 1 else 5; let y := fun b : Bool => if b then 4 else 2; "
         "ColumnBalance.dot (fun _ => 1) x [false,true] = ColumnBalance.dot (fun _ => 1) y [false,true]",
         "by intro x y; exact ColumnBalance.carbon x y [((),1),((),2)] (fun i => by cases i <;> rfl)"),
    ]
    reverse = [("some (true,false)", "some (false,true)"),
               (".lam (.lam (.var 6))", ".lam (.lam (.var 4))"),
               ("some (8,[.get,.constant 3])", "some (8,[.constant 3,.get])"),
               ("Semantics.Derives 11 (.bin .sub .input (.lit 3)) 8",
                "Semantics.Derives 11 (.bin .sub .input (.lit 3)) 9"),
               ("[((),6),((),2)] true = 8", "[((),6),((),2)] true = 6")]
    return compare(lean, pack, IMPORTS.split(), goals, reverse, at_statement=True)


if __name__ == "__main__":
    run(OWNERS, (48, 15), cases, __doc__)

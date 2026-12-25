"""Check the explicit selector theorem and separate a reverse injection from a section."""

import argparse
from pathlib import Path
import subprocess
import tempfile


SOURCE = Path(__file__).resolve().parents[1] / "skills/verify-relative-consistency/references/Section.lean"
COMMIT = "6be762c4573d467cf3159beda61a8e74cc269a36"

# Use the raw projection and equalities rather than trusting the file's definition of selected.
REFERENCE = """
namespace SectionReview

universe u v

theorem selector {X : Type u} {Y : Type v} (p : X → Y)
    (s : (y : Y) → {x : X // p x = y}) :
    (∀ y : Y, p (s y).val = y) ∧
    (∀ y z : Y, (s y).val = (s z).val → y = z) :=
  ⟨FiberSection.right_inverse p s, FiberSection.injective p s⟩

theorem witness :
    (∀ y : Bool, ∃ x : Bool, Bool.not x = y) ∧
    (∀ y z : Bool, id y = id z → y = z) ∧
    (¬ ∀ y : Bool, Bool.not (id y) = y) ∧
    (∀ y : Bool, Bool.not (Bool.not y) = y) :=
  FiberSection.separation

end SectionReview

#print axioms SectionReview.selector
#print axioms SectionReview.witness
"""

ROOTS = ("FiberSection.right_inverse", "FiberSection.injective", "FiberSection.separation",
         "SectionReview.selector", "SectionReview.witness")


def replay(lean, directory, text, expected_code):
    result = subprocess.run([lean, "-DwarningAsError=true", "--stdin"], input=text, cwd=directory,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", timeout=60)
    if result.returncode != expected_code:
        raise ValueError(f"Section.lean: expected exit {expected_code}, got {result.returncode}. "
                         f"Check the selector types and counterexample. {result.stdout[:2000]}")
    return result.stdout


def audit(output):
    expected = [f"'{name}' does not depend on any axioms" for name in ROOTS]
    if sorted(output.splitlines()) != sorted(expected):
        raise ValueError("Section.lean: expected exactly five axiom-free declarations. "
                         f"Inspect the root reports and remove any extra assumption. {output[:1500]}")


def check(lean):
    version = subprocess.check_output([lean, "--version"], timeout=15, text=True)
    if "version 4.37.1," not in version or f"commit {COMMIT}," not in version:
        raise ValueError(f"Use Lean 4.37.1 at {COMMIT} to replay Section.lean. Got {version}")
    source = SOURCE.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as directory:
        text = source + REFERENCE
        audit(replay(lean, directory, text, 0))

        # An injection cannot be substituted here even for a single specified argument.
        wrong = "example : Bool.not (id false) = false := by decide\n"
        refusal = replay(lean, directory, text + wrong, 1)
        if "proved that the proposition (!id false) = false is false" not in " ".join(refusal.split()):
            raise ValueError(f"Expected the identity section to fail at false. Got {refusal[:1500]}")

        # This compiles at the right type, but the axiom enters through an intermediate theorem.
        injected = REFERENCE.replace("theorem witness", """
axiom unsupported : False
theorem intermediate : False := unsupported
theorem witness""").replace("  FiberSection.separation", "  False.elim intermediate")
        unsafe = replay(lean, directory, source + injected, 0)
        if "'SectionReview.witness' depends on axioms: [SectionReview.unsupported]" not in unsafe:
            raise ValueError(f"Expected the hidden axiom to reach the witness. Got {unsafe[:1500]}")
        try:
            audit(unsafe)
        except ValueError:
            pass
        else:
            raise ValueError("The audit accepted a witness depending on the injected axiom.")
    print("Lean checked the selector, injectivity and Boolean separation without axioms. "
          "The identity section and hidden assumption were rejected.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", type=Path, required=True)
    binary = parser.parse_args().lean
    if not binary.is_absolute():
        parser.error("Pass the absolute path to Lean 4.37.1")
    check(binary)

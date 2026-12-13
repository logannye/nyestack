"""Run a fixed two-site gauge example through the installed mathematical physics tools."""
from fractions import Fraction as F
import json
from pathlib import Path
import subprocess
import sys


SKILLS = Path(__file__).resolve().parents[2]


def calculate(tool, request):
    skill, program = tool.split("/")
    script = SKILLS / skill / "scripts" / (program + ".py")
    if not script.is_file():
        raise SystemExit(f"Missing {script}. Install {skill} beside calibrate-lattice-models and retry.")
    process = subprocess.run([sys.executable, "-IB", script, "-"], input=json.dumps(request),
                             capture_output=True, text=True, timeout=20)
    if process.returncode:
        raise SystemExit(f"{tool} failed. Check the installed versions and retry. {process.stderr}")
    return json.loads(process.stdout)


def gauss(mask, electric):
    return tuple(electric * (-1)**((mask >> j) & 1) for j in (0, 1))


def sector():
    hopping = calculate("audit-fermion-algebra/fermions", {
        "modes": 2, "particles": 1, "terms": [
            {"coefficient": 1, "word": ["+0", "-1"]},
            {"coefficient": 1, "word": ["+1", "-0"]}]})["result"]
    if not hopping["hermitian"] or not hopping["preserves_sector"]:
        raise ValueError("Hopping must be Hermitian and conserve particle number")
    states = [(s, e) for s in hopping["sector"] for e in (1, -1)]
    physical = [state for state in states if gauss(*state) == (-1, 1)]
    matrix = [[5-3*e if i == j else 0 for j in range(len(physical))] for i, (_, e) in enumerate(physical)]
    frozen_leaks = 0
    for target, source, amplitude in hopping["action"]:
        for s, e in states:
            if source != s:
                continue
            if gauss(s, e) != gauss(target, -e):
                raise ValueError("Dressed hopping changes a Gauss charge")
            if (s, e) in physical:
                frozen_leaks += int((target, e) not in physical)
                entry = -4 * F(amplitude)
                if entry.denominator != 1:
                    raise ValueError("Expected integral hopping")
                matrix[physical.index((target, -e))][physical.index((s, e))] += int(entry)
    return physical, matrix, frozen_leaks


def main():
    states, matrix, frozen = sector()
    if states != [(1, 1), (2, -1)] or matrix != [[2, -4], [-4, 8]]:
        raise ValueError("Projected generator changed. Check mode order and link flips.")
    parity = [[-1, 0], [0, 1]]
    electric = [[1, 0], [0, -1]]
    algebras = calculate("identify-quantum-subsystems/subsystems",
                         {"left": [parity], "right": [electric]})["result"]
    levels = []
    previous = []
    for n in (2, 4, 8):
        spacing = F(1, n)
        hamiltonian = [[str(spacing*x) for x in row] for row in matrix]
        probe = calculate("analyze-quantum-spectra/spectrum", {
            "hamiltonian": hamiltonian, "vector": [2, -1], "vacuum": [2, 1],
            "cutoff": str(10*spacing), "shift": 1})
        energy = probe["rayleigh"]
        weight = F(probe["low_band"]["at_cutoff_weight"]) / 5
        if F(energy) != 10*spacing or weight != F(16, 25):
            raise ValueError("Check vacuum normalization and inclusion of the spectral endpoint")
        key = "run" + str(n)
        levels.append({"a": str(spacing), "rows": [{
            "id": key, "scheme": "dynamic", "parents": previous,
            "bare": {"hopping": str(4*spacing), "electric": str(3*spacing)},
            "values": {"gap": [energy, energy], "weight": [str(weight)]*2}}]})
        previous = [key]
    match = calculate("calibrate-lattice-models/match", {
        "scheme": "dynamic", "levels": levels,
        "targets": {"gap": {"role": "fit", "dimension": 1, "window": [10, 10]},
                    "weight": {"role": "check", "dimension": 0, "window": ["16/25", "16/25"]}}})
    samples = {str(t): str(weight / 2**t) for t in range(2, 7)}
    reflection = calculate("check-field-reconstruction/reflection",
                           {"times": [1, 2, 3], "correlator": samples})
    bound = calculate("prove-uniform-bounds/bounds", {
        "family": "link", "steps": [
            {"id": "weight", "op": "given", "family": "link", "uniform": True, "lower": [0, 0]},
            {"id": "inverse", "op": "power", "arg": "weight", "exponent": -1}],
        "goal": {"id": "inverse", "upper": [0, 0]}})
    print(json.dumps({"scope": "fixed_two_site_model_with_energy_rescaling", "states": states,
                      "generator": matrix, "undressed_transitions_leaving_sector": frozen,
                      "tensor_factors": algebras["tensor_factors"], "joint_center": algebras["joint"]["center"],
                      "matched": match["selected"], "checks": match["checks_on_selected"],
                      "weight": str(weight), "samples": samples, "reflection": reflection["result"],
                      "rank": reflection.get("rank"), "inverse_bound_given_exact_identity": bound["result"]},
                     indent=2))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError, subprocess.TimeoutExpired) as exc:
        raise SystemExit(f"One-link example failed. Use matching versions of all six tools and rerun. {exc}") from exc

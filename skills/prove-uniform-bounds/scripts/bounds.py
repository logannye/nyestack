"""Trace conditional power and logarithm bounds as a tends to zero from above."""

import argparse
from dataclasses import dataclass
from fractions import Fraction
import json
from pathlib import Path
import re
import sys


MAX_BYTES = 131072
MAX_STEPS = 128
MAX_TERMS = 32
MAX_BITS = 1024
OPERATIONS = ("given", "power", "product", "ratio", "sum", "signed_sum")


class Pairs(list):
    """Retain repeated JSON keys until their full path is available."""


def unpack(value, path="$", depth=0):
    if depth > 8:
        raise ValueError(f"{path} exceeds the input depth limit. Flatten the derivation into steps")
    if isinstance(value, Pairs):
        result = {}
        for key, item in value:
            if not re.fullmatch(r"[a-z_]{1,16}", key):
                raise ValueError(f"{path} has invalid key {ascii(key[:32])}. Use the documented field names")
            if key in result:
                raise ValueError(f"{path}.{key} occurs twice. Keep one value per field")
            result[key] = unpack(item, f"{path}.{key}", depth + 1)
        return result
    if isinstance(value, list):
        return [unpack(item, f"{path}[{i}]", depth + 1) for i, item in enumerate(value)]
    if value is ...:
        raise ValueError(f"{path} needs an exact value. Use a 20-digit or smaller integer or a fraction string")
    return value


def read_input(source):
    if source == "-":
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
    else:
        with Path(source).open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError(f"$ exceeds {MAX_BYTES} bytes. Reduce the derivation to the relevant steps")
    try:
        data = json.loads(
            raw.decode("utf-8"), object_pairs_hook=Pairs,
            parse_int=lambda s: int(s) if len(s.lstrip("-")) <= 20 else ...,
            parse_float=lambda _: ..., parse_constant=lambda _: ...,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise ValueError(f"$ needs a shallow UTF-8 JSON object. Repair the input ({error})") from error
    return unpack(data)


def fields(row, path, required, optional=()):
    if type(row) is not dict:
        raise ValueError(f"{path} needs a JSON object with fields {', '.join(sorted(required))}")
    missing = set(required) - row.keys()
    extra = row.keys() - set(required) - set(optional)
    if missing:
        raise ValueError(f"{path}.{min(missing)} is missing. Supply this required field")
    if extra:
        raise ValueError(f"{path}.{min(extra)} is unsupported. Remove it or use a documented operation")


def identifier(value, path):
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,63}", value):
        raise ValueError(f"{path} needs a 1 to 64 character ASCII name such as fixed-volume")
    return value


def rational(value, path):
    if type(value) is int:
        return Fraction(value)
    if type(value) is str and re.fullmatch(r"-?(?:0|[1-9][0-9]{0,19})(?:/[1-9][0-9]{0,19})?", value):
        return Fraction(value)
    raise ValueError(f'{path} needs an integer or signed fraction such as "-1/2" with at most 20 digits per part')


@dataclass(frozen=True)
class Rate:
    power: Fraction
    log: Fraction

    def __lt__(self, other):
        return (-self.power, self.log) < (-other.power, other.log)

    def plus(self, other):
        return Rate(self.power + other.power, self.log + other.log)

    def times(self, factor):
        return Rate(self.power * factor, self.log * factor)

    def pair(self):
        return [str(self.power), str(self.log)]

    def check_size(self, path):
        for component in (self.power, self.log):
            if max(component.numerator.bit_length(), component.denominator.bit_length()) > MAX_BITS:
                raise ValueError(f"{path} exceeds {MAX_BITS} bits. Simplify the powers or use smaller fractions")


ONE = Rate(Fraction(0), Fraction(0))


def rate(value, path):
    if type(value) is not list or len(value) != 2:
        raise ValueError(f"{path} needs [power, log_power]. Write an explicit zero for an absent factor")
    return Rate(rational(value[0], path + "[0]"), rational(value[1], path + "[1]"))


def display(value):
    return value.pair() if value is not None else None


@dataclass
class Step:
    name: str
    op: str
    inputs: tuple
    upper: Rate | None = None
    lower: Rate | None = None
    exponent: Fraction | None = None
    blocked: tuple | None = None
    missing_upper: str | None = None

    def trace(self, source):
        row = {"id": self.name, "op": self.op, "depends_on": [item.name for item in self.inputs],
               "upper": display(self.upper), "lower": display(self.lower)}
        if self.op == "given":
            row["premise"] = {key: source[key] for key in ("family", "uniform", "relative_to", "upper", "lower")
                              if key in source}
        if self.op == "power":
            row["exponent"] = str(self.exponent)
        if self.blocked:
            row["blocked_by"] = self.blocked[0]
        return row


def resolve(name, path, history):
    if identifier(name, path) not in history:
        raise ValueError(f"{path} names unknown step {name}. Define it earlier in the derivation")
    return history[name]


def premise(row, path, family, history):
    fields(row, path, {"id", "op", "family", "uniform"}, {"relative_to", "upper", "lower"})
    identifier(row["family"], path + ".family")
    if type(row["uniform"]) is not bool:
        raise ValueError(f"{path}.uniform needs true or false. Use false for an unproved uniformity claim")
    if not {"upper", "lower"}.intersection(row):
        raise ValueError(f"{path} needs an upper or lower rate. Give at least one direction")
    hi = rate(row["upper"], path + ".upper") if "upper" in row else None
    lo = rate(row["lower"], path + ".lower") if "lower" in row else None
    if hi and lo and hi < lo:
        raise ValueError(f"{path}.lower outgrows upper. Correct the powers or logarithms before combining them")
    base = resolve(row["relative_to"], path + ".relative_to", history) if "relative_to" in row else None
    step = Step(row["id"], "given", (base,) if base else ())
    if base and base.blocked:
        step.blocked = base.blocked
    elif family != row["family"]:
        step.blocked = (step.name, "family_mismatch", f"Establish {step.name} on the requested family {family}.")
    elif not row["uniform"]:
        step.blocked = (step.name, "nonuniform", f"Bound the constants for {step.name} uniformly on {family}.")
    elif base:
        if hi and not base.upper:
            step.missing_upper = base.missing_upper or base.name
        step.upper = hi.plus(base.upper) if hi and base.upper else None
        step.lower = lo.plus(base.lower) if lo and base.lower else None
    else:
        step.upper, step.lower = hi, lo
    return step


def multiplied(inputs, direction, path):
    result = ONE
    for item in inputs:
        factor = getattr(item, direction)
        if factor is None:
            return None
        result = result.plus(factor)
        result.check_size(path)
    return result


def derive(row, path, family, history):
    fields(row, path, {"id", "op"}, {"family", "uniform", "upper", "lower", "relative_to", "arg", "args", "exponent"})
    name = identifier(row["id"], path + ".id")
    if name in history:
        raise ValueError(f"{path}.id repeats {name}. Give every step a distinct name")
    op = row["op"]
    if op not in OPERATIONS:
        raise ValueError(f"{path}.op needs one of {', '.join(OPERATIONS)}")
    if op == "given":
        return premise(row, path, family, history)
    if op == "power":
        fields(row, path, {"id", "op", "arg", "exponent"})
        arg = resolve(row["arg"], path + ".arg", history)
        step = Step(name, op, (arg,), exponent=rational(row["exponent"], path + ".exponent"))
    else:
        fields(row, path, {"id", "op", "args"})
        count = 2 if op == "ratio" else MAX_TERMS
        if type(row["args"]) is not list or not 2 <= len(row["args"]) <= count:
            limit = "exactly 2" if count == 2 else f"2 through {count}"
            raise ValueError(f"{path}.args for {op} needs {limit} earlier step names")
        inputs = tuple(resolve(arg, f"{path}.args[{i}]", history) for i, arg in enumerate(row["args"]))
        step = Step(name, op, inputs)
    for item in step.inputs:
        if item.blocked:
            step.blocked = item.blocked
            return step
    if op == "ratio" or (op == "power" and step.exponent <= 0):
        base = step.inputs[-1]
        if base.lower is None:
            step.blocked = (name, "missing_positive_lower",
                            f"Prove a uniform positive lower rate for {base.name} before using {name}.")
            return step
    if op == "power":
        exponent = step.exponent
        if exponent == 0:
            step.upper = step.lower = ONE
        else:
            hi, lo = (arg.upper, arg.lower) if exponent > 0 else (arg.lower, arg.upper)
            step.upper = hi.times(exponent) if hi else None
            step.lower = lo.times(exponent) if lo else None
    elif op == "product":
        step.upper = multiplied(inputs, "upper", path)
        step.lower = multiplied(inputs, "lower", path)
    elif op == "ratio":
        numerator, denominator = inputs
        if numerator.upper:
            step.upper = numerator.upper.plus(denominator.lower.times(-1))
        if numerator.lower and denominator.upper:
            step.lower = numerator.lower.plus(denominator.upper.times(-1))
    else:
        if all(item.upper for item in inputs):
            step.upper = max(item.upper for item in inputs)
        if op == "sum":
            step.lower = max((item.lower for item in inputs if item.lower), default=None)
    return step


def diagnose(step, target):
    """Follow one insufficient upper estimate back to an input under fixed sibling rates."""
    if step.blocked:
        name, reason, repair = step.blocked
        return {"id": name, "reason": reason}, repair
    while step.op != "given":
        if step.upper is None:
            step = next(item for item in step.inputs if item.upper is None)
            target = None
        elif step.op == "signed_sum":
            return ({"id": step.name, "reason": "triangle_only", "need": display(target)},
                    f"Prove a bound on the combined magnitude {step.name} before taking absolute values.")
        elif step.op == "sum":
            step = next(item for item in step.inputs if item.upper is None or target < item.upper)
        elif step.op == "power":
            if step.exponent < 0:
                base = step.inputs[0]
                need = target.times(1 / step.exponent)
                return ({"id": base.name, "reason": "weak_lower", "need": display(need)},
                        f"Check whether {base.name} admits a stronger lower bound with this rate.")
            target = target.times(1 / step.exponent)
            step = step.inputs[0]
        else:
            joint = ({"id": step.name, "reason": "joint_loss", "need": display(target)},
                     f"No single factor can close the gap in {step.name}. Sharpen several estimates together.")
            delta = target.plus(step.upper.times(-1))
            if step.op == "ratio":
                num, den = step.inputs
                need = num.upper.plus(delta)
                if num.lower and need < num.lower:
                    stronger = den.lower.plus(delta.times(-1))
                    if den.upper and den.upper < stronger:
                        return joint
                    return ({"id": den.name, "reason": "weak_lower", "need": display(stronger)},
                            f"Investigate a stronger uniform lower bound for {den.name}.")
                step, target = num, need
            else:
                candidate = next((item for item in step.inputs
                                  if item.lower is None or not item.upper.plus(delta) < item.lower), None)
                if candidate is None:
                    return joint
                step, target = candidate, candidate.upper.plus(delta)
        if target:
            target.check_size("$.goal")
    if step.upper is None:
        source = step.missing_upper or step.name
        return ({"id": source, "reason": "missing_upper"},
                f"Supply a uniform upper estimate for {source} and check its dependencies.")
    issue = {"id": step.name, "reason": "weak_upper", "have": display(step.upper), "need": display(target)}
    if step.inputs and step.inputs[0].upper:
        issue["relative_need"] = display(target.plus(step.inputs[0].upper.times(-1)))
    return issue, f"Try the indicated stronger upper estimate on {step.name} with other rates fixed."


def analyze(data):
    fields(data, "$", {"family", "steps", "goal"})
    family = identifier(data["family"], "$.family")
    if type(data["steps"]) is not list or not 1 <= len(data["steps"]) <= MAX_STEPS:
        raise ValueError(f"$.steps needs 1 through {MAX_STEPS} ordered estimates")
    history = {}
    for index, row in enumerate(data["steps"]):
        path = f"$.steps[{index}]"
        step = derive(row, path, family, history)
        for value in (step.upper, step.lower):
            if value:
                value.check_size(path)
        history[step.name] = step
    goal = data["goal"]
    fields(goal, "$.goal", {"id", "upper"})
    final = resolve(goal["id"], "$.goal.id", history)
    target = rate(goal["upper"], "$.goal.upper")
    result = "inconclusive"
    issue = repair = shortfall = None
    if final.upper and not target < final.upper:
        result = "sufficient"
    elif final.lower and target < final.lower:
        result = "refuted"
        issue = {"id": final.name, "reason": "lower_outgrows_target", "lower": display(final.lower)}
        repair = "Recheck the premises and restrict or weaken the proposed conclusion."
    else:
        issue, repair = diagnose(final, target)
        if final.upper:
            difference = target.plus(final.upper.times(-1))
            shortfall = [str(difference.power), str(-difference.log)]
    return {"result": result, "scope": "Conditional on the stated uniform premises as a -> 0+.",
            "family": family, "goal": {"id": final.name, "upper": display(target)},
            "first_obstruction": issue, "repair": repair, "shortfall": shortfall,
            "trace": [item.trace(source) for source, item in zip(data["steps"], history.values())]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="UTF-8 JSON derivation file or - for standard input")
    args = parser.parse_args()
    try:
        report = analyze(read_input(args.source))
    except OSError as error:
        print(f"bounds.py cannot read {args.source!r}. Choose a readable file or - for stdin ({error.strerror})",
              file=sys.stderr)
        return 2
    except ValueError as error:
        print(f"bounds.py input error at {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

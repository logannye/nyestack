"""Emit a closed Lean argument for finite tables. The generator is outside the proof boundary."""

from itertools import product

from engine_io import require
from work_shape import number


def alternatives(name, count):
    return " | ".join(name + number(i) for i in range(count))


def lookup(expr, values):
    """Use a total operation on naturals. The proof fixes what occurs on every actual term."""
    return "(let i := " + expr + "\n    " + "\n    ".join(
        "if Nat.beq i " + number(j) + " then " + value + " else" for j, value in enumerate(values)
    ) + "\n    " + values[0] + ")"


def apply(name, args):
    return "(" + " ".join([name, *args]) + ")" if args else name


def variable(index):
    return "x" + number(index)


def parameters(count, sort):
    return " (" + " ".join(map(variable, range(count))) + " : " + sort + ")" if count else ""


def index(count, size, carrier):
    expr = "0"
    for i in range(count):
        v = variable(i)
        expr = "(" + expr + " * " + number(size) + " + " + ("code " if carrier else "") + v + ")"
    return expr


def slot(i):
    return "⟨" + number(i) + ",by decide⟩"


def picks(name, count):
    return ["(" + name + " " + slot(i) + ")" for i in range(count)]


def algebra(lines, ranks, tag, sort, size, tables):
    for k, (count, row) in enumerate(zip(ranks, tables, strict=True)):
        op = tag + number(k)
        require(len(row) == size**count, op, "Supply one entry for every ordered tuple.")
        values = [(".p" if sort == "Pair" else "") + number(t) for t in row]
        body = lookup(index(count, size, sort == "Pair"), values) if count else values[0]
        lines.append(f"def {op}" + parameters(count, sort) + f" : {sort} :=\n  " + body)
    lines.append(f"def {tag} : Algebra sig {sort}")
    for k, count in enumerate(ranks):
        form = apply(tag + number(k), picks("x", count))
        lines.append(f"  | .f{k}, " + ("x" if count else "_") + " => " + form)


def lawful(lines, ranks, tag):
    lines += [f"theorem {tag}Pointwise : Images.Respects {tag} := by",
              "  intro f", "  cases f <;> intro x y h"]
    for k, count in enumerate(ranks):
        if not count:
            lines.append("  · rfl")
            continue
        name = tag + number(k)
        lhs, rhs = (apply(name, picks(a, count)) for a in ("x", "y"))
        lines.append(f"  · change {lhs} = {rhs}")
        lines.append("    rw [" + ", ".join("h " + slot(i) for i in range(count)) + "]")


def projection(lines, ranks, tag, values):
    project = "to" + tag
    lines.append(f"def {project} : Pair → Nat")
    for i, value in enumerate(values):
        lines.append("  | .p" + number(i) + " => " + number(value))
    for k, count in enumerate(ranks):
        args = [variable(i) for i in range(count)]
        lhs = project + " " + apply("common" + number(k), args)
        rhs = apply(tag + number(k), [f"({project} {x})" for x in args])
        proof = "by " + " <;> ".join([*("cases " + i for i in args), "rfl"]) if args else "rfl"
        lines.append(f"theorem {tag}Row{k}" + parameters(count, "Pair") + f" : {lhs} = {rhs} := {proof}")
    lines += [f"def {tag}Map : Images.Map common {tag} where", f"  project := {project}",
              f"  target := {tag}Pointwise", "  compatible := by", "    intro f", "    cases f <;> intro x"]
    for k, count in enumerate(ranks):
        lines.append("    · exact " + apply(tag + "Row" + number(k), picks("x", count)))


def trees(lines, ranks, trace):
    for i, (op, children) in enumerate(trace):
        require(len(children) == ranks[op] and all(c < i for c in children), "trace",
                "Supply earlier children in each required position.")
        lines.append(f"def t{i} : Tree sig := " + node(op, [f"t{number(c)}" for c in children]))


def node(op, args):
    if not args:
        return ".node .f" + number(op) + " Fin.elim0"
    body = args[-1]
    for i in reversed(range(len(args) - 1)):
        body = "if Nat.beq i.val " + number(i) + " then " + args[i] + " else " + body
    return ".node .f" + number(op) + " (fun " + ("i" if len(args) > 1 else "_") + " => " + body + ")"


def source(spec, result):
    ranks = spec["ranks"]
    lines = ["import Images", "namespace LocalCertificate", "open NyeStack NyeStack.Ranked",
             "set_option genInjectivity false", "set_option maxRecDepth 8192",
             "set_option maxHeartbeats 2500000", "inductive Symbol where | " + alternatives("f", len(ranks)),
             "def sig : Signature := ⟨Symbol,fun f => match f with"]
    lines.append("  " + " ".join(f"| .f{i} => {number(k)}" for i, k in enumerate(ranks)) + "⟩")
    roots = []
    for tag in ("left", "right"):
        side = spec[tag]
        algebra(lines, ranks, tag, "Nat", len(side["read"]), side["tables"])
        lines.append(f"def {tag}Read (x : Nat) : Nat :=\n  " + lookup("x", list(map(number, side["read"]))))
        lawful(lines, ranks, tag)
        roots.append(tag + "Pointwise")
    trees(lines, ranks, result["trace"])
    statement = "Agrees left right leftRead rightRead"
    if result["verdict"] == "refuted":
        t = number(result["witness"])
        value = number(result["output"][0])
        lines += ["theorem distinguish : ¬" + statement + " := by", f"  apply refute t{t}", "  intro h",
                  f"  have bad : true = false := congrArg (fun x => Nat.beq x {value}) h", "  cases bad"]
        roots.append("distinguish")
    else:
        pairs = result["pairs"]
        n = len(pairs)
        lines += ["inductive Pair where | " + alternatives("p", n), "def code : Pair → Nat"]
        for i in range(n):
            lines.append(f"  | .p{i} => {i}")
        rows = [[result["image"][op][args] for args in product(range(n), repeat=count)]
                for op, count in enumerate(ranks)]
        algebra(lines, ranks, "common", "Pair", n, rows)
        for j, tag in enumerate(("left", "right")):
            projection(lines, ranks, tag, [p[j] for p in pairs])
        lines += ["theorem answer : " + statement + " :=",
                  "  Images.agree leftMap rightMap leftRead rightRead (by intro x; cases x <;> rfl)"]
        roots.append("answer")
        for j, (left, right) in enumerate(pairs):
            witness = f"actual{j}"
            lines.append(f"theorem {witness} : fold left t{j} = {number(left)} ∧ fold right t{j} = {number(right)} :="
                         " ⟨rfl,rfl⟩")
            roots.append(witness)
    if result["collision"]:
        op, args, hole, a, b, value = result["collision"]
        children = ["x" if i == hole else "t" + number(v) for i, v in enumerate(args)]
        lines += ["def probe (x : Tree sig) : Tree sig := " + node(op, children),
                  "theorem lost : ¬Factors (fun t => leftRead (fold left t))",
                  "    (fun t => leftRead (fold left (probe t))) := by",
                  f"  apply Images.split left leftRead probe t{number(a)} t{number(b)} rfl",
                  "  intro h", f"  have bad : true = false := congrArg (fun x => Nat.beq x {number(value)}) h",
                  "  cases bad"]
        roots.append("lost")
    lines.append("end LocalCertificate")
    return ("\n".join(lines) + "\n").encode(), ["LocalCertificate." + r for r in roots]

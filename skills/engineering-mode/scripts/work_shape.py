"""Validate ordered terms and check concrete offers with the installed Lean decision procedure."""

from pathlib import Path
from tempfile import TemporaryDirectory

from engine_io import MIB, Replay, exact, require, sha, tools

REFS = Path(__file__).resolve().parents[1] / "references"


def array(items, limit, field):
    require(type(items) is list and len(items) <= limit, field, f"Supply a list of at most {limit} entries.")
    return items


def identifier(value, field):
    require(type(value) is int and 0 <= value < 256, field, "Use an integer identifier in 0 through 255.")
    return value


def signature(entries):
    require(array(entries, 256, "signature"), "signature", "Supply the receiver's typed signature.")
    for i, item in enumerate(entries):
        field = f"signature[{i}]"
        exact(item, "result args", field)
        identifier(item["result"], field)
        for sort in array(item["args"], 8, field):
            identifier(sort, field)
    return entries


def parse(sig, term, field, *, variables=None, depth=0):
    """Each ground subtree is self-delimiting because every constructor has a fixed rank."""
    require(depth <= 16, field, "Split the tree at a typed premise before depth 17.")
    if variables is not None and type(term) is dict:
        exact(term, "variable sort", field)
        n = identifier(term["variable"], field)
        sort = identifier(term["sort"], field)
        require(variables.setdefault(n, sort) == sort, field, "Use one sort for every occurrence of a variable.")
        return sort
    require(array(term, 9, field), field, "Start each node with its symbol number.")
    op = identifier(term[0], field)
    require(op < len(sig), field, "Use a symbol from the approved signature.")
    symbol = sig[op]
    require(len(term) == 1 + len(symbol["args"]), field, "Preserve every declared argument, including repeats.")
    for i, (expected, child) in enumerate(zip(symbol["args"], term[1:]), 1):
        location = f"{field}[{i}]"
        sort = parse(sig, child, location, variables=variables, depth=depth + 1)
        require(sort == expected, location, "Supply an argument of the receiver's required sort.")
    if depth == 0:
        require(len(flat(term)) <= 128, field, "Use at most 128 symbols per term.")
    return symbol["result"]


def match(sig, pattern, goal, env):
    """One-sided matching against a ground question, with shared nonlinear variables."""
    if type(pattern) is dict:
        if sig[goal[0]]["result"] != pattern["sort"]:
            return False
        return env.setdefault(pattern["variable"], goal) == goal
    return pattern[0] == goal[0] and all(match(sig, p, g, env) for p, g in zip(pattern[1:], goal[1:]))


def fill(pattern, env):
    if type(pattern) is dict:
        return env[pattern["variable"]]
    return [pattern[0], *(fill(p, env) for p in pattern[1:])]


def flat(term):
    if type(term) is dict:
        return [term]
    return [term[0], *(x for child in term[1:] for x in flat(child))]


def number(n):
    require(type(n) is int and 0 <= n < 2**64, "normal form", "Keep normalized indices and costs in range.")
    return str(n)


def sequence(values):
    return "[" + ",".join(values) + "]"


def numbers(values):
    return sequence(map(number, values))


def pattern(term):
    return sequence(".symbol " + number(t) if type(t) is int else ".argument " + number(t["variable"])
                    for t in flat(term))


def boolean(value):
    return "true" if value else "false"


class Certificate:
    """No input strings become Lean identifiers, snippets or filenames."""

    def __init__(self):
        self.lines = ["import WorkPlan", "open NyeStack.WorkPlan", "set_option maxRecDepth 8192",
                      "set_option maxHeartbeats 1200000"]
        self.ids = {}
        self.count = 0
        self.size = 0

    def intern(self, value):
        return self.ids.setdefault(value, len(self.ids) + 1)

    def proof(self, text):
        self.lines.append("example : " + text + " := rfl")

    def offer(self, client, method, env, rows, pins, required, proposed, decision):
        """Check every substituted port in order, its active version, budget and full readiness."""
        i = number(self.count)
        self.count += 1
        scope = number(self.intern(("scope", decision["scope"])))
        start = len(self.lines)
        self.lines.append("namespace Offer" + i)
        body = "[]"
        for n, arg in sorted(env.items(), reverse=True):
            body = "if n = " + number(n) + " then " + numbers(flat(arg)) + " else " + body
        self.lines.append("def e : Env := fun " + ("n" if env else "_") + " => " + body)
        facts = ["⟨" + scope + "," + numbers(flat(q)) + "," + number(self.intern(("v", v))) + "⟩"
                 for v, q in rows.items()]
        self.lines.append("def active : List Fact := " + sequence(facts))
        ports = []
        for j, (ask, selected, result) in enumerate(zip(method["ports"], pins, decision["ports"], strict=True)):
            port = "slot" + number(j)
            choice = "none" if selected is None else "some " + number(self.intern(("v", selected)))
            self.lines.append("def " + port + " : Port := ⟨" + pattern(ask) + "," + choice + "⟩")
            ports.append(port)
            self.proof(f"fill e {port}.request = " + numbers(flat(result["goal"])))
            self.proof(f"supported {scope} e active {port} = " + boolean(result["live"]))
        def guides(values):
            return numbers(self.intern(("guide", name)) for name in values)
        args = [numbers(flat(client["goal"])), pattern(method["conclusion"]), sequence(ports),
                guides(required), guides(proposed), number(decision["spent"]), number(method["cost"]),
                number(client["budget"]), number(client["deadline"])]
        self.lines.append("def job : Offer := ⟨" + ",".join(args) + "⟩")
        time = number(decision["at"])
        self.proof("fill e job.conclusion = job.expected")
        self.proof(f"canOffer {time} job e = " + boolean(decision["within"]))
        self.proof(f"ready {scope} {time} e active job = " + boolean(decision["ready"]))
        waiting = sequence(p for p, r in zip(ports, decision["ports"], strict=True) if not r["live"])
        self.proof(f"residual {scope} e active job.ports = " + waiting)
        self.lines.append("end Offer" + i)
        self.size += sum(len(line) for line in self.lines[start:])
        require(self.size <= MIB, "certificate", "Split the work before checking this batch.")

    def check(self, lean, files, approved):
        require(tools(lean, files) == approved, "tools", "Restore the pinned Lean pair for this plan.")
        code = ("\n".join(self.lines) + "\n").encode()
        require(len(code) <= MIB, "certificate", "Split this request into smaller independently pinned work lists.")
        with TemporaryDirectory() as tmp:
            runner = Replay(Path(tmp).resolve(), lean)
            version = runner.version()
            modules = {}
            for name in ("EngineRead", "WorkPlan"):
                source = files.read(REFS / (name + ".lean"), MIB, name)
                modules[name] = runner.check(name, source, b"")
            runner.check("Offers", code, b"")
        return dict(offers=self.count, lean=version, modules=modules, certificate=sha(code))

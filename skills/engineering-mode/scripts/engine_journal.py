"""Project an enrolled journal of Lean applications onto the read-only support calculus."""

import re

from engine_io import LIMITS, decode, encode, exact, key, natural, pin, require

NAME = r"v(?:0|[1-9][0-9]{0,8})"
HEADER = re.compile(r"^theorem (q?" + NAME + r") : (.+?) := ", re.M)
AXIOM = "'{}' does not depend on any axioms\n"


def version(name, field):
    require(type(name) is str and re.fullmatch(NAME, name), field,
            "Supply a canonical immutable version such as v0.")
    return int(name[1:])


def sequence(values, where):
    require(type(values) is list and len(values) <= LIMITS["events"], where,
            "Restore a bounded JSON array in its original order.")
    return values


class Proof:
    """Reconstruct every verify event from a separately enrolled, trusted Round module."""

    def __init__(self, source):
        self.source = source.decode("utf-8")
        body, marker, _ = self.source.partition("#print axioms ")
        headers = list(HEADER.finditer(body))
        require(marker and headers and len(headers) <= 2 * LIMITS["rows"], "Proof.lean",
                "Supply a reviewed Round module with theorem headers and an axiom listing.")
        self.header = body[:headers[0].start()]
        require(self.header.endswith("namespace Round\n"), "Proof.lean",
                "Use the Round journal dialect.")
        self.blocks = {}
        for i, item in enumerate(headers):
            name = item[1]
            end = headers[i + 1].start() if i + 1 < len(headers) else len(body)
            require(name not in self.blocks, "Proof.lean", "Give each declaration a unique name.")
            self.blocks[name] = (item[2], body[item.start():end], body[item.end():end])
        self.names = []

    def include(self, row, where):
        name = row["id"]
        require(name in self.blocks, where, "Restore the declaration for this exact version.")
        self.names.append(name)
        term_type, _, body = self.blocks[name]
        require(re.findall(r"\bq?v[0-9]+\b", body) == row["needs"], where + ".needs",
                "Match the exact ordered premise references in the reviewed proof, including repeats.")
        claim = term_type
        if "q" + name in self.blocks:
            claim, _, wrap = self.blocks["q" + name]
            require(row["yes"] and wrap == "⟨_, " + name + "⟩\n", where,
                    "Supply the exact existential introduction for this version.")
            self.names.append("q" + name)
        require(claim.startswith("¬ ") == (not row["yes"]), where + ".yes",
                "Check the polarity against the signed Lean proposition.")
        return term_type, claim

    def render(self):
        source = (self.header + "".join(self.blocks[n][1] for n in self.names) +
                  "".join("#print axioms " + n + "\n" for n in self.names) + "end Round\n")
        output = "".join(AXIOM.format("Round." + n) for n in self.names)
        return source, output

    def verify(self, event, where):
        source, output = self.render()
        require(event["source"] == key(source) and event["output"] == key(output) and
                event["cost"] == len(source.encode()) + len(output.encode()), where,
                "Rebuild the exact proof prefix and its zero-axiom transcript from the enrolled module.")


def steps(data, expected):
    lines = data.splitlines(keepends=True)
    require(0 < len(lines) <= LIMITS["events"], "journal", "Check the event count and byte limit.")
    head = "0" * 64
    for index, line in enumerate(lines, 1):
        field = f"journal:{index}"
        pair = decode(line, field)
        require(type(pair) is list and len(pair) == 2 and encode(pair) + b"\n" == line,
                field, "Restore one canonical [head,event] line with its terminating newline.")
        recorded, event = pair
        head = key([head, event])
        require(recorded == head and type(event) is dict and type(event.get("op")) is str,
                field, "Reconstruct the full journal chain from the zero head.")
        yield field, event
    require(head == expected, "journal.head", "Select the independently authorized operation prefix.")


class Book:
    """Rebuild from the empty book on every read. Search events never insert applications."""

    def __init__(self, packet, proof):
        exact(packet, "arm budget waves" + (" prefix" if "prefix" in packet else ""), "packet")
        natural(packet["budget"], "packet.budget")
        require(type(packet["arm"]) is str, "packet.arm", "Restore the original run specification.")
        self.proof = proof
        self.prefix = packet.get("prefix")
        self.start = 0
        self.next_id = 0
        if "prefix" in packet:
            p = self.prefix
            exact(p, "start attempts fresh sunk scan requests kept", "packet.prefix")
            for name in ("start", "attempts", "fresh", "sunk", "scan"):
                natural(p[name], "packet.prefix." + name)
            self.start = p["start"]
            self.next_id = p["fresh"]
            sequence(p["kept"], "packet.prefix.kept")
        self.asks = [(n, q) for n, wave in enumerate(sequence(packet["waves"], "packet.waves"), self.start)
                     for q in sequence(wave, "packet.wave")]
        self.asked = 0
        self.requests = {}
        self.rows = {}
        self.types = {}
        self.claims = {}
        self.dead = set()
        self.live = set()
        self.edits = []
        self.pending = None
        self.prior = None
        self.last = ""
        self.checked = set()
        self.closed = False

    def ask(self, q, request, field):
        require(type(q) is list and q and key(q) not in self.requests, field,
                "Use distinct original questions in the enrolled wave order.")
        self.requests[key(q)] = request

    def restart(self, e, field):
        p = self.prefix
        exact(e, "op start attempts cost prior", field)
        for name in ("start", "attempts", "cost"):
            natural(e[name], field + "." + name)
        require(p is not None and not self.last and e["prior"] == key(p) and
                e["start"] == p["start"] and e["attempts"] == p["attempts"] and
                e["cost"] == p["sunk"] + p["scan"] + len(encode(p)), field,
                "Restore the separately enrolled restart prefix and its acquisition identity.")
        self.prior = e["prior"]
        for i, q in enumerate(sequence(p["requests"], "packet.prefix.requests")):
            self.ask(q, key(["kept", self.prior, i, q]), field)

    def support(self):
        active = set()
        for name, row in self.rows.items():
            if row["origin"] not in self.dead and all(x in active for x in row["needs"]):
                active.add(name)
        return active

    def add(self, r, field):
        exact(r, "id q yes how data needs origin", field)
        name, origin = r["id"], r["origin"]
        number = version(name, field + ".id")
        version(origin, field + ".origin")
        require(self.pending and self.pending[1]["file"] != "cold" and type(r["yes"]) is bool
                and type(r["how"]) is str and name not in self.rows and len(self.rows) < LIMITS["rows"]
                and key(r["q"]) in self.requests, field,
                "Use a fresh typed declaration for a recorded request in a checked batch.")
        if self.pending[1]["file"] == "rebuilt":
            require(self.prior and number < self.next_id, field, "Restore a retained restart version.")
        else:
            require(number == self.next_id, field, "Issue the next fresh version without retargeting.")
            self.next_id += 1
        for k in sequence(r["needs"], field + ".needs"):
            version(k, field + ".needs")
            require(k in self.live, field + ".needs", "Use only earlier, live premise versions.")
        term, claim = self.proof.include(r, field)
        if origin != name:
            old = self.rows.get(origin)
            require(old and old["origin"] == origin and old["needs"] and origin not in self.dead
                    and all(self.rows[x]["origin"] != origin for x in self.live)
                    and all(encode(old[k]) == encode(r[k]) for k in ("q", "yes", "how", "data"))
                    and term == self.types[origin] and claim == self.claims[origin]
                    and [self.types[i] for i in old["needs"]] == [self.types[i] for i in r["needs"]],
                    field + ".origin", "Restore only an unsupported application at identical ordered types.")
        self.types[name], self.claims[name] = term, claim
        self.rows[name] = r
        self.live.add(name)
        self.edits.append(("issue" if origin == name else "restore", name))

    def finish(self):
        if self.pending:
            field, event = self.pending
            self.proof.verify(event, field)
            if event["file"] == "rebuilt":
                require(self.prior and encode(list(self.rows.values())) == encode(self.prefix["kept"]),
                        field, "Recheck every retained version of the exact prefix.")
            self.pending = None

    def point(self, e, field):
        exact(e, "op stage live answers", field)
        require(type(e["stage"]) is str and self.live == self.support() and sorted(self.live) == e["live"],
                field + ".live", "Rebuild the exact live set after every correction.")
        answers = []
        for q in self.requests:
            signs = {self.rows[k]["yes"] for k in self.live if key(self.rows[k]["q"]) == q}
            require(len(signs) <= 1, field, "Resolve incompatible signs for this request.")
            answers.append(("proved" if True in signs else "refuted") if signs else "open")
        require(answers == e["answers"], field + ".answers",
                "Recompute every answer in original request order at this cut.")

    def step(self, field, e):
        op = e["op"]
        require(op in {"restart", "ask", "call", "skip", "verify", "prove", "withdraw", "point"},
                field + ".op", "Only supported journal events may enter this formal profile.")
        require(not self.closed and (self.last or self.prefix is None or op == "restart")
                and (self.last != "restart" or (op == "verify" and e.get("file") == "rebuilt")),
                field, "Use an intact restart and end the journal after cold verification.")
        if op != "prove":
            self.finish()
        if op == "restart":
            self.restart(e, field)
        elif op == "ask":
            exact(e, "op wave q request", field)
            natural(e["wave"], field + ".wave")
            require(self.asked < len(self.asks) and encode(self.asks[self.asked]) == encode([e["wave"], e["q"]])
                    and e["request"] == key([e["wave"], e["q"]]), field, "Restore the enrolled wave and request.")
            self.asked += 1
            self.ask(e["q"], e["request"], field)
        elif op in ("call", "skip"):
            if op == "call":
                exact(e, "op query limit input task cost reply", field)
                for k in ("limit", "cost"):
                    natural(e[k], field + "." + k)
                pin(e["input"], field + ".input")
                require(type(e["task"]) is str and type(e["reply"]) is dict,
                        field, "Keep the original search envelope.")
            else:
                exact(e, "op request", field)
            ref = e["query" if op == "call" else "request"]
            require(type(ref) is str and ref in self.requests, field, "Restore the referenced question.")
        elif op == "verify":
            exact(e, "op file source output cost", field)
            natural(e["cost"], field + ".cost")
            tag = e["file"]
            require(type(tag) is str and re.fullmatch(r"wave[0-9]+|restore[0-9]+|newroot|rebuilt|cold", tag)
                    and tag not in self.checked and (tag != "rebuilt" or self.last == "restart"),
                    field, "Use a fresh supported verification batch.")
            self.checked.add(tag)
            self.pending = field, e
            self.closed = tag == "cold"
            require(not self.closed or (self.last == "point" and self.asked == len(self.asks)),
                    field, "Complete all scheduled requests before cold replay.")
        elif op == "prove":
            exact(e, "op row", field)
            self.add(e["row"], field + ".row")
        elif op == "withdraw":
            exact(e, "op name", field)
            version(e["name"], field + ".name")
            require(e["name"] in self.live, field, "Withdraw a live version by its original name.")
            self.dead.add(self.rows[e["name"]]["origin"])
            self.live = self.support()
            self.edits.append(("withdraw", e["name"]))
        else:
            self.point(e, field)
        self.last = op

    def project(self, data, head):
        for field, event in steps(data, head):
            self.step(field, event)
        self.finish()
        require(self.last == "point" or self.closed, "journal",
                "Select a completed observation point or its cold replay.")
        require(self.proof.render()[0] == self.proof.source, "Proof.lean",
                "Use exactly the declarations verified at this checkpoint.")
        return self

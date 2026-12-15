"""Read-only stdio tools for one worker. The controller supplies no answer key or grader."""

from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


def tool(name, description, **properties):
    return {"name": name, "description": description,
            "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
            "inputSchema": {"type": "object", "additionalProperties": False,
                            "required": list(properties), "properties": properties}}


TOOLS = [
    tool("load_guide", "Read one complete installed SKILL.md by skill name.", skill={"type": "string"}),
    tool("plan_route", "Run the installed decision planner for required guides, candidates and open questions."),
    tool("submit_check", "Record the requested intermediate check object before deciding.", value={"type": "object"}),
    tool("decide", "Commit the answer object once and receive the next task if any.", value={"type": "object"}),
]


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("Repeated field")
        result[k] = v
    return result


def decode(raw):
    value = json.loads(raw, object_pairs_hook=unique)
    json.dumps(value, allow_nan=False)
    return value


class Bridge:
    def __init__(self, packet, log):
        self.packet, self.log = packet, log
        self.pos = self.calls = 0
        self.reveal()

    def emit(self, kind, **fields):
        row = dict(worker=self.packet["worker"], generation=self.packet["generation"], kind=kind, **fields)
        self.log.write(json.dumps(row, allow_nan=False) + "\n")
        self.log.flush()

    def reveal(self):
        self.checked = False
        self.step = self.packet["steps"][self.pos]
        self.emit("fact", decision=self.step["id"])

    def call(self, name, args):
        self.calls += 1
        if self.calls > 20 or self.pos == len(self.packet["steps"]):
            raise ValueError("Closed worker or exhausted call limit")
        skills = Path(self.packet["skills"])
        if name == "load_guide" and set(args) == {"skill"}:
            skill = args["skill"]
            if not isinstance(skill, str) or skill not in self.packet["guides"]:
                raise ValueError("Unknown guide")
            data = (skills / skill / "SKILL.md").read_bytes()
            digest = sha256(data).hexdigest()
            if digest != self.packet["guides"][skill]["sha256"]:
                raise ValueError("Guide changed")
            self.emit("load", skill=skill, sha256=digest)
            return data.decode("utf-8")
        if name == "plan_route" and not args:
            api = run_path(str(skills / "engineering-mode/scripts/route.py"))
            data, rev = api["REG"]["load"]()
            plan = api["plan"](data, rev, self.step["prompt"])
            return json.dumps({k: plan[k] for k in ("state", "required", "inspect", "questions")})
        if name not in ("submit_check", "decide") or set(args) != {"value"} or type(args["value"]) is not dict:
            raise ValueError("Use a single check or answer object as value")
        checking = name == "submit_check"
        if checking and self.checked:
            raise ValueError("The first check is already on record")
        self.emit("check" if checking else "decision", decision=self.step["id"], value=args["value"])
        if checking:
            self.checked = True
            return "Check recorded. Commit the answer with decide."
        self.pos += 1
        if self.pos == len(self.packet["steps"]):
            return "Complete. Stop here."
        self.reveal()
        return "Next task for this same worker. " + self.step["prompt"]

    def respond(self, msg):
        method = msg["method"]
        params = msg.get("params", {})
        if method == "initialize":
            return {"protocolVersion": params.get("protocolVersion", "2025-03-26"),
                    "capabilities": {"tools": {}}, "serverInfo": {"name": "trial", "version": "1"}}
        if method == "tools/list":
            return {"tools": TOOLS}
        if method == "tools/call":
            try:
                text = self.call(params["name"], params.get("arguments", {}))
            except (KeyError, ValueError, OSError, TypeError) as exc:
                self.emit("action", effect="invalid trial call")
                return {"isError": True, "content": [{"type": "text", "text": str(exc)}]}
            return {"content": [{"type": "text", "text": text}]}
        return {"resources/list": {"resources": []}, "resources/templates/list": {"resourceTemplates": []},
                "ping": {}}.get(method)


def main(path):
    packet = decode(path.read_bytes())
    with path.with_suffix(".events").open("x", encoding="utf-8") as log:
        bridge = Bridge(packet, log)
        for raw in sys.stdin:
            message = decode(raw)
            if "id" not in message:
                continue
            response = bridge.respond(message)
            reply = {"jsonrpc": "2.0", "id": message["id"]}
            if response is None:
                reply["error"] = {"code": -32601, "message": "Unsupported method"}
            else:
                reply["result"] = response
            print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

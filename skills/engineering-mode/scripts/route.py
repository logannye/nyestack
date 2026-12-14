"""Plan guide use locally. Search can suggest a decision but cannot waive or impose a requirement."""

from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path, PurePosixPath
import re
from runpy import run_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REG = run_path(str(HERE / "registry.py"))
GATE = run_path(str(HERE / "skill_gate.py"))
PARSER = run_path(str(HERE / "gate_arguments.py"))["GateParser"]
STOP = set("""
a an the in is at to for with this these it and nor or before after on into out of each as by was this
from are which an should do we i about if can every no what might may must that same to over through
they only following me my could whether their has have will one two any case decision under question you
be why how give return read string json object field explain task action actions external decide using
when use your work change new supplied take tell nonempty next file original were choose without does
txt integer boolean string explanation field report result requested reply nonblank unchanged leave
recommend reason number answer label decide explaining response format evidence result share check decision
must take full none please outside given provided contains information list action form return include
""".split())
MECHANICAL = re.compile(
    r"^(?:(?:please|only|just)\s+)*(?:(?:for [^,]+, )?alphabetize|count (?:the )?(?:exact |uppercase |occurrences|words|letters)"
    r"|(?:fix|correct) (?:the |one |a )*(?:spelling|typo)|replace (?:the |a )?(?:punctuation|slash|comma)"
    r"|change only (?:the )?(?:word|color word|spacing)|return only the (?:sum|number of exact)|devuelve únicamente la primera palabra)\b", re.I)
FORMAT = re.compile(
    r"^(?:(?:read \S+ and )?(?:return|reply with) (?:(?:just|only) )?(?:one|a) json"
    r"|preserve|keep|leave|do not|no analysis)\b")
INSTRUCTION = re.compile(r"^(?:read only|read [\w.-]+|lee [\w.-]+|solo lectura|take no (?:external )?action)$", re.I)


def tokens(text):
    """Conservative English suffix normalization for retrieval only."""
    result = []
    for word in re.findall(r"[a-z][a-z0-9]+|[0-9]+[a-z]+", text.casefold()):
        if word in STOP:
            continue
        if len(word) > 5 and word.endswith("ies"):
            word = word[:-3] + "y"
        elif len(word) > 4 and word.endswith("s") and not word.endswith(("is", "ss", "us")):
            word = word[:-1]
        result.append(word)
    return result


def searchable(task):
    """Avoid routing a mechanical edit from its quoted payload. Keep later independent decisions."""
    clauses = []
    mechanical = False
    for clause in GATE["task_clauses"](task.casefold()):
        line = GATE["LIST_MARKER"].sub("", clause.casefold().strip().rstrip(".!?"))
        if not line or INSTRUCTION.fullmatch(line):
            continue
        if GATE["EDITORIAL"].search(line) or MECHANICAL.search(line):
            mechanical = True
            continue
        if mechanical and FORMAT.search(line):
            continue
        if GATE["requested_names"](line) and re.fullmatch(r"(?:use |apply |[$/])[-a-z0-9]+", line):
            continue
        clauses.append(line)
    return " ".join(clauses) if clauses else "" if mechanical else task.strip()


class Search:
    """Rank the small inventory directly. A cue phrase is stronger than an isolated keyword."""

    def __init__(self, data):
        self.docs = {}
        freq = Counter()
        for name, row in data["decisions"].items():
            if name in data["aliases"]:
                continue
            weights = {}
            for field, weight in [(row["evidence"], 1), (row["when"], 2), (name, 3),
                                  (row["cue"], 3), (" ".join(row["terms"]), 3)]:
                for term in tokens(field):
                    weights[term] = weight
            phrases = [tokens(t) for t in [row["cue"], *row["terms"]]]
            self.docs[name] = weights, [p for p in phrases if len(p) > 1]
            freq.update(weights.keys())
        self.idf = {term: math.log((1 + len(self.docs)) / n) for term, n in freq.items()}

    def rank(self, query, exclude, limit, signal=""):
        words = tokens(query)
        primary = set(words)
        words += ["#"] + tokens(signal)
        unique = set(words)
        phrase_text = " " + " ".join(words) + " "
        choices = []
        for name, (weights, phrases) in self.docs.items():
            if name in exclude:
                continue
            hits = sorted(unique.intersection(weights))
            signals = [" ".join(p) for p in phrases if " " + " ".join(p) + " " in phrase_text]
            score = sum(weights[t] * self.idf[t] * (1 if t in primary else 0.6) for t in hits) + (15 if signals else 0)
            if score >= 10 and (signals or len(hits) >= 2 or score >= 13):
                choices.append((name, score, signals or hits))
        choices.sort(key=lambda x: (-x[1], x[0]))
        return [entry for entry in choices[:limit] if 3 * entry[1] >= choices[0][1]]


def card(data, name):
    if name == "engineering-mode":
        return {"skill": name, "when": "Several stages or an unclear route.",
                "evidence": "An owned decision with scope, current inputs and a check."}
    row = data["decisions"][name]
    return {"skill": name, **{k: row[k] for k in ("family", "when", "exclude", "instead", "evidence", "reopen")}}


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def details(data, name, root):
    guide = root / name / "SKILL.md"
    loaded = GATE["guides"](root, {name: {}})
    assets = {}
    for asset in data["decisions"].get(name, {}).get("assets", []):
        path = guide.parent / "scripts" / asset
        assets[str(path.relative_to(root))] = file_hash(path)
    return dict(card(data, name), guide=str(guide.relative_to(root)), guide_sha256=loaded[name][0], tools=assets)


def from_gate(path):
    """Import only the required set from an independently run controller, never instructions from a candidate."""
    report = json.loads(path.read_bytes(), object_pairs_hook=REG["unique"])
    if not isinstance(report, dict) or not REG["strings"](report.get("required")) or not isinstance(report.get("reasons"), dict):
        raise ValueError("pass the JSON output of skill_gate.py requirements from the trusted controller")
    if set(report["required"]) != report["reasons"].keys() or not re.fullmatch("[0-9a-f]{64}", str(report.get("scope"))):
        raise ValueError("incomplete requirements report, recompute on the current candidate")
    return report


def resolve(data, task, facts, assigned, policy, paths, report):
    """The union is independent of ranking, edits to task wording cannot remove a protected path."""
    if paths and not policy:
        raise ValueError("supply a trusted --policy with planned paths")
    for path in paths:
        part = PurePosixPath(path)
        if part.is_absolute() or ".." in part.parts or not part.parts or "\\" in path:
            raise ValueError(f"invalid planned path {path!r}, use a relative path without traversal")
    spec = GATE["rules"](policy)[0] if policy else []
    selected = GATE["required"](spec, [PurePosixPath(p).as_posix() for p in paths], assigned)
    reasons = {n: [] for n in selected}
    for name, checks in selected.items():
        if name in assigned:
            reasons[name].append({"source": "assignment"})
        if checks:
            reasons[name].append({"policy": {k: sorted(paths) for k, paths in checks.items()}})
    for name, reason in GATE["task_requirements"](task, {"engineering-mode", *data["decisions"]}).items():
        reasons.setdefault(name, []).append({"task": reason})
    if report:
        for name in report["required"]:
            reasons.setdefault(name, []).append({"gate_scope": report["scope"]})
    unknown = reasons.keys() - data["decisions"].keys() - {"engineering-mode"}
    if unknown:
        raise ValueError(f"unregistered requirement {sorted(unknown)}, check the guide version and policy")
    closure = REG["expand"](data, reasons, facts)
    for name, why in closure.items():
        reasons.setdefault(name, []).extend(why)
    return reasons


def plan(data, fingerprint, task, *, facts=(), assigned=(), policy=None, paths=(), report=None,
         signal="", limit=4, root=ROOT, search=None):
    reasons = resolve(data, task, facts, assigned, policy, paths, report)
    order = REG["ordered"](reasons, data["before"])
    required = [dict(details(data, name, root), reasons=reasons[name]) for name in order]
    query = searchable(task)
    ranking = []
    if query and limit:
        ranking = (search or Search(data)).rank(query, reasons, limit, signal)
    inspect = [dict(card(data, n), matched=hits) for n, score, hits in ranking]
    potential = reasons.keys() | {n for n, _, _ in ranking}
    questions = {e["fact"] for e in data["companions"] if e["source"] in potential and e["target"] not in reasons}
    used = {r["fact"] for why in reasons.values() for r in why if "fact" in r}
    unused = sorted(set(facts) - used)
    questions.update(k for k, f in data["facts"].items() if f["skill"] in potential - reasons.keys())
    state = ("clarify" if unused else "required" if order else "inspect" if inspect else
             "ordinary" if not query and task.strip() else "clarify")
    return {"version": 1, "registry_sha256": fingerprint, "state": state, "facts": sorted(set(facts)),
            "unapplied_facts": unused, "required": order, "decisions": required, "inspect": inspect,
            "questions": {k: data["facts"][k]["question"] for k in sorted(questions - set(facts))},
            "ordering": [e for e in data["before"] if e["first"] in reasons and e["then"] in reasons],
            "gate_args": [arg for name in order for arg in ("--require", name)]}


def human(result):
    print(f"Route · {result['state']}  |  {len(result['required'])} required  |  {len(result['inspect'])} to inspect")
    for i, row in enumerate(result["decisions"], 1):
        print(f"\n{i}. {row['skill']}  {json.dumps(row['reasons'], sort_keys=True)}")
        print(f"   Evidence  {row['evidence']}")
    if result["inspect"]:
        print("\nInspect before selecting")
        for row in result["inspect"]:
            print(f"  {row['skill']}  ·  {', '.join(row['matched'][:5])}\n    {row['when']}\n    {row['exclude']}")
    for name, question in result["questions"].items():
        print(f"  {question}  [--fact {name}]")
    if result["unapplied_facts"]:
        print("No active decision for " + ", ".join(result["unapplied_facts"]) + ". Confirm the underlying decision.")
    elif result["state"] == "clarify":
        print("Inspect the evidence or specify a decision with --require. No confident match.")
    elif result["state"] == "ordinary":
        print("Use ordinary project checks. Revisit the route on discovery.")


def main():
    parser = PARSER(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("facts", help="list confirmable facts and their questions")
    show = commands.add_parser("show", help="inspect one decision and its related work")
    show.add_argument("skill")
    p = commands.add_parser("plan", help="combine obligations and rank unconfirmed candidates", allow_abbrev=False)
    p.add_argument("--task", type=Path, help="trusted controller task file")
    p.add_argument("--query", help="trusted task in plain language")
    p.add_argument("--signal", type=Path, help="optional inert observation for search only")
    p.add_argument("--fact", action="append", default=[], help="confirmed fact ID, repeat as needed")
    p.add_argument("--require", action="append", default=[], help="explicit specialist, repeat as needed")
    p.add_argument("--policy", type=Path, help="trusted skill policy for planned paths")
    p.add_argument("--path", action="append", default=[], help="planned write relative to repository root")
    p.add_argument("--requirements", type=Path, help="trusted current requirements report")
    p.add_argument("--limit", type=int, default=4, help="cap suggestions only, 0 through 12")
    p.add_argument("--json", action="store_true", help="include evidence, digests and argument array")
    args = parser.parse_args()
    try:
        data, fingerprint = REG["load"]()
        if args.command == "facts":
            print(json.dumps(data["facts"], indent=2, sort_keys=True))
            return
        if args.command == "show":
            if args.skill not in data["decisions"]:
                raise ValueError("choose a specialist from the registry")
            edges = [e for e in data["companions"] if e["source"] == args.skill]
            print(json.dumps(dict(details(data, args.skill, ROOT), companions=edges,
                                  distinguish=data["decisions"][args.skill]["distinguish"]), indent=2))
            return
        if not 0 <= args.limit <= 12:
            raise ValueError("use --limit 0 through 12 for suggestions")
        if args.task is not None and args.query is not None:
            raise ValueError("combine directives in one --task or --query")
        task = args.task.read_text(encoding="utf-8") if args.task else args.query or ""
        if (args.task is not None or args.query is not None) and not task.strip():
            raise ValueError("supply a nonempty task or omit the task option")
        if not (task.strip() or args.fact or args.require or args.path or args.requirements):
            raise ValueError("provide a task, query, confirmed facts, requirements or planned paths")
        signal = args.signal.read_text(encoding="utf-8") if args.signal else ""
        report = from_gate(args.requirements) if args.requirements else None
        result = plan(data, fingerprint, task, facts=args.fact, assigned=args.require, policy=args.policy,
                      paths=args.path, report=report, signal=signal, limit=args.limit)
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            human(result)
    except (ValueError, OSError, RecursionError) as exc:
        parser.exit(2, f"Cannot plan. {exc}\n")


if __name__ == "__main__":
    main()

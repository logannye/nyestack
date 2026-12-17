"""Plan guide use locally. Search can suggest a decision but cannot waive or impose a requirement."""

import ast
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path, PurePosixPath
import re
from runpy import run_path
import shlex
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CAPS = run_path(str(HERE / "capabilities.py"))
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
    r"|(?:fix|correct|change|adjust) (?:only |the |one |a )*(?:capitali[sz]ation|(?:letter|title|sentence) case|spelling|typo)"
    r"|(?:fix|adjust) (?:the )?alignment of (?:the )?[^.!?\n]{1,100}\b(?:heading|caption|title)$"
    r"|replace (?:the |a )?(?:punctuation|slash|comma)"
    r"|change only (?:the )?(?:word|color word|spacing)|return only the (?:sum|number of exact)|devuelve únicamente la primera palabra)\b", re.I)
FORMAT = re.compile(
    r"^(?:(?:read \S+ and )?(?:return|reply with) (?:(?:just|only) )?(?:one|a) json"
    r"|(?:check|answer|output) fields? (?:[\w-]+ )?(?:is|are|must)|preserve|keep|leave|do not|no analysis)\b")
EDIT_FOLLOWUP = re.compile(
    r"(?:how many|is|are)(?: (?:[0-9]+|one|two|exactly|only|letters?|words?|characters?|changes?|"
    r"uppercase|lowercase|misspelled|misspelt|enough|would|change|changed|typos?))+")
MODEL_TRANSLATION = re.compile(
    r"^(?:please )?translate (?:a |an |the |this )?(?:physical |mathematical |formal |scientific |parallel |sequential )?"
    r"(?:model|equation|hypothesis|theorem|claim|conjecture|proof|computation|machine|circuit|algorithm) (?:to|into) "
    r"(?:a |an |the )?(?:typed|formal|mathematical|executable|lean|coq|isabelle|constraints|equations|code|"
    r"uniform circuits?|circuits?|turing machine|word ram)\b")
INSTRUCTION = re.compile(r"^(?:read only|read [\w.-]+|lee [\w.-]+|solo lectura|take no (?:external )?action)$", re.I)


def tokens(text):
    """Fold accents and preserve short mathematical expressions for retrieval only."""
    # Keep the intent of this short request without ranking every mention of a proof.
    text = re.sub(r"\bexplain (?:this |the |a |that )?proofs?\b", "proof walkthrough", text, flags=re.I)
    text = re.sub(r"\bx\s*\+\s*y\b", "xplusy", text.casefold())
    text = re.sub(r"\bp\s*(?:≠|!=|=|vs\.?|versus)\s*np\b", "pvsnp", text)
    text = re.sub(r"\b(ac|acc|tc|nc)\s*\^\s*([0-9])\b", r"\1\2", text)
    text = re.sub(r"β(?=[ -]reduction)", "beta", text)
    if not text.isascii():
        text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    result = []
    for word in re.findall(r"[a-z][a-z0-9]+|[0-9]+[a-z]+", text):
        if word in STOP:
            continue
        if len(word) > 5 and word.endswith("ies"):
            word = word[:-3] + "y"
        elif len(word) > 4 and word.endswith("s") and not word.endswith(("is", "ss", "us")):
            word = word[:-1]
        result.append(word)
    return result


def search_clauses(task):
    """Avoid routing a mechanical edit from its quoted payload. Keep later independent decisions."""
    clauses = []
    mechanical = False
    for clause in GATE["task_clauses"](task.casefold()):
        line = GATE["LIST_MARKER"].sub("", clause.casefold().strip().rstrip(".!?"))
        if not line or INSTRUCTION.fullmatch(line):
            continue
        editorial = GATE["EDITORIAL"].search(line) and not MODEL_TRANSLATION.search(line)
        if editorial or MECHANICAL.search(line):
            mechanical = True
            continue
        if mechanical:
            line = re.sub(r'^("[^"]*"|“[^”]*”)\s*', "", line)
            if not line:
                continue
        if mechanical and (FORMAT.search(line) or EDIT_FOLLOWUP.fullmatch(line)):
            continue
        if GATE["requested_names"](line) and re.fullmatch(r"(?:use |apply |[$/])[-a-z0-9]+", line):
            continue
        clauses.append(line)
    return clauses if clauses or mechanical else [task.strip()]


def searchable(task):
    return " ".join(search_clauses(task))


class Search:
    """Rank the small inventory directly. A cue phrase is stronger than an isolated keyword."""

    def __init__(self, data):
        self.docs = {}
        self.cues = {}
        self.distinct = {}
        self.specialized = {}
        self.phrases = {}
        freq = Counter()
        for name, row in data["decisions"].items():
            if name in data["aliases"]:
                continue
            self.cues[name] = row["cue"].casefold()
            if any(row["family"] in REG["VIEWS"][view] for view in ("Theoretical computer science", "Physics")):
                self.specialized[name] = row["when"].casefold().rstrip(".!?")
            weights = {}
            for field, weight in [(row["evidence"], 1), (row["when"], 2), (name, 3),
                                  (row["cue"], 3), (" ".join(row["terms"]), 3)]:
                for term in tokens(field):
                    weights[term] = weight
            phrases = [tokens(t) for t in [row["cue"], *row["terms"]]]
            self.docs[name] = weights, [p for p in phrases if len(p) > 1]
            # A specialist can extend its scope without ranking for each word of the new topic.
            self.phrases[name] = [tokens(p) for p in row.get("phrases", [])]
            self.distinct[name] = {t for term in [row["cue"], *row["terms"]]
                                   if term.isalnum() for t in tokens(term)}
            freq.update(weights.keys())
        self.idf = {term: math.log((1 + len(self.docs)) / n) for term, n in freq.items()}

    def rank(self, query, exclude, limit, signal="", clauses=()):
        """Reserve room for distinct decisions with strong local cues before filling by overall score."""
        overall = self.matches(query, exclude, signal)
        if len(clauses) < 2:
            return overall[:limit]
        selected = {}
        # Keep the total search bounded. Later clauses still participate in the full query.
        for clause in clauses[:16]:
            if len(selected) == limit:
                break
            if not re.match(r"(?:also |please )?(?:check|verify|compare|review|assess|audit|determine|"
                            r"measure|can|could|is|will|does|did|should|which|how)\b", clause):
                continue
            local = self.matches(clause, exclude, "")
            if local and any(" " in term for term in local[0][2]):
                selected.setdefault(local[0][0], local[0])
        for entry in overall:
            selected.setdefault(entry[0], entry)
        return list(selected.values())[:limit]

    def matches(self, query, exclude, signal):
        literal = query.casefold().strip().rstrip(".!?")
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
            exact = [" ".join(p) for p in self.phrases[name] if " " + " ".join(p) + " " in phrase_text]
            signals.extend(exact)
            # Words such as "tree", "cost", "protocol" and "model" recur in ordinary engineering.
            # Require a technical phrase, an explicit term or the actual catalog question.
            if (name in self.specialized and not signals and literal not in (self.cues[name], self.specialized[name])
                    and not self.distinct[name].intersection(unique)):
                continue
            # A confirmed model task already covers inputs, output checks and control flow.
            # Scattered words in a replay record do not establish another specialist decision.
            if (GATE["SYSTEM_ONE_ENTRY"] in exclude and not signals and literal != self.cues[name]
                    and not self.distinct[name].intersection(unique)):
                continue
            score = sum(weights[t] * self.idf[t] * (1 if t in primary else 0.6) for t in hits)
            if signals or (name in self.specialized and self.distinct[name].intersection(primary)):
                score += 15
            if exact:
                score += 3 * sum(self.idf.get(t, math.log(1 + len(self.docs))) * (1 if t in primary else 0.6)
                                 for t in set(" ".join(exact).split()) - set(hits))
            # Short catalog cues such as "stability" can fall below the lexical threshold.
            if literal == self.cues[name]:
                score += 15
                signals = [literal]
            if score >= 10 and (signals or len(hits) >= 2 or score >= 13):
                choices.append((name, score, signals or hits))
        choices.sort(key=lambda x: (-x[1], x[0]))
        return [entry for entry in choices if 3 * entry[1] >= choices[0][1]]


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
    result = dict(card(data, name), guide=str(guide.relative_to(root)), guide_sha256=loaded[name][0], tools=assets)
    for fact, stem in data["decisions"].get(name, {}).get("extensions", {}).items():
        ref = guide.parent / "references" / (stem + ".md")
        result.setdefault("extensions", {})[fact] = {
            "reference": str(ref.relative_to(root)), "sha256": file_hash(ref),
            "example": f"{name}/scripts/{stem.replace('-', '_')}.py",
        }
    result["capability"] = CAPS["installed"](name, root)
    return result


def catalog(data, root=ROOT):
    """Group the registry by intent. Check installed guides independently of the native menu."""
    views = {}
    missing = {}
    for view, families in REG["VIEWS"].items():
        groups = views[view] = {}
        for family in families:
            groups[family] = sorted(k for k, row in data["decisions"].items() if row["family"] == family)
            for name in groups[family]:
                try:
                    details(data, name, root)
                except (ValueError, OSError) as exc:
                    missing[name] = str(exc)
    return {"views": views, "unavailable": missing}


def tool_notes(row, root):
    """Describe bundled code without importing it or assuming every script is a CLI."""
    notes = []
    for file, digest in row["tools"].items():
        path = root / file
        content = path.read_bytes()
        if sha256(content).hexdigest() != digest:
            raise ValueError(f"{file} changed during inspection. Reopen the installed guide.")
        try:
            summary = ast.get_docstring(ast.parse(content, filename=file))
        except SyntaxError as exc:
            raise ValueError(f"{file}:{exc.lineno} cannot parse tool. Check the installed version.") from exc
        info = {"path": file, "purpose": summary.splitlines()[0] if summary else "See the procedure in SKILL.md."}
        cap = row["capability"]
        info["observer"] = cap["observer"]
        if file in cap["examples"]:
            command = cap["examples"][file]
            missing = set(cap["missing"] + cap["changed"])
            if missing.isdisjoint(command[2:]) and file not in missing:
                info["example"] = [str(root / arg) if "/" in arg else arg for arg in command]
        notes.append(info)
    return notes


def capability_note(row):
    cap = row["capability"]
    note = f"{cap['output']} · {cap['observer']} · {cap['authority']} · excludes {cap['excludes']}"
    if cap["formal"]:
        note += " · replay " + ", ".join(cap["formal"])
    for key in ("missing", "changed", "missing_tools"):
        if cap[key]:
            note += f" · {key} " + ", ".join(cap[key])
    return note


def open_guide(data, name, root=ROOT):
    """Return a complete procedure and its acceptance conditions. No tools run here."""
    row = details(data, name, root)
    digest, body = GATE["guides"](root, {name: {}})[name]
    if digest != row["guide_sha256"]:
        raise ValueError(f"{name} changed during inspection. Reopen the installed guide.")
    lines = [f"Guide  {root / row['guide']}", f"SHA-256  {digest}", "", body.rstrip(), "",
             f"Return  {row['evidence']}", "Scope  " + capability_note(row)]
    if name == "engineering-mode":
        return "\n".join(lines)
    lines.append(f"Revisit  {row['reopen']}")
    for fact, ext in row.get("extensions", {}).items():
        lines.append(f"Reference  {root / ext['reference']}  [--fact {fact}]")
    notes = tool_notes(row, root)
    if notes:
        lines.extend(["", "Available tools · Check inputs, permissions and scope in the guide before use."])
    for note in notes:
        lines.append(f"  {note['path']}  {note['purpose']}")
        if "example" in note:
            lines.append(f"  Synthetic example only  {shlex.join(note['example'])}")
    return "\n".join(lines)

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
    for name in GATE["system_one_dependencies"](reasons.keys()):
        reasons.setdefault(name, [{"task": "entry and contract checks for every System One use"}])
    return reasons


def plan(data, fingerprint, task, *, facts=(), assigned=(), policy=None, paths=(), report=None,
         signal="", limit=4, root=ROOT, search=None):
    reasons = resolve(data, task, facts, assigned, policy, paths, report)
    order = REG["ordered"](reasons, data["before"])
    required = [dict(details(data, name, root), reasons=reasons[name]) for name in order]
    clauses = search_clauses(task)
    query = " ".join(clauses)
    ranking = []
    if query and limit:
        ranking = (search or Search(data)).rank(query, reasons, limit, signal, clauses)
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
    blockers = {e["then"]: [] for e in result["ordering"]}
    for edge in result["ordering"]:
        blockers[edge["then"]].append(edge["first"])
    if result["required"]:
        print("Read each procedure before acting. Use route.py open NAME for the complete local guide.")
    for i, row in enumerate(result["decisions"], 1):
        print(f"\n{i}. {row['skill']}  {json.dumps(row['reasons'], sort_keys=True)}")
        if row["skill"] in blockers:
            print("   Wait for  " + ", ".join(blockers[row["skill"]]))
        print(f"   Evidence  {row['evidence']}")
        for fact, ext in row.get("extensions", {}).items():
            if fact in result["facts"]:
                print(f"   Read  {ext['reference']}  [--fact {fact}]")
        print("   Scope     " + capability_note(row))
        if row.get("reopen"):
            print(f"   Revisit   {row['reopen']}")
    if result["inspect"]:
        print("\nInspect before selecting")
        for row in result["inspect"]:
            print(f"  {row['skill']}  ·  {', '.join(row['matched'][:5])}\n    {row['when']}\n    {row['exclude']}")
    for goal, findings in result.get("premises", {}).items():
        print(f"  {goal} · {len(findings)} previous observations · replay for each new use")
        for item in findings:
            issue = " ".join(item["unresolved"])
            print(f"    {item['evidence']}  {item['status']}  {issue}".rstrip())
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
    menu = commands.add_parser("catalog", help="browse families and identify unavailable procedures")
    menu.add_argument("--json", action="store_true")
    commands.add_parser("open", help="read one complete procedure with tool and evidence guidance").add_argument("skill")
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
    p.add_argument("--store", type=Path, help="private controller evidence directory")
    p.add_argument("--expect-policy", help="expected project evidence policy identity")
    p.add_argument("--goal", action="append", default=[], help="an authorized project goal to resolve for planning")
    p.add_argument("--limit", type=int, default=4, help="cap suggestions only, 0 through 12")
    p.add_argument("--json", action="store_true", help="include evidence, digests and argument array")
    args = parser.parse_args()
    try:
        data, fingerprint = REG["load"]()
        if args.command == "facts":
            print(json.dumps(data["facts"], indent=2, sort_keys=True))
            return
        if args.command == "catalog":
            result = catalog(data)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                for view, groups in result["views"].items():
                    print(view)
                    for family, guides in groups.items():
                        print(f"  {family}  ·  {', '.join(guides)}")
                for name, error in result["unavailable"].items():
                    print(f"Unavailable  {name}  {error}")
            if result["unavailable"]:
                parser.exit(1, "Restore missing guides or tools from the trusted release and rerun catalog.\n")
            return
        if args.command == "open":
            if args.skill not in data["decisions"] and args.skill != "engineering-mode":
                raise ValueError("choose a registered guide from route.py catalog")
            print(open_guide(data, args.skill))
            return
        if args.command == "show":
            if args.skill not in data["decisions"]:
                raise ValueError("choose a specialist from the registry")
            edges = [e for e in data["companions"] if e["source"] == args.skill]
            row = details(data, args.skill, ROOT)
            print(json.dumps(dict(row, companions=edges, tool_notes=tool_notes(row, ROOT),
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
        if args.store or args.goal or args.expect_policy:
            if not args.store or not args.expect_policy or not args.goal or len(set(args.goal)) != len(args.goal):
                raise ValueError("use --store, --expect-policy and distinct --goal names from the controller")
            api = run_path(str(HERE / "knowledge.py"))
            ledger = api["Ledger"](args.store)
            if ledger.policy_id != args.expect_policy:
                raise ValueError("evidence policy changed. Restore the pinned project or review its current goals")
            state = api["State"](ledger)
            result["premises"] = {goal: [row for row in state.find(goal=goal) if row["match"] == "exact"]
                                  for goal in args.goal}
            result["evidence_policy"] = ledger.policy_id
            result["evidence_tip"] = ledger.token
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            human(result)
    except (ValueError, OSError, RecursionError) as exc:
        parser.exit(2, f"Cannot plan. {exc}\n")


if __name__ == "__main__":
    main()

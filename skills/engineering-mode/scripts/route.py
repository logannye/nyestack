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
CUES = run_path(str(HERE / "research_cues.py"))
interpretations = CUES["interpretations"]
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
CONTEXT = set("""
case change detail example fine first help invitation last library light limit line list look make
name need new note number ordering person program send short small state step text time use who word write
""".split())
MECHANICAL = re.compile(
    r"^(?:(?:please|only|just)\s+)*(?:(?:for [^,]+, )?alphabetize|count (?:the )?(?:exact |uppercase |occurrences|words|letters)"
    r"|(?:fix|correct|change|adjust) (?:only |the |one |a )*(?:capitali[sz]ation|(?:letter|title|sentence) case|spelling|typo)"
    r"|(?:fix|adjust) (?:the )?alignment of (?:the )?[^.!?\n]{1,100}\b(?:heading|caption|title)$"
    r"|(?:change|replace|edit|update) (?:only )?(?:the |a )?(?:[a-z-]+ ){0,2}(?:greeting|salutation)"
    r"|replace (?:only )?(?:the )?date (?:in|on|at) (?:the |a )?(?:[a-z-]+ ){0,4}(?:poster|text|notice|heading|title)"
    r"|(?:put|list|sort) [^.!?\n]{1,90} in alphabetical order"
    r"|replace (?:the |a )?(?:punctuation|slash|comma)"
    r"|change only (?:the )?(?:word|color word|spacing)|return only the (?:sum|number of exact)|devuelve únicamente la primera palabra)\b", re.I)
# A title or pasted passage can contain a strong technical cue.
# Filter presentation edits here only. The gate still examines the full task.
TITLE_EDIT = re.compile(
    r"^(?:(?:please|only|just) )*(?:in [^.!?,]{1,90}, )?"
    r"(?:copy|shorten|alphabetize|proofread|copy[- ]?edit|reword|rename|replace|change|capitalize|translate|format) "
    r"(?:(?:the|this|these|that|a) )?(?:[a-z-]+ ){0,3}(?:titles?|headings?|headlines?|captions?|labels?)\b")
PERSONAL_COPY = re.compile(
    r"^(?:(?:please|only|just) )*(?:(?:suggest|give|list|propose|brainstorm|generate) (?:me )?"
    r"(?:[a-z0-9]+ ){0,3}(?:names|slogans|nicknames) for "
    r"|(?:write|draft|compose|revise) (?:[a-z-]+ ){0,4}(?:thank[- ]you|birthday|farewell|congratulat\w*) "
    r"(?:note|letter|message|card|email)\b)")
EXTRA_ACTION = re.compile(
    r"\b(?:and (?:then )?|then |also )(?:prove|show|derive|implement|explain|determine|test|"
    r"analyze|analyse|compute|calculate|investigate|establish|identify|assess|construct|solve)\b")
FOLLOW_UP = re.compile(
    r"\b(?:can|could|does|what|if|how|why|must|prove|show|test|check|explain|determine|verify|derive|"
    r"implement|classify|compare|compute|resolve|identify|assess|measure|establish|whether|also)\b")
STYLE_ONLY = re.compile(
    r"(?:please )?(?:(?:rewrite|put) (?:that|this|the) sentence in (?:the )?(?:past|present|future) tense"
    r"|(?:make|change|convert|put) (?:that|this|it|the (?:title|headline|heading|caption)) (?:to |in )?"
    r"(?:title|sentence|lower|upper) ?case(?: and (?:keep|preserve|leave) [^.!?]{1,80})?)")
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


def tokens(text, *, keep=()):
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
    for word in re.findall(r"[a-z][a-z0-9]*|[0-9]+[a-z]+", text):
        if (len(word) == 1 or word in STOP) and word not in keep:
            continue
        if len(word) > 5 and word.endswith("ies"):
            word = word[:-3] + "y"
        elif len(word) > 4 and word.endswith("s") and not word.endswith(("is", "ss", "us")):
            word = word[:-1]
        result.append(word)
    return result


# Judge the requested operation outside quotation marks. Keep quoted content in
# an actual verification task, including requests to check a corrected statement.
PAYLOAD = re.compile(
    r"""“[^“”]*”|‘[^‘]*?’(?!\w)|«[^«»]*»|"[^"]*"|(?<!\w)'[^'\n]*'(?!\w)|```.*?```|`[^`]*`""", re.S)
PRESENTATION = re.compile(
    r"\b(?:copy[- ]?edit|proofread|paraphrase|rephrase|reword|typeset|alphabetize|capitaliz\w*|"
    r"spelling|punctuation|(?:fix|edit|check|correct|repair|review) (?:only )?(?:the )?grammar|"
    r"grammatical|misspell\w*|typos?|(?:expand|remove|spell out) (?:the )?contractions?|"
    r"(?:active|passive) voice|(?:sentence|title|lower|upper) ?case|alphabetical order|"
    r"(?:duplicate|repeated|extra|missing) (?:words?|spaces?|letters?)|"
    r"(?:shorten|edit|polish|rewrite|format|reformat|translate) (?:that|this|the|my) "
    r"(?:quoted |following )?(?:sentence|paragraph|description|prose|passage|text|title|heading|caption|draft|wording)|"
    r"(?:remove|replace|rewrite|reorder|rename|translate|shorten|format|sort) (?:the )?"
    r"(?:quote|phrase|word|sentence|label|verb|payload)|"
    r"grammar (?:in|of) (?:that|the|this) (?:sentence|paragraph|passage)|"
    r"(?:in|into|as) (?:a |an )?(?:bold|italics?|small caps|bullet(?: point)?|(?:slide )?heading)|"
    r"split (?:across|over|into) (?:\w+ )?lines|(?:copy|number|indent) (?:the |this |that |following )+"
    r"(?:sentence|question|exercise|paragraph|payload)|"
    r"(?:translate|say|render) (?:it|that|this|payload) (?:in|into)|(?:literal |back[- ]?)translation of (?:this|the|that|payload)|"
    r"(?:need|provide|want|supply|give) (?:[a-z-]+ ){0,3}translation|back[- ]?translation)\b")
OCCASION = re.compile(
    r"\b(?:invite (?:a|my|the|our|them)|(?:birthday|congratulatory|thank[- ]you|farewell) "
    r"(?:gift|note|card|message|letter)|(?:snack|drink|gift|food)s? to (?:bring|take|serve)|"
    r"(?:draft|write|send|compose) (?:[a-z-]+ ){0,4}(?:invitation|reminder|greeting)|"
    r"(?:place|time) to meet)\b")
# A named formal language in a caption does not itself ask for a proof.
FORMAL_TARGET = re.compile(
    r"\b(?:translate|render|convert|encode|express|rewrite)\b[^.!?;]{0,160}\b(?:into|to|in) "
    r"(?:(?:an?|the|executable|formal|typed) )*(?:lean|coq|rocq|isabelle|code|logic|equations?|constraints?)\b")
REQUEST = re.compile(
    r"\b(?:prove|disprove|refute|demonstrate|justify|validate|derive|establish|show|test|investigate|"
    r"formali[sz]e|calculate|compute|estimate|evaluate|diagnose|analy[sz]e|build|implement|"
    r"decide|determine|solve|construct|classify|compare|measure|audit|explain|assess|simulate|"
    r"answer|work (?:out|through)|verify|check|identify|confirm|resolve|"
    r"(?:supply|need|give|provide|want|seek|find|return|report) (?:[a-z-]+ ){0,4}"
    r"(?:proof|counterexample|justification|derivation|argument|answer|solution|analysis|comparison|measurement))\b"
    r"|^(?:please |help me )?(?:is|are|do|does|why|will|would|how|what|must|can|could|should|bound|model|find)\b")
REFERS_BACK = re.compile(
    r"\b(?:it|this|these|(?:show|explain|check|verify) (?:whether|why)|that (?:claim|question|assertion|statement)|(?:the|my|that) "
    r"(?:question|claim|assertion|argument|statement|proof|exercise|reasoning|answer|calculation|result))\b")
EDIT_QUALIFIER = re.compile(
    r"\b(?:do not|don't|don’t|without|no need to|avoid|skip) (?:also )?"
    r"(?:check\w*|verify\w*|prov\w*|assess\w*|analy[sz]\w*|chang\w*|evaluat\w*|review\w*|"
    r"touch\w*|examin\w*|solv\w*|alter\w*|comment\w*)"
    r"(?: (?:it|the|my|its|this|theorem|claim|argument|math|meaning|result|reasoning|proof|formula|validity|question)){0,5}\b")
BOUNDARY = re.compile(
    r"[.!?;]\s+|\b(?:and(?: then)?|then|also|next|separately),?\s+|,\s+(?=please|check|verify|prove)")
STATED = re.compile(r"\b(?:translate|number|copy|indent)\b.{0,75}\b(?:following|this) "
                    r"(?:question|exercise|sentence|passage)\b")


def requested_parts(task):
    """Separate work on the text from a request about its content. Preserve quotation offsets."""
    blank = PAYLOAD.sub(lambda m: " " * len(m[0]), task)
    if not (PRESENTATION.search(" ".join(PAYLOAD.sub(" payload ", task).split()))
            or OCCASION.search(blank)):
        return None
    selected = []
    start = 0
    previous = ""
    spans = [(m.start(), m.end()) for m in BOUNDARY.finditer(blank)]
    for end, following in [*spans, (len(task), len(task))]:
        part = task[start:end].strip()
        surface = " ".join(blank[start:end].split())
        surface = re.sub(r"^(?:(?:would|could|can|will) you )?(?:please )?", "", surface)
        start = following
        # Treat directives printed in the supplied exercise as data.
        if STATED.search(surface):
            surface = re.split(r"[:—]", surface, maxsplit=1)[0]
        copying = STATED.search(previous) and re.match(r"^(?:how|why|what|does)\b", surface)
        previous = surface
        if copying or FORMAT.search(surface) or INSTRUCTION.fullmatch(surface):
            continue
        exposed = EDIT_QUALIFIER.sub(" ", surface)
        exposed = re.sub(r"\b(?:do not|don't|don’t|no need to|avoid|skip|never)\b[^,]*", " ", exposed)
        exposed = re.sub(r"\b(?:check|verify|correct|review) (?:only )?(?:the )?"
                         r"(?:grammar|spelling|capitalization|punctuation|wording)\b", " ", exposed)
        if FORMAL_TARGET.search(surface) or MODEL_TRANSLATION.search(surface):
            selected.append(part)
        elif (REQUEST.search(exposed) and not OCCASION.search(exposed)
              and not re.match(r"^(?:is|are) (?:the )?grammar\b", exposed)):
            if (REFERS_BACK.search(exposed) or not PAYLOAD.search(task)
                    or (not PAYLOAD.search(part) and PAYLOAD.search(task[start:]))):
                return [task]
            selected.append(part)
    return selected


def search_clauses(task):
    """Avoid routing a mechanical edit from its quoted payload. Keep later independent decisions."""
    parts = requested_parts(task.casefold())
    if parts is not None:
        return parts
    clauses = []
    mechanical = False
    heading = False
    for clause in GATE["task_clauses"](task.casefold()):
        line = GATE["LIST_MARKER"].sub("", clause.casefold().strip().rstrip(".!?"))
        if not line or INSTRUCTION.fullmatch(line):
            continue
        if heading:
            heading = False
            if re.match(r"^(?:a|an|the) ", line) and not FOLLOW_UP.search(line):
                continue
        editorial = GATE["EDITORIAL"].search(line) and not MODEL_TRANSLATION.search(line)
        title = TITLE_EDIT.search(line)
        copy = PERSONAL_COPY.search(line)
        simple = title or copy
        if editorial or MECHANICAL.search(line) or (simple and not FOLLOW_UP.search(line[simple.end():])):
            further = EXTRA_ACTION.search(line)
            if further:
                clauses.append(line)
            elif FORMAL_TARGET.search(line) or (PAYLOAD.search(line) and REQUEST.search(PAYLOAD.sub(" ", line).strip())):
                clauses.append(line)
            heading = bool(title) and not further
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
    if len(clauses) == 2 and STYLE_ONLY.fullmatch(clauses[1]) and not FOLLOW_UP.search(clauses[0]):
        return []
    return clauses if clauses or mechanical else [task.strip()]


def searchable(task):
    return " ".join(search_clauses(task))


def subject_index():
    """A damaged optional question map cannot prevent ordinary guide selection."""
    refs = HERE.parent / "references"

    def read(name):
        path = refs / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 2 * 1024 * 1024:
            raise ValueError(name)
        return path.read_bytes()

    try:
        if refs.is_symlink():
            return None
        index = json.loads(read("capability-index.json"))
        raw = read("research-questions.json")
        pin = index["resources"]["skills/engineering-mode/references/research-questions.json"]
        if sha256(raw).hexdigest() == pin:
            return CUES["subject_terms"](json.loads(raw)["questions"], tokens)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        return None
    return None


class Search:
    """Rank the small inventory directly. A cue phrase is stronger than an isolated keyword."""

    def __init__(self, data):
        self.subjects = None
        self.docs = {}
        self.cues = {}
        self.operations = {}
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
            self.operations[name] = {t.casefold() for t in [row["cue"], *row["terms"], *row.get("phrases", [])]}
            self.distinct[name] = {t for term in [row["cue"], *row["terms"]]
                                   if term.isalnum() for t in tokens(term)}
            freq.update(weights.keys())
        self.idf = {term: math.log((1 + len(self.docs)) / n) for term, n in freq.items()}

    def rank(self, query, exclude, limit, signal="", clauses=()):
        """Reserve room for distinct decisions with strong local cues before filling by overall score."""
        overall = self.matches(query, exclude, signal)
        # Use only the user's terms. Never let a suggested subject expand policy.
        words = tokens(query)
        if len(words) >= 3 and GATE["SYSTEM_ONE_ENTRY"] not in exclude:
            if self.subjects is None:
                self.subjects = subject_index() or ({}, {})
            hint = CUES["subject_hint"](self.subjects, words)
            if hint and hint[0] in self.docs and hint[0] not in exclude:
                guide, clue = hint
                prior = next((v for v in overall if v[0] == guide), (guide, 0, []))
                overall = [v for v in overall if v[0] != guide]
                match = guide, prior[1], [clue, *prior[2]]
                # Keep a strongly recognized procedure ahead of a topical association.
                stronger = overall and any(term.startswith("possible ") for term in overall[0][2])
                overall.insert(1 if stronger and not prior[2] else 0, match)
        if len(clauses) < 2:
            return overall[:limit]
        selected = {}
        # Keep the total search bounded. Later clauses still participate in the full query.
        for clause in clauses[:16]:
            if len(selected) == limit:
                break
            if not re.match(r"(?:also |please |first |then )?(?:check|prove|derive|verify|compare|review|assess|audit|determine|"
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
        proposed = interpretations(query)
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
            inferred = self.operations[name].intersection(proposed)
            for label in sorted(inferred):
                signals.append("possible " + label + " (" + ", ".join(proposed[label]["clues"]) + ")")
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
            if inferred:
                # Distinct roles offer stronger evidence than a list of disconnected nouns.
                score += 15 + 4 * max(len(proposed[label]["clues"]) for label in inferred)
            if exact:
                score += 3 * sum(self.idf.get(t, math.log(1 + len(self.docs))) * (1 if t in primary else 0.6)
                                 for t in set(" ".join(exact).split()) - set(hits))
            # Short catalog cues such as "stability" can fall below the lexical threshold.
            if literal == self.cues[name]:
                score += 15
                signals = [literal]
            # Background words and isolated fragments of multiword phrases
            # should not route an ordinary sentence to a specialist.
            if not signals and len(primary) > 2 and literal != self.cues[name]:
                clues = set(hits) - CONTEXT
                if not clues:
                    continue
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


def select(row, *fields):
    return {name: row[name] for name in fields}


def brief_catalog(result, data, fingerprint, family):
    """Use exactly the checked catalog, including unavailable specialists outside the requested family."""
    groups = {name: members for view in result["views"].values() for name, members in view.items()}
    brief = dict(version=1, view="brief", registry_sha256=fingerprint, unavailable=sorted(result["unavailable"]))
    if family is None:
        brief["families"] = {name: len(members) for name, members in groups.items()}
    elif family in groups:
        brief["family"] = family
        brief["cues"] = {name: data["decisions"][name]["cue"] for name in groups[family]}
    else:
        raise ValueError("unknown --family. Choose an exact family name from route.py catalog --brief")
    return brief


def resource_issues(capability):
    """Bound repeated diagnostics while keeping every affected guide visible."""
    issues = {}
    for key in ("missing", "changed", "missing_tools"):
        paths = capability[key]
        if paths:
            issues[key] = {"count": len(paths), "first": paths[0]}
    if capability["actual_sha256"] != capability["closure_sha256"]:
        issues["closure_mismatch"] = True
    return issues


def brief_plan(result):
    """Project a checked plan after resolving requirements and optional readers."""
    brief = select(result, "version", "registry_sha256", "state", "facts", "unapplied_facts",
                   "required", "ordering", "questions", "gate_args")
    brief["view"] = "brief"
    brief["inspect"] = [select(r, "skill", "when", "exclude") for r in result["inspect"]]
    for row in result["decisions"]:
        name = row["skill"]
        if not row["capability"]["ready_for_review"]:
            brief.setdefault("issues", {})[name] = resource_issues(row["capability"])
        for fact, ext in row.get("extensions", {}).items():
            if fact in result["facts"]:
                brief.setdefault("extensions", {}).setdefault(name, {})[fact] = ext["reference"]
    if "issues" in brief:
        brief["repair"] = "Check affected prerequisites with plan --json. Restore matching resources before use."
    if "proofs" in result:
        leads = result["proofs"]
        if leads["status"] == "unavailable":
            brief["proofs"] = {"status": "unavailable", "reason": (
                "NYE-MAP-02 Restore the selected release and rerun plan --proofs --json.")}
        else:
            brief["proofs"] = select(leads, "status", "scope", "provider", "question_count", "question_order",
                                     "law_count", "law_order", "client_count", "client_order", "via_guides")
    if "premises" in result:
        brief.update(select(result, "evidence_policy", "evidence_tip"))
        brief["observations"] = {
            goal: {"exact": len(rows), "open": sum(r["status"] != "available-for-replay" for r in rows)}
            for goal, rows in result["premises"].items()
        }
    return brief


def brief_contract(row, fingerprint):
    """Expose the installed contract without enumerating transitive resources."""
    cap = row["capability"]
    contract = select(cap, "subject", "output", "consumer", "assumptions", "consumes", "authority", "excludes",
                      "requires", "observer", "invalidate_on", "closure_sha256", "actual_sha256", "index_sha256",
                      "ready_for_review", "inspect_or_replay")
    if not cap["ready_for_review"]:
        contract["issues"] = resource_issues(cap)
    result = select(row, "skill", "when", "evidence", "guide", "guide_sha256", "companions")
    if "distinguish" in row:
        result.update(select(row, "family", "exclude", "instead", "distinguish", "reopen"))
    if "extensions" in row:
        result["extensions"] = row["extensions"]
    return dict(result, version=1, view="brief", registry_sha256=fingerprint, capability=contract)


def compact(result):
    print(json.dumps(result, separators=(",", ":"), sort_keys=True))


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
    if "proofs" in result:
        leads = result["proofs"]
        print("\nProof discovery · " + leads["status"])
        if "reason" in leads:
            print("  " + leads["reason"])
        for cue, clues in leads.get("interpretations", {}).items():
            print(f"  Possible operation · {cue} ({', '.join(clues['clues'])})")
        for name in leads.get("question_order", []):
            print(f"  {name} · {leads['questions'][name]['question']}")
        for name in leads.get("law_order", []):
            print(f"  {name} · {leads['laws'][name]['limit']}")
        for name in leads.get("client_order", []):
            option = leads["clients"][name]
            print(f"  Mathlib · {option['role']} · {name} · {option['scope']}")
        if "scope" in leads:
            print(leads["scope"])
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
    shape = menu.add_mutually_exclusive_group()
    shape.add_argument("--json", action="store_true")
    shape.add_argument("--brief", action="store_true", help="compact JSON of family sizes or selected cues")
    menu.add_argument("--family", help="with --brief, list the cues in one named family")
    commands.add_parser("open", help="read one complete procedure with tool and evidence guidance").add_argument("skill")
    show = commands.add_parser("show", help="inspect one decision and its related work")
    show.add_argument("skill")
    show.add_argument("--brief", action="store_true", help="compact JSON contract without the file inventory")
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
    p.add_argument("--proofs", action="store_true", help="Add provisional law and question matches after guide selection.")
    p.add_argument("--limit", type=int, default=4, help="cap suggestions only, 0 through 12")
    output = p.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="include evidence, digests and argument array")
    output.add_argument("--brief", action="store_true",
                        help="compact JSON for selection only. Read each required guide before acting")
    args = parser.parse_args()
    try:
        data, fingerprint = REG["load"]()
        if args.command == "facts":
            print(json.dumps(data["facts"], indent=2, sort_keys=True))
            return
        if args.command == "catalog":
            if args.family is not None and not args.brief:
                raise ValueError("use catalog --brief --family NAME to inspect one family")
            result = catalog(data)
            if args.brief:
                compact(brief_catalog(result, data, fingerprint, args.family))
            elif args.json:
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
            if args.skill not in data["decisions"] and not (args.brief and args.skill == "engineering-mode"):
                raise ValueError("choose a specialist from the registry")
            edges = [e for e in data["companions"] if e["source"] == args.skill]
            row = details(data, args.skill, ROOT)
            result = dict(row, companions=edges, tool_notes=tool_notes(row, ROOT))
            if args.skill in data["decisions"]:
                result["distinguish"] = data["decisions"][args.skill]["distinguish"]
            if args.brief:
                compact(brief_contract(result, fingerprint))
            else:
                print(json.dumps(result, indent=2))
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
        if args.proofs:
            import sys
            original = sys.path[:]
            try:
                # Check the optional reader and its inputs as data before importing it.
                assets = CAPS["installed"]("engineering-mode", ROOT)
                changed = assets["missing"] + assets["changed"]
                if changed or assets["actual_sha256"] != assets["closure_sha256"]:
                    raise ValueError(changed[0] if changed else "controller resources")
                sys.path.insert(0, str(HERE))
                from proof_explore import for_plan
                result["proofs"] = for_plan(task, result)
            except (ImportError, SyntaxError, OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
                result["proofs"] = dict(status="unavailable", reason=(
                    f"{exc}: NYE-MAP-02 proof search unavailable. Restore the selected release "
                    "and rerun route.py plan --proofs."))
            finally:
                sys.path[:] = original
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
        if args.brief:
            compact(brief_plan(result))
        elif args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            human(result)
    except (ValueError, OSError, RecursionError) as exc:
        parser.exit(2, f"Cannot plan. {exc}\n")


if __name__ == "__main__":
    main()

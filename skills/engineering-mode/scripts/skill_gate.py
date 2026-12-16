"""Deliver mandatory skill guides to workers and independently check revision-bound handoffs."""

import argparse
import ast
import collections
import fnmatch
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

from runpy import run_path

GUIDES = Path(__file__).resolve().parents[2]
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
CHECKS = {"python-lint", "python-comments", "skill-catalog", "route-index", "handoff"}
MAX_BLOB = 2 * 1024 * 1024


def fail(message):
    """Stop a dispatch or acceptance decision with a diagnostic the operator can act on."""
    raise ValueError(message)


def unique(pairs):
    """Reject duplicate JSON fields before a later copy can change policy meaning."""
    obj = {}
    for k, v in pairs:
        if k in obj:
            fail(f"duplicate JSON field {k!r}")
        obj[k] = v
    return obj


def sha(data):
    """Identify the precise scope or guide bytes across otherwise independent processes."""
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    """Read Git objects without interpreting paths as shell fragments or invoking external diffs."""
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if p.returncode:
        fail(f"Git {args[0]} failed: {p.stderr.decode(errors='replace').strip()}")
    return p.stdout


def resolve(repo, revision, kind):
    """Resolve a trusted input ref to an immutable tree or commit ID before later reads."""
    return (
        git(repo, "rev-parse", "--verify", "--end-of-options", f"{revision}^{{{kind}}}")
        .decode()
        .strip()
    )


def changes(repo, base, tip):
    """Bind additions, edits, deletions and both sides of renames to their modes and blob IDs."""
    fields = git(
        repo,
        "diff-tree",
        "--no-commit-id",
        "-r",
        "--no-renames",
        "--no-abbrev",
        "--raw",
        "-z",
        base,
        tip,
    ).split(b"\0")
    records = {}
    for header, raw_path in zip(fields[0:-1:2], fields[1:-1:2]):
        path = raw_path.decode("utf-8")
        old_mode, new_mode, before, after, status = header.decode().lstrip(":").split()
        records[path] = [old_mode, new_mode, before, after, status]
    return records


def blob_bytes(repo, object_id):
    """Read bounded candidate bytes without importing code or following filesystem links."""
    size = int(git(repo, "cat-file", "-s", object_id))
    if size > MAX_BLOB:
        fail(f"candidate blob {object_id} exceeds the static review limit")
    return git(repo, "cat-file", "blob", object_id)


def blob(repo, object_id):
    """Decode a regular source or metadata blob for checks that consume project text."""
    return blob_bytes(repo, object_id).decode("utf-8")


def result_artifact(repo, tree, path):
    """Hash a claim's precise output bytes, never a path expression, link or mutable worktree."""
    entry = git(repo, "--literal-pathspecs", "ls-tree", "-z", "--full-tree", tree, "--", path)
    match = re.fullmatch(rb"(100644|100755) blob ([0-9a-f]{40}|[0-9a-f]{64})\t" + re.escape(path.encode()) + rb"\0", entry)
    if not match:
        fail(f"{path}: review requires a regular tracked result in tree {tree}")
    oid = match[2].decode()
    return {"mode": match[1].decode(), "blob": oid, "artifact_sha256": sha(blob_bytes(repo, oid))}


def file_at(repo, tree, path):
    """Read a regular file by exact Git path. A symlink cannot stand in for checked evidence."""
    entry = git(repo, "ls-tree", "-z", tree, "--", path)
    if not entry:
        fail(f"missing candidate file {path}")
    header, found = entry[:-1].split(b"\t", 1)
    mode, kind, oid = header.decode().split()
    if found.decode() != path or kind != "blob" or mode not in ("100644", "100755"):
        fail(f"expected one regular candidate file at {path}")
    return blob(repo, oid)


def rules(path):
    """Read operator-owned path rules, rejecting unrecognized skills, checks and malformed selectors."""
    return validate_rules(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique))


def validate_rules(data):
    """Use the same policy schema when checking a proposed successor in memory."""
    if (
        not isinstance(data, dict)
        or set(data)
        not in ({"version", "rules"}, {"version", "rules", "require_delivery"})
        or type(data["version"]) is not int
        or data["version"] != 1
        or not isinstance(data["rules"], list)
    ):
        fail("expected a version 1 policy with a rules list")
    for r in data["rules"]:
        if (
            not isinstance(r, dict)
            or set(r) != {"skill", "paths", "check"}
            or not isinstance(r["skill"], str)
            or not NAME.fullmatch(r["skill"])
            or not isinstance(r["check"], str)
            or r["check"] not in CHECKS
            or not isinstance(r["paths"], list)
            or not r["paths"]
            or any(not isinstance(x, str) or not x.strip() for x in r["paths"])
        ):
            fail("invalid path rule")
    if type(data.get("require_delivery", False)) is not bool:
        fail("require_delivery must be a boolean in the trusted policy")
    return data["rules"], data.get("require_delivery", False)


def required(spec, paths, extra):
    """Union trusted path triggers with required skills supplied by the assigning operator."""
    selected = {name: {} for name in extra}
    for rule in spec:
        matches = {
            p for p in paths if any(fnmatch.fnmatchcase(p, g) for g in rule["paths"])
        }
        if matches:
            selected.setdefault(rule["skill"], {}).setdefault(
                rule["check"], set()
            ).update(matches)
    return selected


TASK_FACTS = {
    "design-retries": (
        "an outbound operation with an uncertain result",
        (
            r"\b(?:payment|charge|webhook|callback|recipient|provider|external (?:request|call|effect)|"
            r"(?:sent|submitted|sending|submitting) (?:the |a |an )?(?:request|message|artifact|operation))\b",
            r"\b(?:sent|sending|submitted|submitting|accepted|processed|charged|delivered|committed|"
            r"applied|succeeded|took effect)\b",
            r"\b(?:timed out|timeout|unknown outcome|no (?:response|receipt|acknowledg(?:e)?ment)|"
            r"(?:lost|missing) (?:the |its |an? )?(?:receipt|acknowledg(?:e)?ment)|"
            r"(?:receipt|acknowledg(?:e)?ment) (?:was |is )?(?:lost|missing))\b",
        ),
    ),
    "gate-integration": (
        "a changed integration revision with prior check evidence",
        (
            r"\b(?:ci|checks?|test (?:runs?|results?)|build results?)\b",
            r"\b(?:green|passed|passing|successful|stale|previous|old|older|prior)\b",
            r"\b(?:(?:base|head|candidate|target branch|merge tree) (?:has |was |is |just )*"
            r"(?:moved|changed|advanced|updated|rebased)|(?:rebased|updated|changed) (?:the |our )?"
            r"(?:base|head|candidate)|(?:old|older|prior|previous) (?:combined |merge )?(?:candidate|checkout|tree))\b",
        ),
    ),
    "recover-disk-space": (
        "an observed disk-space failure or warning",
        (
            r"\b(?:enospc|no space left on device|low[- ]disk[- ]space warning|disk[- ]full error)\b",
            r"\b(?:saw|observed|reported|logged|printed|emitted|got|encountered|hit|failed|stopped|aborted)\b"
            r"|\b(?:error|errno)\s*:",
        ),
    ),
}

EDITORIAL = re.compile(
    r"^(?:(?:please|only|just)\s+)*(?:count (?:the )?(?:words|letters|characters) (?:in|of)|proofread|copy[- ]?edit|translate|reword|rephrase|"
    r"(?:correct|fix)\s+(?:(?:only|the|a|an)\s+)*(?:typo|spelling|misspelling|grammar)|"
    r"(?:edit|update|change|correct|audit)\s+(?:only\s+)?(?:the\s+)?(?:wording|spelling|punctuation)|"
    r"(?:add|write|update)\s+(?:an? |the )?(?:readme|documentation) (?:example|wording|text))\b"
)
UNOBSERVED_DISK = re.compile(
    r"\b(?:if|suppose|hypothetical|hypothetically|never|without)\b"
    r"|\b(?:no (?:enospc|disk[- ]full error|low[- ]disk[- ]space warning)|"
    r"(?:not|didn't|hasn't|haven't|wasn't|weren't) (?:see|seen|observe[d]?|encounter(?:ed)?|"
    r"report(?:ed)?|log(?:ged)?|fail(?:ed)?|get|got|hit))\b"
)


NO_ATTEMPT = re.compile(
    r"\b(?:never|not|didn't|hadn't) (?:accept(?:ed)?|sen[dt]|submit(?:ted)?|charg(?:e|ed)|"
    r"dispatch(?:ed)?|deliver(?:ed)?|process(?:ed)?)\b|\b(?:no (?:request|payment) was sent|"
    r"before (?:we |the client )?(?:sen[dt]|sending|submitt(?:ed|ing))|there was no timeout)\b"
)
LIST_MARKER = re.compile(r"^(?:[-*+]|\d+[.)])\s+")
CONTINUATION = re.compile(
    r"\b(?:not|don't|never|avoid|without)(?:\s+(?:use|load|invoke|run|apply|follow)(?:\s+the)?)?\s*$"
)
CLAUSE_BREAK = re.compile(
    r'“[^”]*”|"[^"]*"|(?P<end>'
    r"\n[ \t]*(?=(?:[-*+]|\d+[.)])\s|(?:(?:please|also)\s+)*(?:use|load|invoke|run|apply|follow)\s|`?[$/])"
    r'|[.!?;]\s+|\bseparately,?\s+|\b(?:and (?:then )?|then )'
    r"(?=(?:resolve|recover|diagnose|investigate|retry|repair|check|verify|compare|measure|apply|invoke|use)\s))"
)
SKILL_TOKEN = r"`?[$/]?(?P<name>[a-z0-9]+(?:-[a-z0-9]+)+)`?(?![\w/-]|\.\w)"
NAMED_REQUEST = re.compile(
    r"^(?:(?:please|also)\s+)*(?:(?:apply|use|invoke|load|follow|run) (?:the )?|(?=`?[$/]))"
    + SKILL_TOKEN
)
ANOTHER_NAME = re.compile(r"(?:,\s*(?:and\s+)?|\s+and\s+)(?:the )?" + SKILL_TOKEN)
MENTION = re.compile(
    r"^(?: skills?)?\s+(?:names?|titles?|labels?|descriptions?|as (?:an? |the )?examples?)\b"
)
DUPLICATE_EFFECT = (
    r"\b(?:retr(?:y|ies|ied|ying)|redeliver(?:y|ies|ed)|replay(?:s|ed)?)\b",
    r"\b(?:charge[sd]?|charging|payment[s]?|transfer[s]?|message[s]?|webhook[s]?)\b",
    r"\b(?:twice|duplicat(?:e|ed|ing|es)|a second time)\b",
)


def task_clauses(paragraph):
    """Preserve quoted logs and examples as a unit when separating independent actions."""
    start = 0
    for match in CLAUSE_BREAK.finditer(paragraph):
        if match.lastgroup == "end":
            if match[0].startswith("\n"):
                prefix = LIST_MARKER.sub("", " ".join(paragraph[start : match.start()].split()))
                if CONTINUATION.search(prefix) or EDITORIAL.fullmatch(prefix.rstrip(":")):
                    continue
            yield paragraph[start : match.start()]
            start = match.end()
    yield paragraph[start:]


def requested_names(clause):
    """Read only directive-position skill names, including comma or conjunction lists."""
    match = NAMED_REQUEST.match(clause)
    names = []
    while match:
        names.append(match["name"])
        end = match.end()
        match = ANOTHER_NAME.match(clause, end)
    if not names or MENTION.match(clause[end:]):
        return []
    return names


SYSTEM_ONE_ENTRY = "build-with-system-one"
SYSTEM_ONE_PARTS = {
    "prepare-system-one-evidence": r"evidence|inputs?|retriev\w*|candidates?|context|memory|images?|crop\w*|cutoff|history",
    "design-system-one-questions": r"questions?|prompts?|predicates?|rubrics?|noul|choice|wording",
    "integrate-jev-api": r"api|sdk|adapter|client|transport|gateway|n8n|wrapper|node|answers?|repl(?:y|ies)|(?:validate|parse|send|check) (?:the )?(?:jev )?(?:requests?|responses?)|pydantic ai|dspy|langchain|integrat\w*",
    "compose-system-one-workflows": r"combin\w*|compos\w*|routing|route\w*|workflows?|pipeline|n8n|stream\w*|downstream|ranking|branch\w*|display",
    "validate-system-one-signals": r"signals?|validat\w*|calibrat\w*|quality|confidence|probabilit\w*|vectors?|embeddings?|geometry|tail mass|similarity",
    "evaluate-system-one-decisions": r"actions?|decisions?|assign(?:ments?|ed|ing)?|auto-assign|triage|thresholds?|abstention|promotion|adoption|review queue|wrong routes?",
}
JEV_TRANSPORT = re.compile(
    r"\b(?:typesafe[_-]sdk|typesafe-ai/sdk|(?:async)?typesafeclient|typesafe (?:ai |python |javascript )?(?:sdk|node)|api\.typesafe\.ai|client\.system_one|"
    r"client\.systemone|typesafe ai client)\b|/v1/systemone\b"
)
SYSTEM_ONE = re.compile(
    r"\bsystem[ _-]one(?:[ -](?:(?:event|non-decision|stateful|multimodal|future|streaming|vector|image|text|video|audio) )?(?:models?|programming|architectures?|inference|encoder|embeddings?|"
    r"features?|signals?|provider|pipelines?|rerankers?|rankers?|detectors?|decoders?|questions?|decision|ai|sdk|workflows?|integration|adapter|api|runtime|retrieval|"
    r"inputs?|outputs?|classifier|predictor|network|service|agent|application|stream\w*)\b|(?=[.,!? ]*$))"
)
SYSTEM_ONE_TOKEN = re.compile(r"\bsystem[ _-]one\b")
BUILD = re.compile(r"\b(?:build|create|ship|implement|develop|design|make|add|wire|deploy|rewrite|construct|write|set up)\b")


def system_one_dependencies(names):
    """Apply the same minimum to paths, direct assignments, confirmed facts and prose."""
    if SYSTEM_ONE_ENTRY in names or SYSTEM_ONE_PARTS.keys() & names:
        return (SYSTEM_ONE_ENTRY, "verify-contracts")
    return ()


def system_one_requirements(clauses):
    """Recognize direct engineering requests. Confirm indirect uses with facts after inspection."""
    prose = ". ".join(c for c in clauses if not re.match(
        r"(?:(?:return|reply with|output) (?:only )?(?:one |a )?json|use (?:the )?saved |use (?:only )?\S+\.(?:txt|json)\b)", c
    ))
    for name in (SYSTEM_ONE_ENTRY, *SYSTEM_ONE_PARTS):
        prose = prose.replace(name, " ")
    prose = re.sub(r'["“](jev(?:-[\d.]+)?|system[ -]one)["”]', r"\1", prose)
    prose = re.sub(r'“[^”]*”|"[^"]*"|(?<!\w)\'[^\']*\'', " ", prose)
    prose = re.sub(r"\b(?:without|no|never|not|don't|do not|avoid|instead of)\b[^.;!?]*?(?=\bbut\b|[.;!?]|$)", " ", prose)
    prose = re.sub(r"\b(?:untouched|unused|unrelated|obsolete)\b[^.;!?]*", " ", prose)
    # Preserve the model identity when only its decision capability is absent.
    prose = re.sub(r"\bnon[- ]decision\b|\b(?:name|word|phrase) [\w-]+ (?:as|in) (?:ordinary |plain )?text\b", " ", prose)
    transport = JEV_TRANSPORT.search(prose)
    jev = bool(transport or re.search(r"\bjev\b", prose))
    if not (jev or SYSTEM_ONE.search(prose) or re.search(r"\b(?:with|using|use) system[ -]one\b", prose)):
        return {}
    if not (BUILD.search(prose) or re.search(
        r"\b(?:use|uses|using|integrat\w*|updat\w*|evaluat\w*|validat\w*|review|debug|test|check|fix|repair|"
        r"improve|audit|refactor|change|migrate|maintain|verify|extend|replace|calibrat\w*|run|adapt|"
        r"connect|diagnose|trace|train|configure|adoption|phrase|combine|expose|inspect|implementing|building|writing|programming)\b", prose
    )):
        return {}
    parts = {name for name, cue in SYSTEM_ONE_PARTS.items() if re.search(r"\b(?:" + cue + r")\b", prose)}
    if re.search(r"\b(?:adoption|promot\w*)\b", prose) and not re.search(
        r"\b(?:phrase|author|write|design|revise|change|questions?|rubrics?)\b", prose
    ):
        parts.discard("design-system-one-questions")
    if transport:
        parts.add("integrate-jev-api")
    if not jev:
        parts.discard("integrate-jev-api")
    full = re.search(
        r"\bend[ -]to[ -]end\b|\b(?:service|application|app|feature|pipeline|router|platform|triage|retrieval|search|encoder|architecture|classifier|reranker|"
        r"product|workflow|system|infrastructure|tool|backend|integration)\b", SYSTEM_ONE_TOKEN.sub("", prose)
    )
    if (BUILD.search(prose) and (full or not parts)) or (
        full and re.search(r"\b(?:use|integrate)\b[^.?!;]{0,60}\b(?:jev|system[ _-]one)\b", prose)
    ):
        parts.update(("prepare-system-one-evidence", "compose-system-one-workflows", "validate-system-one-signals"))
        if jev:
            parts.update(SYSTEM_ONE_PARTS)
    if re.search(r"\b(?:interleav\w*|concurrent\w*|races?|redeliver\w*|out.of.order|exactly.once|overlapping writes)\b", prose):
        parts.update(("compose-system-one-workflows", "verify-protocol"))
    if re.search(r"\b(?:change|replace|revise)\w* (?:the )?(?:proof|premise|invariant|assumption)\b", prose):
        parts.add("maintain-proofs")
    return {name: "System One work affecting this decision" for name in sorted(parts | {SYSTEM_ONE_ENTRY})}


def task_requirements(task, catalog=None):
    """Recognize directives, System One work and incidents in the trusted task."""
    found = {}
    engineering = []
    for paragraph in re.split(r"\n\s*\n", task.casefold().replace("’", "'")):
        previous = ""
        for clause in task_clauses(paragraph):
            current = LIST_MARKER.sub("", " ".join(clause.split()))
            if not current or EDITORIAL.search(current):
                previous = ""
                continue
            engineering.append(current)
            for name in requested_names(current):
                if catalog is None:
                    index = (
                        Path(__file__).resolve().parents[1]
                        / "references"
                        / "skill-routes.json"
                    )
                    catalog = {
                        "engineering-mode",
                        *json.loads(index.read_text(encoding="utf-8")),
                    }
                if name in catalog:
                    found[name] = "an explicit request to apply this catalogued skill"
            for passage in (current, previous[-220:] + " " + current):
                for repeated in re.finditer(DUPLICATE_EFFECT[0], passage):
                    nearby = passage[
                        max(0, repeated.start() - 180) : repeated.end() + 180
                    ]
                    if not NO_ATTEMPT.search(nearby) and all(
                        re.search(fact, nearby) for fact in DUPLICATE_EFFECT[1:]
                    ):
                        found.setdefault(
                            "design-retries",
                            "a repeated operation can duplicate an external effect",
                        )
                for name, (reason, facts) in TASK_FACTS.items():
                    if name in found:
                        continue
                    for anchor in re.finditer(facts[0], passage):
                        nearby = passage[
                            max(0, anchor.start() - 180) : anchor.end() + 180
                        ]
                        if (
                            name == "recover-disk-space"
                            and UNOBSERVED_DISK.search(nearby)
                        ) or (name == "design-retries" and NO_ATTEMPT.search(nearby)):
                            continue
                        if all(re.search(fact, nearby) for fact in facts[1:]):
                            found[name] = reason
                            break
            previous = current
    for name, reason in system_one_requirements(engineering).items():
        found.setdefault(name, reason)
    for name in system_one_dependencies(found.keys()):
        found.setdefault(name, "required for every System One implementation")
    return found


def with_compatibility_guides(root, selected):
    """Keep mandatory companions when selection came from the policy or a direct assignment."""
    selected = selected.copy()
    for name in system_one_dependencies(selected.keys()):
        selected.setdefault(name, {})
    if "comment-code" in selected and (root / "enforce-lint-rules").exists():
        return {"enforce-lint-rules": {}, **selected}
    return selected


def guides(root, selected):
    """Load every assigned guide before a worker can launch, and validate its declared identity."""
    result = {}
    for name in sorted(selected):
        if not NAME.fullmatch(name):
            fail(f"invalid skill name {name!r}")
        p = root / name / "SKILL.md"
        contents = p.read_bytes()
        body = contents.decode()
        lines = body.splitlines()
        if not lines or lines[0] != "---" or "---" not in lines[1:]:
            fail(f"invalid guide frontmatter for {name}")
        end = lines.index("---", 1)
        identities = [line for line in lines[1:end] if line.startswith("name:")]
        if identities != [f"name: {name}"] or not any(
            line.strip() for line in lines[end + 1 :]
        ):
            fail(f"missing guide body or wrong guide identity for {name}")
        result[name] = (sha(contents), body)
    return result


def useful_comment(text, name):
    """Recognize an explanation candidate, excluding obvious placeholders and interpreter directives."""
    text = text.strip().removeprefix("#").strip().strip(".").strip()
    return (
        any(c.isalnum() for c in text)
        and text.lower() not in {name.lower(), "todo", "tbd", "fixme"}
        and not re.match(
            r"(?i)^(!|coding[:=]|-\*-|SPDX-|copyright|noqa|type:|pragma:|ruff:)", text
        )
    )


def python_comments(repo, change, paths):
    """Check explanations on changed shipped Python modules and named functions without executing them."""
    checked = 0
    for path in sorted(paths):
        _, mode, _, oid, status = change[path]
        if status == "D":
            continue
        if mode not in ("100644", "100755"):
            fail(f"{path!r}: a shipped Python source must be a regular file")
        source = blob(repo, oid)
        lines = source.splitlines()
        tree = ast.parse(source, filename=path)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef)):
                doc = ast.get_docstring(node) or ""
                name = getattr(node, "name", "<module>")
                if not useful_comment(doc, name):
                    if isinstance(node, ast.Module):
                        leading = []
                        for line in lines:
                            if line.strip() and not line.lstrip().startswith("#"):
                                break
                            leading.append(line)
                    else:
                        first = (
                            min([node.lineno] + [d.lineno for d in node.decorator_list])
                            - 1
                        )
                        leading = []
                        for line in reversed(lines[:first]):
                            if (
                                not line.lstrip().startswith("#")
                                or len(line) - len(line.lstrip()) != node.col_offset
                            ):
                                break
                            leading.append(line)
                    if any(useful_comment(line, name) for line in leading):
                        checked += 1
                        continue
                    fail(
                        f"{path!r}:{getattr(node, 'lineno', 1)}: explain {name} and its purpose"
                    )
                checked += 1
    return f"{checked} Python modules and named functions have explanations; meaning needs review"


def python_lint(repo, change, paths):
    """Apply the trusted linter to changed candidate blobs even if the author edited its working copy."""
    api = run_path(str(Path(__file__).with_name("lint_source.py")))
    count = 0
    findings = []
    for path in sorted(paths):
        _, mode, _, oid, status = change[path]
        if status == "D":
            continue
        if mode not in ("100644", "100755"):
            fail(f"{path!r}: lint requires a regular Python source file")
        name = api["check_path"](path)
        for problem in api["diagnostics"](name, blob_bytes(repo, oid)):
            findings.append(api["render"](name, problem, repo))
        count += 1
    if findings:
        fail("\n" + "\n".join(findings))
    return f"{count} changed Python file(s) passed NYE001 and NYE002"


def catalog_names(repo, tree):
    """Enumerate actual candidate package entries for checking the README and route coverage."""
    items = git(repo, "ls-tree", "-z", f"{tree}:skills").split(b"\0")
    names = set()
    for entry in filter(None, items):
        meta, raw = entry.split(b"\t", 1)
        name = raw.decode()
        if meta.split()[1] != b"tree" or not NAME.fullmatch(name):
            fail("invalid entry in skills directory")
        file_at(repo, tree, f"skills/{name}/SKILL.md")
        names.add(name)
    if not names:
        fail("empty skill catalog")
    return names


def static_checks(repo, tree, changed, selected):
    """Replay protected structural checks once per kind and report their observable limits."""
    paths = collections.defaultdict(set)
    for checks in selected.values():
        for kind, matches in checks.items():
            paths[kind].update(matches)
    observed = {}
    names = (
        catalog_names(repo, tree)
        if paths.keys() & {"skill-catalog", "route-index"}
        else set()
    )
    if "python-lint" in paths:
        observed["python-lint"] = python_lint(repo, changed, paths["python-lint"])
    if "python-comments" in paths:
        observed["python-comments"] = python_comments(
            repo, changed, paths["python-comments"]
        )
    if "skill-catalog" in paths:
        readme = file_at(repo, tree, "README.md")
        entries = re.findall(
            r"^\| \[([^]]+)\]\(skills/([^/)]+)/SKILL\.md\)", readme, re.M
        )
        count = re.search(r"collection of (\d+) skills\b", readme)
        if (
            not count
            or int(count[1]) != len(names)
            or any(a != b for a, b in entries)
            or collections.Counter(a for a, _ in entries) != collections.Counter(names)
        ):
            fail("README catalog differs from the candidate skills")
        observed["skill-catalog"] = (
            f"{len(names)} candidate skill entrypoints match README"
        )
    if "route-index" in paths:
        idx = json.loads(
            file_at(repo, tree, "skills/engineering-mode/references/skill-routes.json"),
            object_pairs_hook=unique,
        )
        if (
            not isinstance(idx, dict)
            or set(idx) != names - {"engineering-mode"}
            or any(
                not isinstance(row, dict)
                or any(
                    not isinstance(row.get(k), str) or not row[k].strip()
                    for k in ("when", "evidence", "distinguish")
                )
                for row in idx.values()
            )
        ):
            fail(
                "candidate routing index must describe every specialist, evidence and close alternative"
            )
        observed["route-index"] = (
            f"{len(idx)} specialists have a condition, evidence and distinction"
        )
    if "handoff" in paths:
        observed["handoff"] = (
            "handoff required; enforce the project's substantive check separately"
        )
    return observed


def handoff_digest(changed, loaded):
    """Bind the handoff to the actual delta and the ordered identities of the trusted guides."""
    content = [changed, {k: v[0] for k, v in loaded.items()}]
    return sha(
        json.dumps(
            content, sort_keys=True, ensure_ascii=True, separators=(",", ":")
        ).encode()
    )


def trailers(repo, commit):
    """Read Git trailers from the final head commit separately from its unstructured prose."""
    fmt = "%(trailers:only,unfold)"
    msg = git(repo, "show", "-s", f"--format={fmt}", commit).decode()
    return [
        line
        for line in msg.splitlines()
        if line.startswith(("NyeStack-Scope:", "NyeStack-Use:"))
    ]


def notes(scope, loaded, values):
    """Require one concrete evidence reference per required skill when generating or validating notes."""
    pairs = {}
    for entry in values:
        name, sep, value = entry.partition("=")
        if (
            not sep
            or name in pairs
            or len(value.strip()) < 8
            or len(value) > 1000
            or any(ord(c) < 32 for c in value)
        ):
            fail(
                "use one --evidence 'skill=check or artifact and observation' per required skill"
            )
        pairs[name] = value.strip()
    if set(pairs) != set(loaded):
        fail(
            f"evidence coverage differs; required={sorted(loaded)}, supplied={sorted(pairs)}"
        )
    if not loaded:
        return []
    return [f"NyeStack-Scope: {scope}"] + [
        f"NyeStack-Use: {k} {v[0]} {pairs[k]}" for k, v in loaded.items()
    ]


def delivery_api():
    """Load the pinned sibling by exact path without writing a bytecode cache into an installed skill."""
    return run_path(str(Path(__file__).with_name("worker_delivery.py")))


def task_obligations(path, selected):
    """Read once using dispatch's UTF-8 newline normalization. Never infer from candidate files."""
    if path is None:
        return None, {}
    task = path.read_text(encoding="utf-8")
    if not task.strip():
        fail("worker task is empty")
    identified = task_requirements(task)
    for name in identified:
        selected.setdefault(name, {})
    return task, identified


def worker(args, spec):
    """Pass actual selected guide text and the task through the chosen worker's standard input."""
    paths = []
    for value in args.path:
        path = PurePosixPath(value)
        if path.is_absolute() or ".." in path.parts or not path.parts or "\\" in value:
            fail("planned paths must be relative to the repo root without traversal")
        paths.append(path.as_posix())
    selected = required(spec, paths, args.require)
    if args.ordinary and selected:
        fail("ordinary checks cannot waive a matching path or assigned skill")
    task, identified = task_obligations(args.task, selected)
    if not args.path and not args.require and not args.ordinary and not identified:
        fail(
            "declare planned paths or required skills, or explicitly select ordinary project checks"
        )
    selected = with_compatibility_guides(args.guides, selected)
    loaded = guides(args.guides, selected)
    sections = []
    for name, (digest, body) in loaded.items():
        if name in identified:
            sections.append(f"Task text requires {name}: {identified[name]}.")
        sections.append(f"Required guide {name} (sha256 {digest})\n{body}")
    packet = "\n\n".join([*sections, "Assigned task\n" + task])
    if args.command == "brief":
        print(packet)
        return 0
    runner = args.runner[1:] if args.runner[:1] == ["--"] else args.runner
    if not runner:
        fail("dispatch requires a worker command that consumes its task on stdin")
    git_root = None
    if args.delivery_log or args.assignment or args.result_repo:
        if not (args.delivery_log and args.assignment and args.result_repo):
            fail(
                "receipt dispatch needs --delivery-log, --assignment and --result-repo"
            )
        delivery_api()["assignment_id"](args.assignment)
        git_root = Path(
            git(args.result_repo, "rev-parse", "--show-toplevel").decode().removesuffix("\n")
        ).resolve()
        if not args.result_repo.resolve().is_relative_to(git_root):
            fail("--result-repo resolves outside its Git root. Check the Git environment and retry.")
        if (
            args.delivery_log.resolve().is_relative_to(git_root)
            or args.delivery_log.exists()
            or args.delivery_log.is_symlink()
            or not args.delivery_log.parent.is_dir()
        ):
            fail("use a new controller-owned receipt outside the worker checkout")
    rc = subprocess.run(runner, input=packet.encode(), cwd=git_root).returncode
    if rc == 0 and args.delivery_log:
        if git(git_root, "status", "--porcelain", "--untracked-files=normal"):
            fail(
                "worker output must be committed and clean before the controller binds a delivery record"
            )
        tree = resolve(git_root, "HEAD", "tree")
        delivery_api()["write_delivery"](
            args.delivery_log,
            args.assignment,
            task.encode(),
            {k: v[0] for k, v in loaded.items()},
            tree,
        )
    return rc


def verification_plan(args):
    """Add the current controller plan's guide requirements without accepting any proof or receipt."""
    if not (args.context or args.stage is not None or args.require_guarantee
            or (args.head is not None and args.command != "check")):
        return None
    if not (args.head and args.context and args.stage) or args.candidate == "INDEX":
        fail("for a verification plan supply --context, --stage and full commit IDs for --base, "
             "--head and --candidate. Commit staged work first or use --require for an early brief.")
    planner = run_path(str(Path(__file__).resolve().with_name("verification_gate.py")))
    return planner["build_plan"](
        args.repo, args.base, args.head, args.candidate, args.stage,
        planner["read_json"](args.context), args.require_guarantee,
    )


def main():
    """Handle dispatch, evidence generation and protected acceptance using the same selection logic."""
    parser_type = run_path(str(Path(__file__).resolve().with_name("gate_arguments.py")))["GateParser"]
    parser = parser_type(description=__doc__)
    parser.add_argument(
        "--policy",
        type=Path,
        required=True,
        help="policy from the trusted project base",
    )
    parser.add_argument(
        "--guides", type=Path, default=GUIDES, help="installed or trusted skills root"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("brief", "dispatch", "requirements", "trailers", "check"):
        p = sub.add_parser(cmd)
        p.add_argument(
            "--require",
            action="append",
            default=[],
            help="skill required by the assigning operator",
        )
        p.add_argument(
            "--task", type=Path, required=cmd in ("brief", "dispatch"),
            help="controller task file for routing and, with a delivery record, task identity",
        )
        if cmd in ("brief", "dispatch"):
            p.add_argument("--path", action="append", default=[])
            p.add_argument("--ordinary", action="store_true")
            if cmd == "dispatch":
                p.add_argument(
                    "--assignment", help="unique controller-assigned work ID"
                )
                p.add_argument(
                    "--delivery-log",
                    type=Path,
                    help="new file only the controller can write",
                )
                p.add_argument(
                    "--result-repo",
                    type=Path,
                    help="run the worker at this checkout root and bind its final committed tree",
                )
                p.add_argument("runner", nargs=argparse.REMAINDER)
        else:
            p.add_argument("--repo", type=Path, default=Path.cwd())
            p.add_argument("--base", required=True)
            p.add_argument(
                "--candidate",
                required=True,
                help="candidate ref or INDEX for staged changes",
            )
            p.add_argument("--head", required=cmd == "check", help="PR head commit carrying the handoff")
            p.add_argument("--context", type=Path, help="recompute the trusted verification plan's guide set")
            p.add_argument("--stage", help="verification stage for --context")
            p.add_argument("--require-guarantee", action="append", default=[], help="additional guarantee for --context")
            if cmd == "trailers":
                p.add_argument("--evidence", action="append", default=[])
            if cmd == "check":
                p.add_argument(
                    "--assignment", help="expected controller-assigned work ID"
                )
                p.add_argument(
                    "--delivery-log",
                    type=Path,
                    help="trusted record retrieved by the controller",
                )
    args = parser.parse_args()
    spec, must_deliver = rules(args.policy)
    if args.command in ("dispatch", "brief"):
        if args.command == "dispatch" and must_deliver and not args.delivery_log:
            fail("trusted policy requires controller-recorded dispatch")
        return worker(args, spec)
    plan = verification_plan(args)
    plan_info = {"plan_sha256": plan["plan_sha256"]} if plan else {}
    base = resolve(args.repo, args.base, "tree")
    tip = (
        git(args.repo, "write-tree").decode().strip()
        if args.candidate == "INDEX"
        else resolve(args.repo, args.candidate, "tree")
    )
    change = changes(args.repo, base, tip)
    if plan and tip != plan["subject"]["tree"]:
        fail("candidate tree differs from the verification plan. Recheck the Git objects and rerun.")
    selected = required(spec, change, args.require)
    if plan:
        for name in plan["skills"]:
            selected.setdefault(name, {})
    task, identified = task_obligations(args.task, selected)
    rows = []
    head = None
    if args.command == "check":
        head = resolve(args.repo, args.head, "commit")
        base_commit = resolve(args.repo, args.base, "commit")
        candidate = resolve(args.repo, args.candidate, "commit")
        if candidate == head:
            if (
                git(args.repo, "merge-base", base_commit, head).decode().strip()
                != base_commit
            ):
                fail(
                    "head does not contain this base; check their actual combined candidate"
                )
        elif git(
            args.repo, "show", "-s", "--format=%P", candidate
        ).decode().split() != [base_commit, head]:
            fail("candidate is not the merge of this base and head")
        rows = trailers(args.repo, head)
        for row in rows:
            if row.startswith("NyeStack-Use: "):
                name, _, _ = row.removeprefix("NyeStack-Use: ").split(" ", 2)
                selected.setdefault(name, {})
    selected = with_compatibility_guides(args.guides, selected)
    loaded = guides(args.guides, selected)
    scope = handoff_digest(change, loaded)
    if args.command == "requirements":
        reasons = {
            name: {
                "assigned_by_operator": name in args.require,
                "matched_checks": {
                    kind: sorted(paths) for kind, paths in sorted(checks.items())
                },
            }
            for name, checks in sorted(selected.items())
        }
        if plan:
            for name in plan["skills"]:
                reasons[name]["verification_stage"] = plan["stage"]
        for name, reason in identified.items():
            reasons[name]["task_reason"] = reason
        if "comment-code" in loaded and "enforce-lint-rules" in loaded:
            reasons["enforce-lint-rules"]["via_compatibility_guide"] = "comment-code"
        print(
            json.dumps(
                {"required": sorted(loaded), "scope": scope, "reasons": reasons, **plan_info},
                indent=2,
            )
        )
    elif args.command == "trailers":
        print("\n".join(notes(scope, loaded, args.evidence)))
    else:
        if loaded or rows:
            observations = []
            for row in rows:
                if row.startswith("NyeStack-Use: "):
                    name, _hash, evidence = row.removeprefix("NyeStack-Use: ").split(
                        " ", 2
                    )
                    observations.append(f"{name}={evidence}")
            if sorted(rows) != sorted(notes(scope, loaded, observations)):
                fail(
                    "missing, stale or conflicting skill trailers; regenerate against the actual delta and trusted guides"
                )
        if must_deliver or args.delivery_log or args.assignment:
            if not args.delivery_log or not args.assignment:
                fail(
                    "trusted policy requires the controller's delivery record and assignment"
                )
            record = delivery_api()["verify_delivery"](
                args.delivery_log,
                args.assignment,
                {k: v[0] for k, v in loaded.items()},
                resolve(args.repo, head, "tree"),
            )
            if task is not None and record["task_sha256"] != sha(task.encode()):
                fail(
                    "delivery record covers a different task. Check --task against the controller "
                    "assignment. For changed obligations, dispatch again with a fresh assignment "
                    "and delivery record, then rerun check."
                )
            unreported = record["guide_sha256"].keys() - loaded.keys()
            if unreported:
                fail(
                    f"missing final evidence for controller-delivered guides: {sorted(unreported)}"
                )
        observed = static_checks(args.repo, tip, change, selected)
        print(
            json.dumps(
                {
                    **plan_info,
                    "base_tree": base,
                    "candidate_tree": tip,
                    "head": head,
                    "scope": scope,
                    "required": sorted(loaded),
                    "observations": observed,
                    "controller_delivery_verified": bool(args.delivery_log),
                    **({"task_delivery_verified": bool(args.delivery_log)} if task is not None else {}),
                },
                indent=2,
            )
        )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, SyntaxError, TypeError, RecursionError) as exc:
        print(f"Skill gate refused: {exc}", file=sys.stderr)
        raise SystemExit(2)

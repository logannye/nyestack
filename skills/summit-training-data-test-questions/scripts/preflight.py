"""Check a biology/medicine v1 task or build a new independent training ZIP."""
import argparse
import io
import json
import re
import sys
import zipfile
import zlib
from decimal import Decimal, DecimalException, Inexact, localcontext
from pathlib import Path


FIELDS = {
    "clinical_diagnostics", "molecular_cell_genomics", "neuroscience",
    "ecology_plant", "biology_other",
}
IMAGE_TYPES = (
    "image_quantitative_derivation", "image_classification_identification",
    "image_multistep_discrete_reasoning", "graph_extraction_computation", "other_admin_approved",
)
IMAGE_ENTRIES = ("image.png", "image.jpg", "image.jpeg", "image.webp", "image.gif")
REFERENCE_ENTRIES = ("reference.pdf", "reference.png", "reference.jpg", "reference.jpeg",
                     "reference.webp", "reference.txt")
ASSETS = (("image", IMAGE_ENTRIES, 5), ("referenceFile", REFERENCE_ENTRIES, 10))
WRITING_TOOL = r"(?:AI|artificial intelligence|ChatGPT|(?:a )?(?:large )?language model|(?:an )?LLM)"
PRIVATE_NOTE = r"working draft|internal practice|internal review only"
DRAFT_LABEL = re.compile(
    rf"\b(?:{PRIVATE_NOTE}"
    rf"|{WRITING_TOOL}[\s‐‑–-]+(?:authored|written|assistance|writing|drafted|edited"
    r"|(?:assisted|generated)(?=\s*(?:[.:,;]|$)|\s+(?:writing|draft|question|solution|rubric|text|item|prose)\b))"
    r"|(?:written|authored|drafted|generated|edited|polished|revised|assisted)\s+"
    rf"(?:by|using|with(?: the help of)?)\s+{WRITING_TOOL})\b", re.I
)
FRACTION = re.compile(r"\\frac\s*\{(-?\d+)\}\s*\{(\d+)\}")
CODE = re.compile(r"^ {0,3}(\x60{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$|(\x60+)[^\n]*?\2", re.M | re.S)
STEM_LITERAL = re.compile(r'(?<!\\)\$(?:\\.|[^$\\])*\$|“[^”\n]*”|"[^"\n]*"')
NARRATION = re.compile(
    r"\b(?:[Ww]e|[Oo]ur|[Mm]y|I(?=\s+(?:can|could|have|found|record(?:ed)?|test(?:ed)?|"
    r"(?:observe|measure|induce|introduce|use)d?)\b))\b"
)
SIMULATION = re.compile(r"\bsimulat(?:e[ds]?|ing|ions?)\b", re.I)
TEX = re.compile(r"\\[a-zA-Z]+|\\.|[$}{]")
BROKEN_MACRO = re.compile(r"\t(?:imes|heta|ext[a-z]*|ilde|au|frac|binom)\b|\r(?:ight[a-z]*|angle|ho|vert)\b")
MATH_COMMANDS = {r"\frac", r"\mathrm", r"\prime", r"\times", r"\div", r"\sqrt"}


def comparable(value):
    """Recognize literal spellings and simple integer fraction markup only."""
    return " ".join(FRACTION.sub(r"\1/\2", value.replace("$", "")).split())


def stem_issues(value):
    """Check stem prose while preserving the original character offsets."""
    def mask(match):
        return " " * len(match.group())

    prose = STEM_LITERAL.sub(mask, CODE.sub(mask, value))
    for match in NARRATION.finditer(prose):
        yield (f"task.questionText, character {match.start() + 1}: SUM003 "
               f"{match.group()!r} suggests first-person narration in an exam stem. "
               "State the observation or condition in impersonal prose. "
               "Keep necessary direct quotations in quotation marks.")
    for match in SIMULATION.finditer(prose):
        yield (f"task.questionText, character {match.start() + 1}: SUM006 "
               f"{match.group()!r} frames the case as a simulation. "
               "Write the hypothetical vignette directly. State the conditions and "
               "keep any model predictions distinct from measurements.")


def math_errors(value):
    # Mask Markdown code so embedded source is not interpreted as a math field.
    visible = CODE.sub(lambda match: " " * len(match.group()), value)
    if re.search(r"[\x08\x0c]", visible):
        yield "decoded control character; double TeX backslashes when encoding JSON"
    if re.search(r"(?<!\\)\$\$", visible):
        yield "use single-dollar inline math, including standalone equations"
    start = None
    depth = 0
    for match in TEX.finditer(visible):
        token = match.group()
        if token in (r"\(", r"\)", r"\[", r"\]"):
            yield "use $...$ for math delimiters"
        if token == "$":
            if start is None:
                start = match.end()
                depth = 0
            else:
                expression = visible[start:match.start()]
                if BROKEN_MACRO.search(expression):
                    yield f"apparent JSON escape inside math near character {start}; double TeX backslashes in JSON"
                if not expression.strip() or depth:
                    yield f"empty math or unmatched braces near character {start}"
                start = None
        elif start is not None:
            if token == "{":
                depth += 1
            elif token == "}":
                if depth == 0:
                    yield f"unmatched closing brace at character {match.start() + 1}"
                else:
                    depth -= 1
            if token == r"\\" and re.match(r"[A-Za-z]", visible[match.end():]):
                yield "double backslash before a macro in decoded math; check JSON escaping"
        elif token in MATH_COMMANDS:
            yield f"{token} appears outside math at character {match.start() + 1}"
    if start is not None:
        yield f"unclosed $ at character {start}; escape literal dollar signs"


def editorial_notes(value, path="", *, summit=False):
    if isinstance(value, dict):
        if "summit_private_v1" in value:
            yield (f"{path or 'package'}: SUM004 private review record in the export. "
                   "Rebuild from the submission fields alone.")
        for key, item in value.items():
            yield from editorial_notes(item, f"{path}.{key}" if path else key, summit=summit)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from editorial_notes(item, f"{path}[{i}]", summit=summit)
    elif isinstance(value, str):
        if "summit_private_v1" in value or ".nyestack-summit/" in value:
            yield f"{path}: SUM004 private review data in the export. Remove it and rebuild."
        match = DRAFT_LABEL.search(value) if summit else re.search(rf"\b(?:{PRIVATE_NOTE})\b", value, re.I)
        if match:
            yield (f"{path}, character {match.start() + 1}: SUM001 possible drafting note "
                   "in exported content. Keep editorial notes in the private handoff. "
                   "Preserve required declarations and exact source titles.")


def check(package, *, summit=False):
    issues = list(editorial_notes(package, summit=summit))

    def issue(field, reason):
        issues.append(f"{field}: {reason}")

    def check_text(field, value, cap=None, *, minimum=None):
        if not isinstance(value, str) or not value.strip():
            issue(field, "supply nonempty text")
            return ""
        if minimum and len(value) < minimum:
            repair = ("State the deciding facts and the precise ask" if field == "questionText"
                      else "Show the reasoning from the givens to the key")
            issue(f"task.{field}", f"SUM007 only {len(value)} characters. The v1 profile requires at least {minimum}. "
                  f"{repair} and recheck the character count.")
        if cap and len(value) > cap:
            issue(field, f"exceeds {cap} characters")
        for reason in math_errors(value):
            issue(field, reason)
        return value

    def strings(field, value):
        if not isinstance(value, list):
            issue(field, "supply a JSON array of strings")
            return []
        return [check_text(f"{field}[{i}]", item, 5000) for i, item in enumerate(value)]

    if not isinstance(package, dict) or not isinstance(package.get("task"), dict):
        return ["task: provide the outer package object and its task object"]
    if package.get("schema_version") != "summit-task-package-v1":
        issue("schema_version", "use summit-task-package-v1")
    task = package["task"]
    for name in ("questionType", "reasoningOrKnowledge", "knowledgeOrReasoning", "taskType"):
        label = task.get(name)
        if summit and isinstance(label, str) and label.strip().casefold() == "knowledge":
            issue(f"task.{name}", "SUM005 knowledge questions are ineligible. Supply the necessary facts, "
                  "redesign the inference and check the Reasoning label in the form.")
    for name, supported in (
        ("domain", ("biology_medicine",)), ("modality", ("text_only", "image_reference")),
        ("answerType", ("exact_match", "multiple_choice")),
    ):
        if task.get(name) not in supported:
            issue(name, f"supported values: {', '.join(supported)}; use the manual checklist for other profiles")
    if issues:
        return issues
    if not isinstance(task.get("field"), str) or task["field"] not in FIELDS:
        issue("field", "use a Biology/Medicine field key")
    if task["modality"] == "text_only":
        if task.get("taskType") != "not_applicable" or task.get("image") is not None:
            issue("taskType/image", "text_only requires not_applicable and no image entry")
    else:
        if task.get("taskType") not in IMAGE_TYPES:
            issue("taskType", "supply a supported image task type")
        image = task.get("image")
        if not isinstance(image, dict) or image.get("entry") not in IMAGE_ENTRIES:
            issue("image.entry", "declare one top-level image.png, image.jpg, image.jpeg, image.webp or image.gif")
        check_text("imageCreationTool", task.get("imageCreationTool"))
        check_text("imageNecessityExplanation", task.get("imageNecessityExplanation"))
    check_text("subdomain", task.get("subdomain"))
    stem = check_text("questionText", task.get("questionText"), 3000, minimum=30)
    if summit:
        issues.extend(stem_issues(stem))
    check_text("solution", task.get("solution"), 30000, minimum=50)
    if task["answerType"] == "exact_match":
        if task.get("multipleChoiceOptions") not in (None, []):
            issue("multipleChoiceOptions", "exact_match uses an empty or omitted options array")
        keys = strings("finalAnswer", task.get("finalAnswer"))
        if len(keys) != 1:
            issue("finalAnswer", "supply one bare canonical answer, with variants in their own array")
        variants = strings("acceptableAnswerVariants", task.get("acceptableAnswerVariants", []))
        acceptable = {comparable(x) for x in keys + variants if x.strip()}
    else:
        options = strings("multipleChoiceOptions", task.get("multipleChoiceOptions"))
        if not 5 <= len(options) <= 12 or len({comparable(x) for x in options}) != len(options):
            issue("multipleChoiceOptions", "supply five to twelve distinct options, correct option first")
        acceptable = {comparable(options[0])} if options and options[0] else set()
    precision = task.get("answerPrecision")
    if not isinstance(precision, dict):
        issue("answerPrecision", "supply an object with kind")
    elif precision.get("kind") in ("decimal_places", "significant_figures"):
        minimum = 1 if precision["kind"] == "significant_figures" else 0
        digits = precision.get("digits")
        if type(digits) is not int or digits < minimum:
            issue("answerPrecision.digits", f"provide an integer of at least {minimum}")
    elif precision.get("kind") != "none":
        issue("answerPrecision.kind", "use none, decimal_places or significant_figures")

    rubric = task.get("rubric")
    if not isinstance(rubric, dict):
        issue("rubric", "supply the rubric object")
        return issues
    wrong = strings("rubric.commonWrongAnswers", rubric.get("commonWrongAnswers", []))
    if any(comparable(x) in acceptable for x in wrong):
        issue("rubric.commonWrongAnswers", "remove the key or its recognized equivalent")
    rows = rubric.get("criteria")
    if not isinstance(rows, list) or not 3 <= len(rows) <= 5:
        issue("rubric.criteria", "provide three to five criteria")
        return issues
    ids, points, final_rows = set(), [], []
    for i, row in enumerate(rows):
        field = f"rubric.criteria[{i}]"
        if not isinstance(row, dict):
            issue(field, "supply a criterion object")
            continue
        ident = row.get("id")
        if not isinstance(ident, str) or not ident.strip() or ident in ids:
            issue(field + ".id", "supply a unique nonempty string")
        else:
            ids.add(ident)
        description = check_text(field + ".description", row.get("description"))
        weight = row.get("points")
        if type(weight) not in (int, Decimal) or not 0 < weight <= 10:
            issue(field + ".points", "supply a positive numeric weight within the ten-point total")
            weight = None
        else:
            weight = Decimal(weight)
            points.append(weight)
        flag = row.get("isFinalAnswer")
        if type(flag) is not bool:
            issue(field + ".isFinalAnswer", "use JSON true or false")
        elif flag:
            final_rows.append((description, weight))
    with localcontext() as context:
        # Allow every supplied significant digit plus carry places. Check rounding
        # so an extremely small surplus cannot disappear into an apparent ten.
        context.prec = 2 + sum(len(point.as_tuple().digits) for point in points)
        total = sum(points, Decimal(0))
        if total != 10 or context.flags[Inexact]:
            issue("rubric.criteria", "assign exactly ten total points")
    if len(final_rows) != 1:
        issue("rubric.criteria", "mark exactly one final-answer criterion")
    else:
        description, weight = final_rows[0]
        if weight is not None and points and (weight < max(points) or points.count(weight) > 1):
            issue("rubric.criteria", "give the final-answer row the largest weight")
        desc = comparable(description)
        if acceptable and not any(re.search(r"(?<![\w/+\-.])" + re.escape(key) + r"(?![\w/]|\.\d)", desc)
                                  for key in acceptable if key):
            issue("rubric.criteria", "state the key or a supplied accepted spelling in the final row")
    return issues


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"{value} is not a JSON number")


def parse_package(text):
    return json.loads(text, object_pairs_hook=unique_fields, parse_float=Decimal,
                      parse_constant=reject_constant)


def check_archive(archive, *, summit=False):
    names = archive.namelist()
    if len(names) != len(set(names)) or "task.json" not in names:
        raise ValueError("SUM002 rebuild the ZIP with one root task.json and no duplicate entries")
    if archive.getinfo("task.json").file_size > 10 * 1024 * 1024:
        raise ValueError("task.json exceeds the local 10 MiB read limit. Inspect the export manually.")
    package = parse_package(archive.read("task.json").decode("utf-8"))
    issues = check(package, summit=summit)
    if not isinstance(package, dict) or not isinstance(package.get("task"), dict):
        return issues
    task = package["task"]
    expected = {"task.json"}
    for field, allowed, limit in ASSETS:
        asset = task.get(field)
        if asset is None:
            continue
        if not isinstance(asset, dict) or asset.get("entry") not in allowed:
            issues.append(f"{field}.entry: choose a root filename from {', '.join(allowed)}")
            continue
        name = asset["entry"]
        expected.add(name)
        if name not in names:
            issues.append(f"{field}.entry: add missing {name} at the ZIP root")
        elif not archive.getinfo(name).file_size:
            issues.append(f"{name}: replace the empty attachment or remove its declaration")
        elif archive.getinfo(name).file_size > limit * 1024 * 1024:
            issues.append(f"{name}: reduce the attachment to {limit} MB or less")
        elif name == "reference.txt":
            issues.extend(editorial_notes(archive.read(name).decode("utf-8"), name, summit=summit))

    if archive.comment:
        issues.append("SUM002 ZIP comment: build a fresh archive without review notes or comments")
    for entry in archive.infolist():
        if entry.filename not in expected:
            issues.append(f"SUM002 {entry.filename!r}: rebuild using only task.json and declared assets")
        if entry.comment:
            issues.append(f"SUM002 {entry.filename} comment: keep entry comments out of the export")
    return issues


def export_fields(package):
    """Only write the known v1 shape. Legacy read-only checks tolerate additional fields."""
    def known(obj, path, names):
        if isinstance(obj, dict) and (extra := obj.keys() - set(names.split())):
            raise ValueError(f"LAB001 {path}.{min(extra)}: unexpected field in delivery. Move extra metadata "
                             "outside the ZIP and use the v1 fields in references/summit-rules.md.")

    known(package, "package", "schema_version task")
    task = package["task"]
    known(task, "task", "domain field subdomain modality taskType image imageCreationTool "
          "imageNecessityExplanation questionText answerType finalAnswer acceptableAnswerVariants "
          "multipleChoiceOptions answerPrecision solution rubric references referenceFile")
    known(task["answerPrecision"], "task.answerPrecision", "kind digits")
    known(task["rubric"], "task.rubric", "criteria commonWrongAnswers")
    for i, row in enumerate(task["rubric"]["criteria"]):
        known(row, f"task.rubric.criteria[{i}]", "id description points isFinalAnswer")
    if task["answerType"] == "multiple_choice" and any(
            task.get(k) not in (None, []) for k in ("finalAnswer", "acceptableAnswerVariants")):
        raise ValueError("LAB002 task.multipleChoiceOptions: the first option stores the key. "
                         "Remove stale finalAnswer and acceptableAnswerVariants before building.")
    if not isinstance(task.get("references"), str) or not task["references"].strip():
        raise ValueError("LAB003 task.references: describe the original derivation or cite the "
                         "supporting material with a precise location before building.")
    if task["answerPrecision"].get("kind") == "none" and task["answerPrecision"].get("digits") is not None:
        raise ValueError("LAB001 task.answerPrecision.digits: remove unused digits for exact answers")
    for key in ("imageCreationTool", "imageNecessityExplanation"):
        if task["modality"] == "text_only" and task.get(key) not in ("", None):
            raise ValueError(f"LAB001 task.{key}: remove image metadata for text-only delivery")
    for field, _, _ in ASSETS:
        asset = task.get(field)
        known(asset, f"task.{field}", "entry fileName")
        if isinstance(asset, dict) and "fileName" in asset:
            name = asset["fileName"]
            if not isinstance(name, str) or not name.strip() or "/" in name or chr(92) in name:
                raise ValueError(f"LAB001 task.{field}.fileName: supply a public filename without a path")


def read_member(path, limit):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"LAB004 {path.name}: supply a regular local file, without a symlink")
    with path.open("rb") as stream:
        data = stream.read(limit * 1024 * 1024 + 1)
    if not data or len(data) > limit * 1024 * 1024:
        raise ValueError(f"LAB004 {path.name}: supply a nonempty file of at most {limit} MiB")
    return data


def build(path, destination):
    """Preflight the exact bytes in memory before creating an exclusive output file."""
    if path.suffix.lower() != ".json" or destination.suffix.lower() != ".zip":
        raise ValueError("LAB005 --build needs an input .json and a new output .zip")
    members = {"task.json": read_member(path, 10)}
    package = parse_package(members["task.json"].decode("utf-8"))
    issues = check(package)
    if issues:
        return issues
    export_fields(package)
    for field, allowed, limit in ASSETS:
        asset = package["task"].get(field)
        if asset is None:
            continue
        if not isinstance(asset, dict) or asset.get("entry") not in allowed:
            raise ValueError(f"LAB004 task.{field}.entry: choose a permitted root filename from {allowed}")
        name = asset["entry"]
        members[name] = read_member(path.parent / name, limit)

    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, content in members.items():
            archive.writestr(zipfile.ZipInfo(name), content, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(data) as archive:
        issues = check_archive(archive)
        if issues:
            return issues
    try:
        with destination.open("xb") as stream:
            stream.write(data.getvalue())
    except FileExistsError:
        raise ValueError(f"LAB005 {destination} already exists. Choose a new versioned ZIP name.") from None
    if destination.read_bytes() != data.getvalue():
        raise ValueError(f"LAB005 {destination} differs from the checked bytes. Rebuild to a new file.")
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("package", type=Path, help="path to task.json or the final .zip")
    parser.add_argument("--profile", choices=("independent", "summit"), default="independent",
                        help="independent by default. Use summit only for portal checks")
    parser.add_argument("--build", type=Path, metavar="NEW.zip",
                        help="package a v1 JSON and declared sibling assets. Otherwise read only")
    args = parser.parse_args()
    path = args.package
    summit = args.profile == "summit"
    if args.build and summit:
        parser.error("--profile summit is read-only. Omit --build for portal validation.")
    try:
        if args.build:
            errors = build(path, args.build)
        elif path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path) as archive:
                errors = check_archive(archive, summit=summit)
        else:
            errors = check(parse_package(path.read_text(encoding="utf-8")), summit=summit)
    except (OSError, ValueError, DecimalException, zipfile.BadZipFile,
            RuntimeError, EOFError, zlib.error) as exc:
        errors = [str(exc)]
    for error in errors:
        print(f"{path}: {error}", file=sys.stderr)
    if errors:
        print("Correct the input and rerun the same python3 scripts/preflight.py command.", file=sys.stderr)
        return 1
    if args.build:
        print(f"Created and checked {args.build}")
    if summit:
        print("Mechanical checks passed. In the live form select Reasoning, the grading type and "
              "Original or Published source. The contributor verifies the answer and portal preview.")
    else:
        print("Independent v1 format checks passed. Review the science, grading, source rights and "
              "learner view separately. Record the item type (normally Reasoning) and answer origin "
              "(Original or Published source) outside the ZIP.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

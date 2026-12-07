"""Read-only metadata and notation checks for a Biology/Medicine task.json package."""
import argparse
import json
import re
import sys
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
FRACTION = re.compile(r"\\frac\s*\{(-?\d+)\}\s*\{(\d+)\}")
CODE = re.compile(r"^ {0,3}(\x60{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$|(\x60+)[^\n]*?\2", re.M | re.S)
TEX = re.compile(r"\\[a-zA-Z]+|\\.|[$}{]")
BROKEN_MACRO = re.compile(r"\t(?:imes|heta|ext[a-z]*|ilde|au|frac|binom)\b|\r(?:ight[a-z]*|angle|ho|vert)\b")
MATH_COMMANDS = {r"\frac", r"\mathrm", r"\prime", r"\times", r"\div", r"\sqrt"}


def comparable(value):
    """Recognize literal spellings and simple integer fraction markup only."""
    return " ".join(FRACTION.sub(r"\1/\2", value.replace("$", "")).split())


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


def check(package):
    issues = []

    def issue(field, reason):
        issues.append(f"{field}: {reason}")

    def check_text(field, value, cap=None):
        if not isinstance(value, str) or not value.strip():
            issue(field, "supply nonempty text")
            return ""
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
    check_text("questionText", task.get("questionText"), 3000)
    check_text("solution", task.get("solution"), 30000)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task_json", type=Path)
    path = parser.parse_args().task_json
    try:
        package = json.loads(
            path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields,
            parse_float=Decimal, parse_constant=reject_constant,
        )
        errors = check(package)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        errors = [str(exc)]
    for error in errors:
        print(f"{path}: {error}", file=sys.stderr)
    if errors:
        return 1
    print("Mechanical checks passed. Inspect the rendered portal preview and ambiguous notation. "
          "The contributor must check scientific correctness, answer equivalence, originality, "
          "and any declared image and reference files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

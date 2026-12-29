"""Navigate subject questions, shared structure and candidate proof obligations."""

from collections import Counter
import csv
import io
import re
from string import ascii_lowercase

from engine_io import key, sha
from proof_catalog import Library, fields, identifier, references, require
from proof_shapes import load_projection
from route import interpretations, searchable, tokens

DOMAINS = {"M": "Mathematics", "P": "Physics", "C": "Computer science", "B": "Biology"}
ORIGINAL = "f528ae403a7f69b8e95649faa98f6b0197c6dcde1e8e478f46293de8bb4089f4"
UNINFORMATIVE = set("prove show derive verify problem establish valid compute implied find specified guarantee condition general preserve".split())
# Keep notation such as g-formula and Boolean signalling distinct from generic prompts.
NOTATION = (set(ascii_lowercase) - {"a", "i", "s"}) | {"integer", "boolean", "number"}
GENERAL = {"boolean", "bound", "formula", "integer", "law", "model", "number", "proof", "theorem", "union"}
CHALLENGE = re.compile(r"\b(counter[ -]?(?:example|model)s?|refute|refutation|fails?|failure|false|"
                       r"challenge|negative[ -]+(?:edge|weight|case|example|control)s?)\b")
SCOPE = ("Discovery only. Reviews assess model scope. Recheck the statement, every ordered argument, "
         "observation, current "
         "support and permission in the receiving project. A tag or reported input proves nothing.")


def check(ok, at, fix):
    if not ok:
        raise ValueError(f"research-questions.json/{at}: NYE-MAP-01 search held. {fix} "
                         "Rerun proof_library.py explore --overview.")


def words(text):
    return [w for w in tokens(text, keep=NOTATION) if w not in UNINFORMATIVE]


def check_review(lib, clients, i, q):
    """Tie the model assessment to named results without granting it proof status."""
    review = q["review"]
    at = i + ".review"
    keys = {"established", "assumptions", "limitations", "residual"}
    check(type(review) is dict and review.keys() == keys | {"status", "declarations"} and
          review["status"] in ("exact_model", "restricted_case") and
          all(type(review[k]) is str and review[k].isprintable() and review[k].strip() and len(review[k]) <= 1024
              for k in keys), at, "State the assessed model, assumptions, limits and remaining obligation.")
    names = review["declarations"]
    check(type(names) is list and names and all(type(n) is str for n in names) and len(set(names)) == len(names),
          at, "List the distinct declarations supporting this assessment.")
    linked = [lib.entries[label] for label in q["links"]]
    core = {ref["theorem"] for entry in linked for ref in references(entry)}
    support = {ref["theorem"] for entry in linked for ref in [entry["law"], entry["application"], *entry["related"]]}
    for n in names:
        check(n in core or n in clients and i in clients[n]["questions"], at + "." + n,
              "Cite a declaration from this question's linked laws or optional clients.")
    check(any(n in support or n in clients and clients[n]["role"] in ("law", "application") for n in names),
          at, "Cite a supporting declaration. A challenge alone cannot establish the assessed claim.")


def validate(lib, data, clients=None):
    fields(data, "version source families structures questions", "research-questions.json")
    groups, structures, rows = (data[k] for k in ("families", "structures", "questions"))
    check(type(data["version"]) is int and data["version"] == 1 and data["source"] == ORIGINAL and
          all(type(table) is dict and table for table in (groups, structures, rows)),
          "source", "Restore the reviewed question set and maps.")
    skills = {path.split("/")[1] for path in lib.resources if path.endswith("/SKILL.md")}
    anchors = set()
    for name, group in groups.items():
        fields(group, "anchors boundary examples package skills topic", name)
        check(all(type(group[k]) is list and group[k] and len(group[k]) == len(set(group[k]))
                  for k in ("anchors", "skills", "examples")) and set(group["skills"]) <= skills and
              set(group["examples"]) <= lib.entries.keys(), name, "Restore unique anchor, guide and law IDs.")
        for i in group["anchors"]:
            check(i not in anchors and i in rows and rows[i].get("family") == name,
                  name, f"Give {i} one counting family and retain secondary structural links.")
            anchors.add(i)
    check(len(anchors) == 40 and len(groups) == 12, "families", "Reconcile the original development anchors.")
    for k, row in structures.items():
        fields(row, "name preserve loss", k)
        check(identifier(k) and all(type(v) is str and v.strip() for v in row.values()), k,
              "Identify the operation, what travels and what can be lost.")
    if clients is None:
        clients = optional_index(lib)
    used = set()
    for i, q in rows.items():
        check(re.fullmatch("[MPCB][0-9]{2,3}", i) and type(q) is dict, i, "Restore the source ID and fields.")
        names = "family subject scope question structures fit guide obligation aliases links"
        check(("review" in q) == (i in anchors), i, "Provide one model assessment for each priority question only.")
        fields(q, names + (" units" if "units" in q else "") + (" review" if i in anchors else ""), i)
        check(q["family"] in groups and q["guide"] in skills and q["fit"] in ("specific", "adjacent", "general"),
              i, "Select a family, decision fit and current evidence guide.")
        check(type(q["structures"]) is list and q["structures"] and set(q["structures"]) <= structures.keys()
              and len(q["structures"]) == len(set(q["structures"])), i, "Resolve every distinct structural link.")
        check(type(q["links"]) is dict and q["links"].keys() <= lib.entries.keys() and
              type(q["aliases"]) is list and all(type(s) is str and s.strip() for s in
              [q["subject"], q["question"], q["obligation"], q.get("units", "unspecified"),
               *q["links"].values(), *q["aliases"]]), i, "Supply the receiving task and one limit per linked law.")
        if i[0] in "BP" or q["scope"] == "Scientific model":
            check("units" in q, i, "Restore the units, observation scale or normalization of the receiving model.")
        if i in anchors:
            check_review(lib, clients, i, q)
        used.update(q["structures"])
    check(used == structures.keys(), "structures", "Remove unused tags or link them to a question.")
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["Original ID", "Discipline", "Original number", "Original heading",
                     "Qualifying subject", "Scope", "Example proof target"])
    for i in sorted(rows, key=lambda k: (list(DOMAINS).index(k[0]), int(k[1:]))):
        q = rows[i]
        writer.writerow([i, DOMAINS[i[0]], int(i[1:]), q["subject"], q["subject"], q["scope"], q["question"]])
    check(sha(stream.getvalue().encode("utf-8-sig")) == ORIGINAL, "source",
          "Restore the exact subjects and questions. Version new collections separately.")
    return anchors


def overview(data):
    counts = Counter(q["family"] for q in data["questions"].values())
    assessments = Counter(q["review"]["status"] for q in data["questions"].values() if "review" in q)
    return dict(source=data["source"], domains=DOMAINS, model_reviews=dict(assessments),
                families={k: dict(row, count=counts[k]) for k, row in data["families"].items()},
                structures=data["structures"], scope=SCOPE)


def question_scores(raw, clean, rows):
    """Preserve literal source identity before inferring possible operations."""
    if not clean:
        return {}

    def plain(sentence):
        return " ".join(sentence.casefold().strip(".!? ").split())

    literal = plain(raw)
    exact = {i: 1000 for i, q in rows.items() if literal in
             (plain(q["question"]), plain(q["subject"]), plain(q["subject"] + ". " + q["question"]))}
    if exact:
        return exact
    return lexical(clean, {i: [q["subject"], q["question"], q["obligation"], *q["aliases"],
                              q["subject"] + " " + q["question"]] for i, q in rows.items()})


def lexical(text, docs):
    """Rank exact aliases above overlaps. Require a specific cue for partial matches."""
    query = words(text)
    if not query:
        return {}
    terms = set(query) - {"between", "first", "short", "three", "help", "person", "name", "me", "note"}
    counts = Counter()
    bags = {}
    for name, phrases in docs.items():
        bag = [words(p) for p in phrases]
        index = {w for phrase in bag for w in phrase}
        bags[name] = bag, index
        counts.update(index)
    scores = {}
    for name, (bag, index) in bags.items():
        overlap = terms & index
        if query in bag:
            scores[name] = 1000
        elif len({w.removesuffix("ing") for w in overlap}) >= 2 and any(
                len(w) > 1 and counts[w] <= 20 for w in overlap):
            scores[name] = sum(1 + 20 // counts[w] for w in overlap)
        elif (len(query) == 1 and len(query[0]) > 1 and query[0] not in GENERAL
              and counts[query[0]] <= 3 and overlap):
            scores[name] = 5
    return scores


def ordered(scores, limit):
    return sorted(scores, key=lambda n: (-scores[n], n))[:limit]


def query_shape(conclusion, binder, symbol):
    parsed = []
    require(len(binder) <= 64 and len(symbol) <= 64, "shape", "Narrow the query to at most 64 filters.")
    for value in binder:
        m = re.fullmatch(r"(0|[1-9][0-9]{0,2})=(.{1,512})", value)
        require(m and int(m[1]) < 512, "binder", "Supply zero-based SLOT=HEAD, for example 2=Monotone.")
        parsed.append((int(m[1]), m[2]))
    return dict(conclusion=conclusion, binders=parsed, contains=symbol)


def optional_index(lib):
    import proof_optional
    policy = proof_optional.profile(lib)
    views = proof_optional.load_signatures(lib, policy)
    clients, uses = {}, {}
    for spec in policy["modules"].values():
        for case in spec["cases"]:
            for dep in case["requires"]:
                uses.setdefault(dep, []).append(case)
    for module, spec in policy["modules"].items():
        cases = {c["theorem"]: c for c in spec["cases"]}
        for name, contract in spec["targets"].items():
            parents = uses.get(name, [])
            case = cases.get(name, dict(theorem=name, role="support", requires=[], excludes=[],
                                        questions=sorted({q for c in parents for q in c["questions"]}),
                                        scope="Check this auxiliary theorem in the statement of its client."))
            clients[name] = dict(case, module=module, target=contract, signature=views[name],
                                 used_by=[c["theorem"] for c in parents],
                                 boundary=spec["boundary"], imports=spec["imports"], source=spec["sha256"],
                                 profile=policy["lock"], policy=key(spec), clients=spec.get("clients", {}),
                                 status="requires-separate-provider-and-application",
                                 replay=["proof_optional.py", "replay", "--signatures"])
    return clients


def explore(lib, *, query="", question=None, family=None, structure=None, guide=None, law=None,
            needs=None, direction=None, have=(), limit=5, guides=(), anchors_only=False, offset=0, summary=False,
            theorem=None, uses=None, conclusion=None, binder=(), symbol=(), _all_matches=False):
    from proof_shapes import matches
    require(1 <= limit <= 32 and 0 <= offset <= 4096, "page", "Use limit 1–32 and offset 0–4096.")
    require(len(query) <= 16384 and all(identifier(v) for v in have), "query",
            "Split long questions and use registered premise labels.")
    data = lib.table("research-questions.json")
    clients = optional_index(lib)
    anchors = validate(lib, data, clients)
    shapes, roots, edges = load_projection(lib)
    if summary:
        return dict(overview(data), laws=len(shapes), optional_targets=len(clients))
    rows, structures = data["questions"], data["structures"]
    tags = {v for row in lib.entries.values() for v in row["requires"]}
    for value, choices, at in [(question, rows, "question"), (family, data["families"], "family"),
                               (structure, structures, "structure"), (law, lib.entries, "law"),
                               (needs, tags, "needs")]:
        check(value is None or value in choices, at, "Choose a known ID from --overview or describe.")
    check(guide is None or f"skills/{guide}/SKILL.md" in lib.resources, "guide", "Supply a registered guide.")
    check(set(have) <= tags, "have", "Report only catalog prerequisite labels.")
    raw = query.strip()
    if theorem is None and raw in roots:
        theorem, raw = raw, ""
    clean = searchable(raw) if raw else ""
    explicit = {k for k in re.findall(r"\b[MPCB][0-9]{2,3}\b", clean.upper()) if k in rows}
    qs = question_scores(raw, clean, rows)
    direct = lexical(clean, {k: [k, e["topic"], e["goal"], e["claim"], *e["requires"],
                                     shapes[k]["conclusion"]] for k, e in lib.entries.items()})
    proposed = interpretations(clean)
    filters = query_shape(conclusion, binder, symbol)
    by_shape = any((conclusion is not None, binder, symbol, theorem is not None))
    native_filter = any((law, needs, direction))
    question_filter = any((question, family, structure, anchors_only))
    possible = {}
    for k, entry in lib.entries.items():
        if (law and k != law or direction and entry["direction"] != direction
                or needs and needs not in entry["requires"]):
            continue
        # Default shape queries describe laws. An exact name or dependency
        # selects its own ordered context, irrespective of the parent law.
        matches_here = []
        for ref in references(entry):
            name = ref["theorem"]
            if theorem is not None and name != theorem:
                continue
            if uses is not None and uses not in edges[name]:
                continue
            if theorem is None and uses is None and ref != entry["law"]:
                continue
            if matches(roots[name], **filters):
                role = next((r for r in ("law", "application", "challenge") if entry[r] == ref), "related")
                matches_here.append(dict(role=role, signature=roots[name]))
        if matches_here:
            possible[k] = matches_here
    advanced = {name: item for name, item in clients.items() if not native_filter and
                (theorem is None or name == theorem) and (uses is None or uses in item["requires"])
                and matches(item["signature"], **filters)}
    advanced_ids = {i for item in advanced.values() for i in item["questions"]}
    hits = {}
    for i, q in rows.items():
        if ((question and question != i) or (anchors_only and i not in anchors)
                or (family and q["family"] != family) or (structure and structure not in q["structures"])
                or (guide and q["guide"] != guide)):
            continue
        if (native_filter or uses is not None or by_shape) and not (possible.keys() & q["links"].keys() or i in advanced_ids):
            continue
        score = 2000 if i in explicit else qs.get(i, 0)
        # A compatible set of operations can surface a question in another field.
        # Exact source queries, controlled aliases and explicit IDs still take priority.
        if score < 1000 and proposed:
            compatible = {label for label, cue in proposed.items()
                          if set(cue["structures"]) <= set(q["structures"])}
            if compatible:
                named = any(label in compatible for label in q["aliases"])
                score = 200 + min(score, 120) + 12 * (i in anchors) + 150 * named
        if raw and not score:
            continue
        if not (raw or question_filter or native_filter or guide or by_shape or uses is not None):
            continue
        hits[i] = score
    if proposed and hits and max(hits.values()) >= 200:
        hits = {k: v for k, v in hits.items() if v >= 200}
    if hits and max(hits.values()) >= 1000:
        hits = {k: v for k, v in hits.items() if v >= 1000}
    # Brief pages advance independently. Rank against all matching questions so
    # changing a byte cap or a page size never changes the remaining candidates.
    page = ordered(hits, None if _all_matches else offset + limit)[offset:]
    cutoff = None if _all_matches else limit
    focused = bool(proposed) and any(hits[i] >= 200 for i in page)
    linked = {k for i in page for k in rows[i]["links"]}
    laws = {}
    for k in possible:
        entry = lib.entries[k]
        if (question_filter or focused and direct.get(k, 0) < 1000) and k not in linked:
            continue
        if guide and guide not in entry["guides"] and k not in linked:
            continue
        score = direct.get(k, 0)
        if k in linked:
            score += 3000
        if score or (not raw and (native_filter or by_shape or guide or uses is not None)):
            laws[k] = score
    # Count reported residual labels only within the same band of structural relevance.
    def rank(k):
        missing = [v for v in lib.entries[k]["requires"] if v not in have]
        return (k not in linked, len(missing) if have else 0, -laws[k], k)

    selected = sorted(laws, key=rank)[:cutoff]
    suggestions = [k for k, row in lib.entries.items() if set(guides).intersection(row["guides"]) and k not in laws]
    candidates = {}
    reverse = {}
    for name, deps in edges.items():
        for target in deps:
            reverse.setdefault(target, []).append(name)
    for k in selected:
        entry = lib.entries[k]
        candidates[k] = dict(entry, signature=shapes[k], unreported=[v for v in entry["requires"] if v not in have],
                             waiting=[i for i, q in rows.items() if k in q["links"]],
                             replay=["proof_library.py", "replay", k, "--signatures"],
                             status="requires-replay-and-application")
        if theorem is not None:
            candidates[k]["matched"] = possible[k][0]
        if uses is not None:
            candidates[k]["consumers"] = possible[k]
        candidates[k]["references"] = {
            name: dict(uses=edges[name], used_by=sorted(reverse.get(name, [])))
            for name in (r["signature"]["name"] for r in possible[k])
        }
    leads = lexical(clean, {n: [n, c["scope"], c["signature"]["conclusion"]] for n, c in advanced.items()})
    # Keep a question's relevance when the planner truncates the client list. A nearby
    # counterexample tests a law and should lead only when the request seeks a failure.
    intent = re.sub(r"\b(?:non[ ‐‑–-]|(?:no|without) (?:a |any )?)negative\b", "nonnegative", clean)
    seek_challenge = bool(CHALLENGE.search(intent))
    roles = ["law", "application", "challenge", "support"]
    scored = {}
    for name, item in advanced.items():
        near = set(item["questions"]).intersection(page)
        if not near and (question_filter or guide or (focused and leads.get(name, 0) < 1000)):
            continue
        if item["role"] == "support" and not (by_shape or uses or name in leads):
            continue
        score = leads.get(name, 0)
        if near or score or (not raw and (by_shape or uses is not None)):
            relevance = max((hits[i] for i in near), default=-1)
            role = item["role"]
            named = name.casefold() == raw.casefold()
            mismatch = bool(near) and (role == "challenge") != seek_challenge
            # An exact question already fixes the subject. Rank its law before an
            # application whose wording happens to repeat more of the question.
            detail = 0 if relevance == 1000 and not seek_challenge else score
            scored[name] = (not named, -relevance, mismatch, -detail, roles.index(role), name)
    chosen = sorted(scored, key=scored.get)[:cutoff]
    questions = {i: dict(rows[i], domain=DOMAINS[i[0]], anchor=i in anchors,
                          reference=key([data["source"], i, rows[i]])) for i in page}
    seen = sorted({tag for i in page for tag in rows[i]["structures"]})
    return dict(source=data["source"], request=query.strip(), status="open", scope=SCOPE,
                interpretations=proposed, question_count=len(hits), question_order=page, questions=questions,
                structures={k: structures[k] for k in seen}, law_count=len(laws), law_order=selected,
                laws=candidates, via_guides=sorted(suggestions)[:limit], reported=list(have),
                client_count=len(scored), client_order=chosen, clients={k: advanced[k] for k in chosen})


def for_plan(task, plan):
    """An absent optional reader cannot change a required guide, fact or gate argument."""
    try:
        lib = Library()
        guides = plan["required"] + [v["skill"] for v in plan["inspect"]]
        result = explore(lib, query=task, guides=guides, limit=3)
        lib.recheck()
        return dict(result, provider=lib.release)
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        return dict(status="unavailable", reason=str(exc), scope=SCOPE)

"""Opt in to a signed, one-hop public evidence transfer between two private controllers on one host."""

import base64
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ATTEST = HERE.parents[1] / "compose-guarantees/scripts/attest.py"
K = run_path(str(HERE / "knowledge.py"))
C, S = K["C"], K["S"]
need, fields, short, key, digest, sha = (S[n] for n in ("need", "fields", "short", "key", "digest", "sha"))
MAX_BYTES = 1024 * 1024
MAX_IMPORTS = 32
# The pilot supports small data-only independent tasks. A license code alone grants no permission.
LICENSES = ("CC0-1.0", "CC-BY-4.0", "MIT", "BSD-3-Clause", "Apache-2.0")
METHODS = ("strict-boundary", "science", "instances", "system")


def checker():
    return S["identity"]("exchange", [sha(S["read"](p)) for p in (Path(__file__), ATTEST)])


def validate(permit):
    fields(permit, "type source sender sender_policy recipient receiver receiver_policy issuer issuer_key_sha256 "
           "classification retention license attribution domain consent_sha256 target purpose evidence goal claim route "
           "route_sha256 method files bytes expires request", "permit")
    need(permit["type"] == "nyestack-public-consent-v1" and permit["classification"] == "public",
         "classification", "retain private, sensitive and unclassified inputs in the source environment")
    need(permit["retention"] == "permanent-public-history", "retention",
         "require permission to retain the approved public bytes and logs after use rights end")
    need(permit["license"] in LICENSES, "license", "verify redistribution and the precise approved license")
    need(permit["method"] in METHODS, "method", "use one supported deterministic data-only route")
    for name in ("source", "recipient", "goal", "issuer", "purpose", "route", "request", "target"):
        key(permit[name], name)
    for name in ("claim", "evidence", "issuer_key_sha256", "consent_sha256", "route_sha256", "sender",
                 "sender_policy", "receiver", "receiver_policy"):
        digest(permit[name], name)
    short(permit["domain"], "domain")
    short(permit["attribution"], "attribution")
    need(permit["source"] != permit["recipient"] and permit["sender"] != permit["receiver"], "project",
         "choose distinct sender and recipient projects")
    need(S["integer"](permit["expires"], "expires") > K["now"](), "consent", "renew expired approval")
    need(S["integer"](permit["bytes"], "bytes") <= MAX_BYTES and type(permit["files"]) is dict
         and 1 <= len(permit["files"]) <= 8, "capacity", "limit each approved transfer to 8 objects and 1 MiB")
    for name, value in permit["files"].items():
        digest(value, key(name))


def authorized(log, permit, signature, receiving):
    """Check the exact, independently approved audience and current key before consulting a sender."""
    validate(permit)
    side = "receiver" if receiving else "sender"
    project = "recipient" if receiving else "source"
    need((permit[project], permit[side], permit[side + "_policy"]) ==
         (log.policy["project"], log.authority, log.policy_id), side,
         "match the enrolled project, live authority and exact policy")
    issuer = permit["issuer"]
    public = log.policy["reviewers"].get(issuer)
    need(public and sha(base64.b64decode(public, validate=True)) == permit["issuer_key_sha256"] and
         "issuer:" + issuer not in log.revoked, issuer, "obtain current independent consent from a trusted issuer")
    route = log.policy["goals"].get(permit["goal"])
    need(route and C["claim_id"](route["claim"]) == permit["claim"]
         and route["claim"]["discipline"] == permit["domain"]
         and permit["purpose"] in C["TYPES"][route["claim"]["kind"]], "scope",
         "approve the same claim, domain and permitted use in both policies")
    rule = route["routes"].get(permit["route"])
    need(rule and not rule["needs"] and rule["method"] == permit["method"]
         and C["route_id"](rule, log.policy) == permit["route_sha256"], "route",
         "use matching deterministic routes with no undeclared or transitive data")
    run_path(str(ATTEST))["verify_signature"]({"require": need}, issuer, public, signature, S["encode"](permit) + b"\n")


def consent(path, permit):
    need(sha(S["read"](path)) == permit["consent_sha256"], "consent",
         "renew the source owner's signed approval after any change to the permission terms")


def check_source(log, permit):
    need(not log.imports, "source", "keep receivers separate from exporters. No forwarding is authorized")
    ref = permit["evidence"]
    row = log.evidence.get(ref)
    need(row and all(row[k] == permit[k] for k in ("goal", "claim", "method", "route", "route_sha256", "files"))
         and not row["using"] and row["issuer"] == "controller", "sender", "resolve exactly the approved direct evidence")
    state = K["State"](log)
    need(ref in state.eligible(permit["goal"]), "sender", "reopen the withdrawn or stale support")
    return state


def imported(log, origin, row=None):
    """Re-read the sender's unretired grant on admission, discovery, replay and inside the final write."""
    fields(origin, "path permit signature checker epoch", "import")
    p = origin["permit"]
    need(origin["checker"] == checker() and origin["epoch"] == log.epoch, "import",
         "reapprove the receiver and replay after a checker or trust change")
    authorized(log, p, origin["signature"], True)
    source = K["Ledger"](S["private"](origin["path"]))
    grant = S["identity"]("permission", p)
    need(grant in source.offers and grant not in source.closed, "permission", "obtain an active source grant")
    consent(source.offers[grant]["terms"], p)
    authorized(source, p, source.offers[grant]["signature"], False)
    state = check_source(source, p)
    if row is not None:
        need(row["policy"] == log.policy_id and not row["using"] and
             all(row[k] == p[k] for k in ("goal", "claim", "method", "route", "route_sha256", "files")),
             "import", "recover the original scoped transfer")
    return state


def purpose(row, use, target):
    if "origin" in row:
        permit = row["origin"]["permit"]
        need((use, target) == (permit["purpose"], permit["target"]), "consent",
             "use only the signed recipient, purpose and destination")


def propose(a, log):
    need(not log.imports, "source", "do not export from a receiving store")
    state = K["State"](log)
    ref = digest(a.evidence)
    source = state.describe(ref)
    issuer = key(a.issuer)
    public = log.policy["reviewers"].get(issuer)
    need(public, issuer, "enroll an independent consent issuer for this domain")
    row = log.evidence[ref]
    p = {"type": "nyestack-public-consent-v1", "source": log.policy["project"],
         "sender": log.authority, "sender_policy": log.policy_id,
         "recipient": a.recipient, "receiver": a.receiver, "receiver_policy": a.receiver_policy,
         "issuer": issuer, "issuer_key_sha256": sha(base64.b64decode(public, validate=True)),
         "domain": source["spec"]["discipline"], "consent_sha256": digest(a.consent_sha256),
         "request": a.request, "classification": a.classification, "retention": a.retention, "license": a.license,
         "attribution": a.attribution, "purpose": a.purpose, "target": a.target, "expires": a.expires,
         "bytes": sum(len(S["resolve"](log.objects, h)) for h in row["files"].values()), "evidence": ref,
         **{k: row[k] for k in ("goal", "claim", "method", "route", "route_sha256", "files")}}
    validate(p)
    need(p["purpose"] in C["TYPES"][source["spec"]["kind"]], "purpose", "choose an authorized use")
    check_source(log, p).replay(ref)
    return p


def act(a, log):
    need(log.token == digest(a.expect), "tip", "reconcile the current history and policy before transfer")
    if a.action == "propose":
        return propose(a, log)
    if a.action == "cancel":
        grant = digest(a.permission)
        need(grant in log.offers and grant not in log.closed, "permission", "identify the current grant")
        log.append("cancel", {"permission": grant, "reason": short(a.reason, "reason"), "time": K["now"]()})
        return {"revoked": grant, "token": log.token}
    p = K["pinned"](a.permit, a.expect_permit)
    sig = S["read"](a.signature, 2048).decode("ascii")
    authorized(log, p, sig, a.action == "receive")
    permission = S["identity"]("permission", p)
    if a.action == "offer":
        terms = a.terms.absolute()
        consent(terms, p)
        check_source(log, p).replay(p["evidence"])
        need(permission not in log.offers, "request", "use a new consent request after revocation")

        def approved():
            authorized(log, p, sig, False)
            consent(terms, p)

        log.append("offer", {"permit": p, "signature": sig, "terms": str(terms)}, approved)
        return {"token": log.token, "permission": permission, "authority": "named recipient only"}
    need(not log.offers and len(log.imports) < MAX_IMPORTS and permission not in log.imports, "capacity",
         "use a receiving ledger with fewer than 32 transfers and a fresh permission")
    origin = {"permit": p, "signature": sig, "path": str(a.source.resolve(strict=True)),
              "checker": checker(), "epoch": log.epoch}
    provider = imported(log, origin)
    files = provider.replay(p["evidence"])["files"]
    need(sum(map(len, files.values())) == p["bytes"], "capacity", "match the approved byte budget")
    # Recompute with receiver code against the receiver's policy, without inheriting any source verdict.
    result = K["State"](log, {"exchange": True}).admit(p["goal"], p["route"], a.task, a.run, files, {}, origin)
    return {"evidence": result["evidence"], "permission": permission, "purpose": p["purpose"], "target": p["target"],
            "token": log.token, "authority": "supervised local use only. No publication, derivation or forwarding"}


def main():
    parser = K["PARSER"](description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("propose", "offer", "receive", "cancel"):
        p = commands.add_parser(action, allow_abbrev=False)
        p.add_argument("--store", type=Path, required=True)
        p.add_argument("--expect", required=True)
        if action == "propose":
            for k in ("evidence", "recipient", "receiver", "receiver-policy", "issuer", "consent-sha256", "target",
                      "purpose", "license", "attribution", "request", "classification", "retention"):
                p.add_argument("--" + k, required=True)
            p.add_argument("--expires", type=int, required=True)
        if action in ("offer", "receive"):
            p.add_argument("--permit", type=Path, required=True)
            p.add_argument("--expect-permit", required=True)
            p.add_argument("--signature", type=Path, required=True)
        if action == "offer":
            p.add_argument("--terms", type=Path, required=True)
        if action == "receive":
            p.add_argument("--source", type=Path, required=True)
            p.add_argument("--task", required=True)
            p.add_argument("--run", required=True)
        if action == "cancel":
            p.add_argument("--permission", required=True)
            p.add_argument("--reason", required=True)
    args = parser.parse_args()
    try:
        result = act(args, K["Ledger"](args.store))
        sys.stdout.buffer.write(S["encode"](result) + b"\n")
    except (OSError, TypeError, ValueError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"NYE-SHARE-01 {exc}. Hold the transfer and recheck consent and both live controllers.\n")


if __name__ == "__main__":
    main()

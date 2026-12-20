# Editorial standard for a Lean result

A short note needs a self-contained mathematical contribution. Ask what a specialist could conclude tomorrow that the best prior theorem did not already let them conclude yesterday. Keep the proof, originality and consequence decisions independent. Stop early on a decisive failure.

## Try to defeat the nomination

**Proof and ownership.** Use `formalize-mathematics`, `audit-proof-dependencies` and `verify-theorem-correspondence`. Start from an independently stated target. Trace the earliest proof-bearing project revision, contributors and imported results. Distinguish the team's argument from a port, imported proof or existing pen-and-paper discovery. Match the exact declaration, elaborated type, definitions, universes, instances, quantifier order and constants. Look inside bundled hypotheses for the conclusion, contradictions or empty domains. Check pinned Lean, dependencies, library locks, a clean replay receipt, allowed axioms, joint import and typed consumer. Block placeholders, unapproved trust, stale or partial replay and material translation gaps. Record a valid instance and an actual failing strengthening. A proof of a reduction may be significant in its own right. Judge that reduction without counting an unproved endpoint.

**Priority.** Have a fresh reader use `resolve-problem-status` and `map-prior-art`. Check the original question, strongest current results, public preprints, formal libraries, recent proceedings and corrections. Search by aliases, mechanism, dual statement, obstruction and consequences. Follow citations both ways. Search public terminology only. Keep private claims out of search queries. Preserve sources, versions, dates, queries, exact pages or theorem numbers and access limits. Compare both directions in common notation, including scope, hypotheses, constants and parameter costs. Try ordinary specializations and combinations. Exhibit the regime separating the results or state the missing implication precisely. A search miss alone is inadequate. A prior proof, independent parallel solution or unresolved credible announcement blocks a sole-priority nomination. Recheck through the review cutoff and again before submission. Attribute earlier work accurately even when a distinct extension survives.

**Reach.** Ask a third reader to defend the strongest case for *not* writing the paper. Find independent evidence that a named problem matters outside this project, such as a published open question, a repeatedly binding obstruction or a limitation affecting a general family. Write the old conclusion and the new conclusion for the same setting. Supply the actual chain from the theorem to that change. Verify each bridge at its claimed strength, including side conditions, nonempty parameter ranges and the cost of any reduction. A separate formal consequence needs its own replay. Mark a paper deduction as such and check it independently. Drop forecasts from the case for selection. If existing results, a routine reformulation or a weaker lemma already yield that change, find a different real consequence or decline.

| Borderline case | Decision |
|---|---|
| First Lean proof of an important known theorem | Retain as a formalization. The mathematical priority test fails. |
| New sharp example within a bespoke family, with no change to an external problem | Defer for reach. Identify the downstream implication that would change the verdict. |
| New bound crosses a threshold used by an established general reduction | Check the reduction at the actual parameters. Nominate only if the previous bound could not cross it and all reviews survive. |
| Counterexample refutes a widely used general claim | Check admissibility under the original conventions and document exactly which conclusions fail. A negative theorem can qualify. |
| Several independent lemmas appear to close a major open question | Require their checked composition at the original target. A missing interface is a blocker. |

## Private case, version 1

Use a separate private directory for each claim version. Freeze the actual replay report, source comparison and consequence derivation as three regular files named `proof.evidence`, `priority.evidence` and `impact.evidence`. Include exact input and receipt hashes. The checker rehashes these files on each use. It does not follow their references. Freeze four UTF-8 JSON objects with exactly the fields below. Values are nonempty strings except for `open`, a list of unresolved objections. Put full observations and artifacts in the originating project. Refer to their exact versions, locations and hashes in the corresponding fields. Never copy this directory into a manuscript archive.

- `claim.json` holds `snapshot`, `id` and `revision` from the scan (the snapshot is at the top level), `proposer`, `declaration` with namespace, `statement` with quantifiers, `limits`, `origin` with the source revision and attribution evidence, and `established` as the documented proof date in YYYY-MM-DD. Use a contribution, claim, local theorem, audited target or proof record. Identify the exact child of a batch in the declaration and origin.
- Each reviewer supplies `claim_sha256` of the raw claim file, `support_sha256` of their evidence file, `reviewer`, `finding`, `objection` with the strongest adverse case, `resolution` with the decisive test, and `open`. Use distinct accountable reviewers outside the proposing team where available. Keep a missing independent review open. Preserve unfavorable reviews and their evidence. Never assign a favorable value just to satisfy the tool.
- `proof.json` adds `toolchain`, `axioms`, `replay`, `typed_application` and `separating_case`. Only a successful exact review warrants `replayed-exact`.
- `priority.json` adds `cutoff` (YYYY-MM-DD), `search_log`, `nearest_source`, `reduction_attempt`, `residual` and `provenance`. Reserve `new-mathematics` for original mathematics surviving the documented search, with no material unresolved lead.
- `impact.json` adds `external_problem`, `source`, `before`, `after`, `bridge` and `removal_test`. Reserve `broad-consequence` for the demonstrated change above.

```sh
python3 -IB "$tools/screen.py" "$atlas/catalog.json" "$case_dir" --as-of "$cutoff"
```

Exit 2 holds the nomination. Retain the objection and obtain a new review for the affected scope. A zero exit identifies a structurally complete case for editorial judgment. Check live project bytes, links, dates, independence and judgments separately. The checker cannot authenticate reviewers, read the literature or establish truth. Record the accepted `review_sha256` outside the case and repeat with `--expect "$review_sha256"` before drafting. A changed snapshot requires rebinding to the current record and fresh review of affected inputs. Keep the old decision and dissent.

For a durable handoff follow [output binding and replay](../../engineering-mode/references/knowledge.md#bind-an-output-to-a-consumer) for the private decision and its supporting evidence. Bind the purpose to this manuscript and version. A review supports a judgment only. Keep verified premises separate.

---
name: write-lean-notes
description: Turn a selected Lean theorem and its demonstrated consequence into a brief arXiv-style mathematical note and a standalone Overleaf LaTeX source. Use select-atlas-results to choose the topic and prepare-research-submissions for venue checks.
---

# Write a short mathematical note

Start with a single sentence giving the new theorem, its essential hypothesis and what it changes. If that sentence needs an unproved bridge, stop and return the gap. The paper should work for someone who has never opened Lean.

## Before writing

For an Atlas paper require a nomination under [select-atlas-results](../select-atlas-results/SKILL.md), including independent proof, priority and reach reviews of the same claim. Follow the [standing research rule](../engineering-mode/references/knowledge.md#connect-formal-work-to-the-private-research-atlas). Reopen the original declaration, receipts and primary citations. Check the accepted private case with [screen.py](../select-atlas-results/scripts/screen.py) and its recorded digest. A complete form cannot settle the editorial decision. If the reviews fail, return the smallest missing check and **do not start a breakthrough manuscript**. Ordinary exposition, a requested template or formatting a supplied paper does not imply a nomination.

Use `write-research-papers` for the argument. Read the author's closest available finished mathematical note and any supplied template. Prefer explicit preferences and the closest genre. Never copy a byline, contact details, acknowledgments or authorship assertions from a sample. Keep required credits. Flag any required disclosure or restriction privately before submission.

## Write for the reader who knows the prior result

- **Title and abstract.** Name the mathematical object and the conclusion. Use one unindented paragraph, usually four to six sentences. Start with the question or a sharp obstruction. Write “We prove” followed by the actual statement in readable form, including its scope. Identify the decisive idea and finish with the concrete implication. Drop announcements of importance, process history and unsupported priority language.
- **Introduction.** Begin where the strongest earlier argument stops. Cite the precise version and location. Use the same symbols to show the difference, ideally in one displayed comparison or a separating case. State the main result early. Omit a generic survey and organizational roadmap.
- **Statement and proof.** Define only what the proof uses. Preserve the exact binder order, uniformity, constants, domains and exceptional cases. Give the shortest complete human argument. Explain the key move before technical details. Combine routine lemmas, cite outside inputs precisely and show where each substantive assumption enters. A declaration name or a successful build cannot replace an argument.
- **Consequence.** Resolve the motivating question, derive the corollary or exhibit the obstruction. Check the bridge explicitly and state the sharpest remaining limitation. End there. Separate proved consequences from interpretations or possible applications.
- **Formal verification.** Give the checked scope, material assumptions, toolchain and relevant exclusions in a short paragraph. Distinguish a paper-only deduction. Include a stable public proof reference and replay instruction only when authorized and verified. Keep private paths, unpublished project identifiers, reviewer notes and internal workflows out of the source, comments and metadata.

Aim for one main theorem and one consequential application. Shorten by removing setup or redundant claims before compressing a necessary proof. A complete proof takes precedence over a page target.

## Set and check the note

Copy [the standalone source](assets/main.tex.txt) to `main.tex`. Replace every slot and remove the slot command. Default to 11 pt article, one-inch margins, Latin Modern, microtype, AMS environments, restrained links, a centered title, an abstract page with keywords at its foot, and fresh pages for introduction, references and any appendix. For a very short continuous note, follow a matching author sample. Prefer inline references with verified bibliographic details. Add an approved author line and optional monospaced contact only when supplied for this paper. Keep the draft unattributed otherwise.

Use `audit-paper-claims` to map the title, abstract, theorem, proof steps, cited comparisons and consequences to exact evidence in a **private** sidecar. Have a fresh reader use `challenge-research` to try to find a stronger reading, earlier proof or missing implication. Resolve material objections before packaging. Reopen the reviews after changes to the claim, proof, evidence or priority cutoff.

Review the whole TeX file before compiling. In an isolated clean directory containing only trusted source run twice, then inspect the final log and every page. Check undefined references and citations, missing glyphs, layout overflow, broken links, hidden text and PDF metadata. Match the prose and equations back to the reviewed claim.

```sh
pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode main.tex
pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode main.tex
```

For a selected Atlas result, keep `manuscript.json` in the private case directory. Include `source_sha256` of the final TeX bytes, the accepted `review_sha256` and a `claims` object. Map at least `title`, `abstract`, `theorem`, `proof`, `comparison` and `consequence` to objects with an exact TeX `excerpt` and `support` identifying the relevant receipt, argument or reference and location. Include other material claims. Review this mapping against the rendered paper and underlying evidence. Pin its raw SHA-256 outside the case. This keeps the accepted source and nomination together. Recheck with the current review cutoff.

```sh
skills="$HOME/.agents/skills"
python3 -IB "$skills/write-lean-notes/scripts/bundle.py" \
  "$atlas/catalog.json" "$case_dir" main.tex "$private/note.zip" \
  --as-of "$cutoff" --map-sha256 "$map_sha256"
```

The [local packager](scripts/bundle.py) checks the case and packages only the reviewed bytes as top-level `main.tex`. It catches some ordinary mistakes. It cannot parse arbitrary TeX, detect all private information or authorize disclosure. Rebuild from the opened ZIP in a fresh directory. For a multi-file exception use a separately reviewed explicit inventory under `prepare-research-submissions`. Never archive a working directory.

Deliver the source ZIP and PDF separately, plus a private claim map, source versions, checks and unresolved decisions. Follow the [output binding procedure](../engineering-mode/references/knowledge.md#bind-an-output-to-a-consumer) for any durable handoff. For submission preparation use `prepare-research-submissions` and recheck [arXiv's TeX rules](https://info.arxiv.org/help/submit_tex.html) and [Overleaf's compatibility guidance](https://docs.overleaf.com/troubleshooting-and-support/checklist-for-arxiv-submissions). A local build does not establish either service's result. Stop before sharing, uploading, licensing, personal attestations or submission. Those are separate author decisions.

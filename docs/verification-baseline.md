# Reproduce the verification baseline

The first inventory covers tree `1fd96e368240ceeddf68059afbc0df6525f89b55`. The [path manifest](../tests/baselines/948c475.json) pins 842 Git blobs by SHA-256, including the guarantees, controls, verifier sources, instructions, release workflows and every skill resource. The [formal map](../tests/baselines/948c475-formal.json) ties 23 Lean inputs, three models and four configurations to the original harnesses. These files describe a historical release. A new release must derive its own obligations.

Run from a checkout with the pinned Git object available.

```sh
scripts=skills/engineering-mode/scripts
python3 -IB "$scripts/inventory.py" --revision 948c4758650c6e1efccc433ae0475fa0fcc1322f \
  --compare tests/baselines/948c475.json --details
python3 -IB tests/test_verification_baseline.py
python3 -IB "$scripts/inventory.py" --installed "$HOME/.agents/skills" --personal --codex-only --tool git
python3 -IB "$scripts/inventory.py" --installed "$HOME/.claude/skills" --personal --tool git
python3 -IB "$scripts/inventory.py" --project .
```

Inventory reads Git objects at HEAD by default. An empty delta covers that snapshot and the selected managed files only. A nonempty delta returns 1. Save and reconcile local changes before refreshing. The instruction check uses the template shipped with the running script. Personal and project overrides, actual client discovery, tool versions and destination enforcement need separate checks. A program's presence on PATH says nothing about the claims it verified.

## Controls retained across migrations

| Observation at the original revision | Permitted interpretation |
| --- | --- |
| A sibling containing `theorem witness : False := by decide` selected the formal job. Its original harness list still passed. Direct Lean rejected it and accepted the true variant. | Scheduling a job leaves individual coverage open. |
| Independent 40 ms and 20 ms observations each fit their own limits. A 40 ms observation exceeded the worker limit. | Dependency ordering alone supplies no common measurement. |
| A substituted unsatisfiable formula passed in a conjunction. The original pin rejected the change. | Both conjunctions are local facts with distinct subjects. |
| A collapsed partition passed six local checks and failed both requested transfers. | Local results survive loss of a transfer. |
| A missing Ramsey evidence digest changed a task ticket. | The ticket authorizes planning only. |
| Diagnostic processing succeeded with aggregate loss 19/20, group B worse by 1/10 and incomplete coverage. | A missed criterion is a useful negative observation. |

The sibling result came from a local synthetic merge with the original workflow command block, Lean 4.29.1 and TLC 1.7.4. It makes no assertion about submission of that change to the original hosted repository.

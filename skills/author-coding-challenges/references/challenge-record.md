# Private challenge record

Keep this record beside the private evidence. Use the destination's own form for delivery. A path to a transcript or command output is sufficient when it identifies the exact run. Omit credentials.

| Field | Record |
|---|---|
| Assignment | Allowed source and assistance, target model, grading contract, budget, required uploads, publication restrictions |
| Starting environment | Repository or starter identity, license, immutable revision, dependency locks, runtime, setup and reset commands |
| Task version | Exact solver-visible prompt, digest or version, intended files, verifier version, grading weights if applicable |
| Baseline | Commands, selected cases, counts including skips/errors, observed starting behavior |
| Requirements | For each scored criterion, cite the prompt or existing contract and name the public observation and acceptable variations |
| Attempts | One row per run with version, model/harness, settings if available, final artifact, status and replay evidence |
| Grader controls | Control identity, expected criterion result, actual result, evidence location and unresolved discrepancy |
| Delivery | Archive or patch digest, fresh reconstruction result, missing claims, decision, submission receipt if actually received |

## Example of a grading decision

A fictional export tool promises to retain all rows and their field values. Output order is unspecified. A proposed verifier compares the entire CSV byte for byte. A valid exporter that reverses the row order fails, and inspection shows both files contain the same records. Revise the verifier. Parsing the CSV and comparing **counts of each record** accepts both orders and still catches loss of duplicate rows. Set equality alone would accept an exporter that drops a duplicate.

Use an input containing two identical rows and one distinct row. Preserve three observations with the frozen grader: the reordered valid export passes, the export missing a duplicate fails the row-multiplicity criterion, and a malformed file is diagnosed separately. If the target agent's original export was correct, update its verdict even when the assignment sought a model failure. A later prompt that requires stable ordering is a new task version.

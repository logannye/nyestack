# Transfer trial

Freeze the shared Lean library and its public controls before choosing a receiving family. The input list consists of all Lean sources in this directory except FreshConsumer.lean, ordered by filename. For each file concatenate the UTF-8 filename, one zero byte and the 32 raw bytes of its SHA-256 digest. Interpret the SHA-256 of the concatenation as a big-endian unsigned integer. Its remainder modulo six selects a zero-based row.

| Row | Receiving family |
|---|---|
| 0 | analyze-interaction-networks |
| 1 | analyze-strategic-interactions |
| 2 | derive-graph-decompositions |
| 3 | identify-system-dynamics |
| 4 | model-agent-interactions |
| 5 | verify-conservative-discretizations |

The receiving examples must specify a new domain, fix the question independently of the proposed answer, use a shared declaration at that type, and retain a near miss. Keep the original selection on any later repair. Record both versions and rerun the consumer. A failure is a result.

This is a holdout from implementation of the shared library. The family names and earlier skill audits are known. This trial cannot estimate an agent's generalization or discovery rate.

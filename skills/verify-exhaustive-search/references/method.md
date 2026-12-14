# Partition and recount a finite Boolean search

Use the [Boolean problem format](../../solve-constraints/references/method.md) with 0–18 variables and at most 16,384 literals total. The claim can also be a nonnegative integer through 2ⁿ for exactly that many satisfying assignments. There are no additional free parameters or omitted variables.

The evidence object contains only `shards`, a list of at most 4096 objects with exactly two fields.

- `prefix` is a string of 0 to n binary digits fixing consecutive variables starting at variable 1. Use `""` for the entire cube.
- `count` is the reported number of satisfying assignments in this shard, from zero through its size. Count every assignment, including variations of unconstrained variables.

Read variable 1 as the most significant bit. A prefix of length k and binary value p fixes the half-open integer interval from p·2ⁿ⁻ᵏ to (p+1)·2ⁿ⁻ᵏ. Sorting by start must give contiguous intervals from zero through the exclusive endpoint 2ⁿ. This proves both coverage and disjointness. For the [triangle](../examples/problem.json), one valid alternative is `{"shards":[{"prefix":"","count":0}]}`. A zero-variable problem has one empty assignment.

For each variable, the checker builds a bit vector of its values over the ordered domain. A positive literal alternates runs of zeros and ones starting with zeros, a negative literal starts with ones. Each run has length 2ⁿ⁻ʲ for variable j. Bitwise OR computes the truth vector of each clause and AND computes the conjunction. The number of set bits in a shard is its exact model count. The lowest set bit supplies a witness when one exists. This evaluation is independent of the resolution checker and trusts the same Boolean encoding.

A full replay against a false aggregate claim returns `refuted`. If the aggregate holds, every shard count must also match for `verified`. A gap, overlap or unsupported local total leaves verification `unresolved`. Malformed inputs fail validation. The bit vectors use space proportional to n·2ⁿ bits plus input and partition storage. Each literal operation and each shard comparison touches at most 2ⁿ bits. This explicit replay certifies a finite result. It cannot authenticate which workers ran or establish an unbounded theorem.

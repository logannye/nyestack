# Sign conventions and finite checks

## Specify an operator

Run `python3 -IB scripts/fermions.py examples/example.json` from the skill directory or replace the file with `-` for standard input. Use one UTF-8 JSON object of at most 65,536 bytes with unique keys and only the fields below.

| Field | Meaning |
|---|---|
| `modes` | An integer from 1 through 8. Modes run from 0 through `modes - 1`. |
| `terms` | A sum of 0 through 32 terms. An empty sum is zero. |
| `particles` | Optional integer from 0 through `modes` selecting input states of this particle number. Omit for all inputs. |
| `compare` | Optional second sum in the same format. Tests equality on the selected inputs. |

Each term requires both fields.

* `coefficient` is a real integer or a string encoding an integer or fraction like `"-2/3"`. Allow up to nine ASCII digits in each part and an optional minus on the numerator. A denominator starts with 1 through 9.
* `word` lists 0 through 32 operator strings in written order. Use `"+j"` for creation and `"-j"` for annihilation with one digit in place of `j`. The empty word represents the identity. Repeated terms add.

The checker assumes independent spinless modes, the empty vacuum, unit positive particle count per occupied mode and no implicit boundary factors. Supply any real hopping sign explicitly. Electric charge, spin, gauge constraints and complex phases need separate conventions. Keep spin orbitals distinct if assigning them to separate mode indices.

## Check the anticommutator

For one mode, `c c† + c† c` must equal the identity. Run the comparison on both occupations.

```sh
python3 -IB scripts/fermions.py - <<'JSON'
{
  "modes": 1,
  "terms": [
    {"coefficient": 1, "word": ["-0", "+0"]},
    {"coefficient": 1, "word": ["+0", "-0"]}
  ],
  "compare": [{"coefficient": 1, "word": []}]
}
JSON
```

Expect `result.equal_on_sector` to be true. Changing the second coefficient to −1 gives a witness at source and target 1 with left amplitude −1 and right amplitude 1. Setting `particles` to 0 hides that counterexample.

## Read the result

A completed calculation exits 0 even for a failed identity. The report records `scope` as `finite-spinless-fock`, the mode count, the requested particle count (null for all inputs), `input_sha256` of the original bytes and a `result` object.

* `sector` lists input masks in ascending order. In `action`, each `[target, source, amplitude]` is a nonzero entry sorted by source then target. Amplitudes are reduced rational strings. Missing entries in selected columns are zero.
* `leakage` lists entries whose targets leave the sector. `preserves_sector` is true exactly when this list is empty. It is always true for the full space. `conserves_number` checks **all** sectors. Its first violation appears in `number_witness`.
* `hermitian` compares the full operator with its adjoint. `hermitian_witness` gives the first unequal entry with `source`, `target`, `left` and `right` for the operator and its adjoint. For `compare`, `equal_on_sector` and `comparison_witness` use the two sums and the selected columns, including outgoing transitions. Witnesses are null on success.
* To build a sector matrix, use each mask's position in `sector` as an index. Place target on the row and source on the column. For the [example](../examples/example.json), the sector is `[3,5,6]` and only the two opposite corners are nonzero. If there is leakage, discarding those entries computes a compression. If the operator is Hermitian and preserves the sector, transposing the zero outgoing block shows there is also no incoming coupling.

An invalid request exits 2 with a diagnostic on stderr. Correct the named field and rerun. For example, write `"1/2"` in place of `0.5`. Booleans, null, floating point and nonfinite values are invalid. For an out-of-range mode check the indexing convention before changing the dimension. A smaller system changes the claim.

## Why the calculation works

For each mask, bit `j` encodes the occupation of mode `j`. Its orthonormal basis ket is the product of occupied creation operators in increasing index order from left to right acting on the vacuum. This is the usual [canonical anticommutation algebra](https://quantumai.google/openfermion/tutorials/intro_to_openfermion). Each creation or annihilation must pass the lower occupied modes to reach its place, picking up one minus sign per exchange. This parity factor also appears in the [Jordan–Wigner representation](https://tenpy.readthedocs.io/en/latest/intro/JordanWigner.html).

Twice creating the same mode yields zero. Annihilating a missing mode reaches the vacuum and gives zero. For an occupied mode, the relation `c c† = I − c† c` removes that creation because the second term annihilates the remaining ket. Thus each allowed factor flips exactly its bit. For a relabeling, multiply the relabeled ket by the sign of the permutation needed to sort its occupied indices. Exchanging two occupied labels reverses the sign even when the mask stays fixed.

In `matrix`, before each factor the current mask and signed coefficient represent the action of the processed suffix. The parity rule preserves this invariant. A forbidden factor ends the term, and an empty suffix starts from the input ket. Summing completed terms yields each column by linearity. Since the selected basis spans the input sector, two actions agree there exactly when every corresponding column agrees. Real rational coefficients make the adjoint an exact transpose.

For instance, `c₀† c₁` sends mask 2 to mask 1 through the vacuum. With P the one-particle projection, both `P c₀† P` and `P c₁ P` vanish. Their product loses the entire hop. Likewise `c₀` preserves the vacuum sector while coupling into it from mask 1. Invariance alone can leave an incoming coupling for a non-Hermitian operator.

## Bounds and evidence

With D = 2^m masks, T terms per sum and L factors per term, the two sums take at most 2DTL factor visits. Each term contributes at most one output per column. Sparse accumulation uses at most DT entries per sum, with expected constant dictionary access and O(DT log(2 + DT)) comparisons for sorting. This avoids dense matrix products. The action and leakage each contain at most 8,192 entries. A denominator divides the product of at most 32 denominators, below 10^288. The absolute value is below 32 × 10^9, so even the scaled numerator needs at most 299 digits. Python integers and fractions keep these operations exact.

The repository tests compare the CLI to dense tensor products, exercise all unordered pairs of three-mode ladder operators and check the two signs of the hop. From the repository root run `python3 -B -m unittest discover -s tests -p test_fermions.py`. These are finite checks of the implementation. Applying them to a physical model still requires an independent check of the submitted terms, mode order and sector.

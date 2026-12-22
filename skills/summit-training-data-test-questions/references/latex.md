# Paste-ready LaTeX

Use the agreed scientific expression as the source of truth. For transcription preserve the supplied equation. Return the requested field inside a plain text or Markdown code fence when the user needs literal backslashes. The fence is a delivery wrapper; copy only its contents into the field. Use the same spelling of a quantity in the stem, answer, solution, and rubric. Preserve significant trailing zeros, atom positions, label order, denominators and units.

| Author's notation | Raw contents of the field |
|---|---|
| oxygen-18, as an isotope symbol | `${}^{18}\mathrm{O}$` |
| water carrying oxygen-18 | `$\mathrm{H}_2{}^{18}\mathrm{O}$` |
| carbon 1 double-prime | `$\mathrm{C}1^{\prime\prime}$` |
| ribose position 2 prime | `$2^{\prime}$` |
| oxidized NAD | `$\mathrm{NAD}^{+}$` |
| ratio 3 to 2 | `$3{:}2$` |
| fraction a over b | `$\frac{a}{b}$` |
| concentration, 4.0 micromoles per litre | `$4.0\,\mu\mathrm{mol}\,\mathrm{L}^{-1}$` |

Use single dollar signs around each inline math span in this house style. Group compound subscripts and superscripts with braces. Keep variables italic and use upright lettering for chemical symbols and units. Do not silently simplify fractions, change signs, convert units, or change significant figures. If the author wrote an ambiguous notation such as C1 with two marks of uncertain meaning, request that positional detail rather than inferring it.

### Form fields and JSON

In plain text, the fraction command begins with one backslash. Inside a JSON string it needs two. Let a JSON serializer generate the escaping, then parse the result and compare the decoded field with the raw text. Double escaping displayed as literal backslashes and underescaping that turns a command prefix into a control character can both corrupt a field.

```text
Plain text:   $\frac{a}{b}$
JSON string:  "$\\frac{a}{b}$"
```

For transcription compare the text outside the designated math with the author's original, including qualifiers and units embedded in prose. In the rendered version, inspect isotope placement, primes, fractions, charges, unit exponents, literal code, and the bare answer. Compare any declared plain-text equivalent with what the author supplied. Balanced braces alone cannot prove that a command renders or means what the author intended.

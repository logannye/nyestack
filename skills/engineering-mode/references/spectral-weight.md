# A gap can stay fixed while a signal disappears

Use [spectral analysis](../../analyze-quantum-spectra/SKILL.md) for the projection seen by one state. Use [uniform estimates](../../prove-uniform-bounds/SKILL.md) when a single constant must work through refinement. The step between them needs a family argument. Fitting several finite answers cannot supply it.

## Project before normalizing

Take the Hamiltonian with diagonal entries \(0,1,3\) and the vector \((4,a,1)\), with \(0<a\le1\). Remove the zero-energy direction. Count energy 1 in the low band. Both the gap and the rank of this band are 1.

From the repository root run a single member of this family. For installed use replace `skills` with the directory containing both guides.

```sh
python3 -IB skills/analyze-quantum-spectra/scripts/spectrum.py - <<'JSON'
{"hamiltonian":[[0,0,0],[0,1,0],[0,0,3]],"vector":[4,"1/3",1],"cutoff":1,"shift":1}
JSON
```

The removed weight is 16. The remaining weight is \(10/9\), the band weight is \(1/9\) and its fraction is \(1/10\). The unnormalized shifted response is \((1/9)/2+1/4=11/36\). Using the original vector norm in the fraction would answer a different question.

## Justify rates before combining them

The coordinate projection gives low weight \(L=a^2\) for **every** member. The remaining weight \(T=1+a^2\) lies between 1 and 2. These two identities justify the inputs below. To test whether \(L/T\) stays above some fixed positive number, ask whether \(T/L\) has a constant upper bound. The reciprocal is legal because \(L>0\).

```sh
python3 -IB skills/prove-uniform-bounds/scripts/bounds.py - <<'JSON'
{
  "family":"diagonal",
  "steps":[
    {"id":"T","op":"given","family":"diagonal","uniform":true,"lower":[0,0],"upper":[0,0]},
    {"id":"L","op":"given","family":"diagonal","uniform":true,"lower":[2,0],"upper":[2,0]},
    {"id":"inverse","op":"ratio","args":["T","L"]}
  ],
  "goal":{"id":"inverse","upper":[0,0]}
}
JSON
```

Expect `refuted`. The lower estimate on the reciprocal grows like \(a^{-2}\). The fraction is positive at every finite resolution and goes to zero. An upper estimate on the reciprocal of the very same order alone would leave the question open.

For a control replace the vector by \((4,1,a)\). The total after subtraction stays the same. Now \(L=1\), so change **both** exponents on `L` from `[2,0]` to `[0,0]`. The result is `sufficient` and the fraction is at least \(1/2\).

## Preserve the vacuum convention

For \(H=\operatorname{diag}(0,0,3)\), probe \((4,1,1)\) and cutoff 1, projecting out the whole kernel leaves low weight zero. Subtracting only the chosen vacuum \((1,0,0)\) leaves low weight one. Use the `vacuum` field for the latter. Any claimed uniform estimate must use the same subtraction at every scale, with a consistent normalization, sector and energy unit.

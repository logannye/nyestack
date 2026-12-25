# What changes when a witness depends on the input?

For each positive integer $m$, some integer $x$ makes

$$
(x^2-13)(x^2-17)(x^2-221)
$$

divisible by $m$. The [product theorem](Intersective.lean) covers every modulus. Yet no rational number makes this polynomial zero.

To see how different witnesses cooperate, take $x=1$ and $m=15$. The first factor contributes a multiple of three, the third a multiple of five. None of the factors vanishes modulo 15 at this input. Over the rationals a zero of the product would force one factor to be zero.

The proof works one prime power at a time. [Counting squares](SquareCover.lean) determines which targets are available at an odd prime. A [linear correction](LiftSquare.lean) lifts a unit root. At two, start with a root of 17 modulo eight and use a correction of half the current modulus. [Coprime reconstruction](CommonFactor.lean) then combines witnesses, even when their factors differ. The [rational obstruction](SignedProduct.lean) clears the denominator and reduces it to one before comparing consecutive squares.

## Which information can a receiver use?

Suppose a sender must name one of three symbols. A receiver already knows a pair containing the correct one. When both parties see the pair, a single bit chooses a member. If only the receiver sees it, any two symbols merged by the encoder can occur together. [The exact bound](BitChannel.lean) then requires two bits. With only two symbols, both parties already know which symbols form the pair. One bit suffices under either rule.

For [public equality](PublicBits.lean), an alphabet of size $n \ge 2$ needs room for at least $n+1$ transcripts. Each equal pair needs a separate transcript and at least one unequal pair needs a different answer. A singleton alphabet has no unequal pair. The public answer is always yes, even with zero bits.

The [intermediate reading theorem](ForecastCut.lean) applies the same question to a sequence of actions. A chosen continuation gives a candidate answer at each reachable intermediate state. Prove that it agrees with the request at every start and that all legal continuations agree with it. A shared reading has to preserve exactly those distinctions. To construct a decoder, supply representatives for reachable readings and a default value. The default gives no evidence that a reading can occur.

## Try the public reader

Use a reviewed checkout and a trusted Lean installation. Supply the independently approved installation and tool hashes as `PROVIDER` and `TOOL_PIN`. The [reader guide](foundations.md#inspect-and-replay) explains how to compare them.

```sh
LIB=skills/engineering-mode/scripts/proof_library.py
LEAN_BIN="$(ELAN_TOOLCHAIN=leanprover/lean4:v4.37.1 elan which lean)"
python3 -IB "$LIB" show all-moduli future-reading probe-budget
python3 -IB "$LIB" replay all-moduli future-reading probe-budget --lean "$LEAN_BIN" \
  --pin "$PROVIDER" --tool-pin "$TOOL_PIN" --trusted-local
python3 -IB tests/check_arithmetic.py --checkout --lean "$LEAN_BIN"
```

The [catalog](proof-arithmetic.json) names each law, its receiving theorem, a challenge and the conditions to supply. The repository comparison suite (`tests/check_arithmetic.py`) uses fixed examples and tries altered answers. A successful comparison says how the selected program case relates to the formal model. Applying the result to a new implementation requires a separate correspondence check.

| Entry | What the proof lets a caller check |
|---|---|
| [lift-classes](CongruenceClass.lean) | Dividing a congruence changes the modulus. Recover all original representatives with distinct indices. |
| [residue-sum](BlockError.lean) | The exact remainder controls the error. A moving modulus can produce a quadratic deficit. |
| [pell-sequence](PellTrace.lean) | Strictly increasing denominators matter together with reduced form and a signed unit norm. |
| [sieve-boundary](Sieved.lean) | After excluding multiples of 2, 3, 5 and 7 from the interval starting at 11, the first composite survivor is 121. |
| [all-moduli](Intersective.lean) | Keep the local witness inside the quantifier over moduli. |
| [scan-cost](ScanBill.lean) | Account for every backward restart when charging successful comparisons. |
| [leaf-order](LeafOrder.lean) | Test the original edges for width one. A residual set of minimum degree two rules out every ranking. One bad order cannot do that. |
| [cycle-packing](CyclePacking.lean) | Counting the closing edge gives a sharp rounded bound on the independent set size. |
| [pair-code](BitChannel.lean) | State who knows the pair before choosing the code. |
| [future-reading](ForecastCut.lean) | Require agreement only on reachable intermediates, including every continuation there. |
| [public-bits](PublicBits.lean) | Equality on four symbols costs three bits when the answer must be public. Two suffice for the column holder alone. |
| [binary-gates](FanIn.lean) | An output of depth $d$ with binary gates has at most $2^d$ essential inputs. Sharing is allowed. |
| [fixed-query](UniformQuery.lean) | Choose one query before the input. The answer changes if a separate rule may be chosen afterward. |
| [probe-budget](ProbePlans.lean) | For zero or one positive coordinate and error at most one third per input, distinguish the least hard cap $\lceil n/2\rceil$ from the least worst-case mean $n/3$. |
| [evaluation-points](HittingSet.lean) | Distinct points suffice with the coefficient bound and scalar assumptions. Over five elements, [the degree-five counterexample](FivePoints.lean) vanishes everywhere. |

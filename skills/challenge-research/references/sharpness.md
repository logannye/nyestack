# A referee finds the exact bound

This synthetic review illustrates how to challenge a repair. It makes no historical priority claim.

## First round

On a ring of n ≥ 3 sites mark exactly k sites, with 0 ≤ k ≤ n. Let p count edges joining two marked sites. Draft 1 claims p ≥ max(0, k − ⌊n/2⌋) (L1) and equality is attainable for each n and k (S1).

Give one reader the problem alone and ask for an obstruction. Give another the draft and ask for constructions at the boundary. Preserve their first answers before comparison.

- The first reader observes that each mark either precedes another mark or precedes a blank. At most n − k marks can precede blanks. Hence p ≥ max(0, 2k − n). This implies L1 because for k > ⌊n/2⌋ we have k ≥ ⌈n/2⌉.
- The second reader finds `10101` on five sites with three marks. Including the closing edge gives p = 1, attaining L1. With five marks on seven sites, `1010111` gives p = 3. The failed search for p = 2 alone leaves S1 open.

**Objection O1 against S1** blocks the sharpness claim. The first reader's bound rules out p = 2 on seven sites with five marks. An author response citing the five-site construction answers only one instance. Record S1 as refuted and withdraw it. Retain L1. A scheduler allowing at most two conflicts can already reject the seven-site request.

## Revised theorem and new challenge

Draft 2 asserts that the minimum is max(0, 2k − n) (T2). For k ≤ n/2 place isolated marks in alternating positions, leaving the remaining sites blank. For k > n/2 isolate the n − k blanks instead. Every blank then follows a mark, achieving exactly k − (n − k) marked edges. The empty and full rings give 0 and n respectively.

Ask a fresh reviewer to reconstruct T2 without the orientation argument. Counting edge ends gives 2k = 2p + c where c counts edges between unlike sites. Each blank contributes at most two such ends, so c ≤ 2(n − k). Check both constructions against the closing edge and replay the five- and seven-site cases. Record the actual review before closing T2. These two derivations support one bound. The priority question remains separate.

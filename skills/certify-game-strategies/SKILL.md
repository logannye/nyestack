---
name: certify-game-strategies
description: Check whether a single legal strategy forces a stated outcome against every allowed opponent. Verify information sets, adversarial replies, draw rules and termination.
---

# Certify the strategy a player can actually use

Pin the game version and the exact objective. Record turn order, initial uncertainty, observation timing, legal actions, chance moves, horizon and outcomes of infinite play. Distinguish a forced win, avoiding loss, an expected score and an almost-sure guarantee. Specify the strategy class, including memory and permitted randomization.

## Audit the quantifiers

1. Express the claim in play order. One strategy must handle every permitted opponent and initial state under the stipulated information. A separate successful response to each hidden choice may be impossible to implement. A single losing play refutes a forced win for that policy. Excluding every policy requires an additional argument.
2. Define decisions on observable histories. Include prior actions and permitted memory. For each information set require the same action or distribution on histories the player cannot distinguish. Check legality on every such history in scope. Specify how to complete a partial policy where required.
3. Propagate the policy through the game. At opponent nodes include every legal reply. At chance nodes apply the stated probability law and objective. For finite play verify terminal conditions and all reachable branches. For cycles prove a decreasing rank, a winning invariant with the required progress, or the appropriate infinite-play condition. Test an opponent that stalls. An unsearched branch leaves a gap.
4. Check the boundary. Change one observation, allow a draw or shift the deadline. For a claimed value provide matching guarantees for both sides under the same rules. Use [verify-computational-models](../verify-computational-models/SKILL.md) for a model reachability bound and [prove-extremal-bounds](../prove-extremal-bounds/SKILL.md) for the smallest winning board.

Return the strategy, its information sets, coverage and progress argument or a legal adverse play. If workers split the game tree, join their proposed decisions on shared information sets before accepting any root guarantee. Use the [mathematics guide](../engineering-mode/references/mathematics.md) to record the exact scope.

## A hidden move

Run [the example](scripts/example.py) in this directory with `python3 -IB scripts/example.py`. The opponent chooses a bit. The responder wins by matching it in one guess. With the bit visible, one of four deterministic policies wins against both choices. With the bit hidden, both legal policies lose on one choice. The table that copies the bit still has two winning rows in isolation, but these rows prescribe different guesses after the same observation.

# A finite safety game

Use a [science problem](../../engineering-mode/references/science.md) with exactly `system` and `claim`. Supply only `{"recompute":true}` as the separate request. All state indices start at zero.

## Specify the decision

- A `game` system has version 1, kind `"game"`, a list `observe` of observation labels and a list `rows` of menus for 1–256 states. Give one integer label from 0 to 1,000,000 per state. Each menu has 1–8 objects with distinct integer `action` IDs from 0 to 7 and nonempty `successors` lists with no duplicates. The environment chooses one of those successors after seeing the action. Encode terminal states with explicit self-loops and state whether they are acceptable.
- The [agents and chain formats](../../engineering-mode/references/interactions.md) are also accepted. The entire state index is observable. Chain labels describe observables to preserve under reduction and do not hide the state here. Every positive weight supplies a possible reply. The adversary may choose that reply repeatedly regardless of its probability. Use a game with observation labels for hidden state.
- The claim lists `initial` states, `safe` states and Boolean `possible`. Each list has distinct indices. At least one initial state is required. The safe set can be empty. A true claim requires one policy covering **every** listed initial state. Optionally supply `action` to restrict every choice to one ID enabled at every state. Repeated observation labels yield `unresolved` for policy search. A fixed action needs no state information and can still be checked.

For the [worked game](../examples/problem.json) the kernel is [0]. Ranks by state are [null, 2, 1, 0]. At state 1 the environment can reply to action 0 with state 2 and action 1 with state 3. At state 2 it can choose 3. State 3 is already outside the safe set.

## Check the answer

At depth zero the surviving states are the safe ones. At depth h + 1 the controller needs a legal action whose every reply survives depth h. The procedure in [check.py](../scripts/check.py) removes all newly losing states in one batch. It stops at equality or the empty set. With n states and E listed successor edges, at most n removal rounds and a final scan take O(n(E + n)) time and O(E + n) space. Dense input also requires reading every weight.

Inspect `details.possible` even when the claim verifies. Verification of a negative claim establishes impossibility under these rules. The arrays `policy`, `ranks` and `replies` are indexed by state. Check the following conditions independently.

1. Each index in `kernel` is safe and has null rank. Its policy action is enabled and all successors are in the kernel. Induction keeps every finite prefix safe with this same selector.
2. Each excluded state has null policy and a finite rank. Unsafe states have rank zero. For every other excluded state each allowed action has a listed reply to an excluded state of smaller rank. No controller can keep that state safe through its removal depth.
3. Compare `excluded_initial` with the original initial set minus the kernel. A run that merely survived the requested sample length cannot establish containment forever.

## Checked mathematical statement

[Viability.lean](Viability.lean) defines finite survival with an existential move followed by universal replies. An action with no successor cannot be selected. Every state must offer some move. Given the closure and descending-rank conditions, `Viability.exclusion` rules out survival through the supplied rank outside the region. `Viability.exactKernel` proves that membership is equivalent to survival at every finite horizon. The closure witness supplies a single selector valid at every depth.

The repository checks both theorem signatures and their axiom lists on Lean 4.29.1. It translates four actual CLI certificates, including both review queue games, into finite instances and checks the premises again, with altered action and rank controls. This tests the translation on those games. General Python correctness, real-world fidelity, inter-sample safety and progress require separate evidence.

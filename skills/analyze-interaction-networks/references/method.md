# Directed opportunities through time

Use the [shared format](../../engineering-mode/references/interactions.md). The [checker](../scripts/check.py) accepts a frozen `system` and a `claim` with exactly `source`, `target`, `deadline` and `possible`. Endpoints are zero-based integer indices. The deadline is an inclusive integer tick. The Boolean asks whether at least one permitted path exists by then. The source starts with the signal at tick 0, so a path to itself needs zero hops. Supply exactly `{"recompute":true}` as evidence.

A match verifies the stated claim, including a claim of impossibility. A mismatch refutes it. Invalid input cannot establish either result. The details give the earliest `arrival` or null, the `path` in the indicated `columns` or null, and a `frontier` indexed by node with earliest arrivals through the deadline. A null entry leaves later ticks open. In a random schedule, different entries may require different runs.

## Contacts with storage

Use `{"version":1,"kind":"contacts","nodes":3,"events":[[0,1,0,1],[1,2,1,2]]}`. Supply 1–256 nodes and 0–4096 directed events. Each row and each path hop is `[sender, receiver, departure, arrival]` in integer ticks from 0 through 10⁹. Arrival must strictly follow departure. The deadline is in the same range. An arrival at tick 1 can feed a departure at tick 1. All same-departure events use information already present then. Reordering the input rows cannot change the answer.

A node may retain a signal indefinitely and forward a copy on any available contact. Sort by departure and keep only the earliest known arrival per receiver. For each departure, all events that could have reached its sender by that time have already been processed because transit takes positive time. Earlier arrival allows every continuation available to a later one. This proves completeness under storage and unrestricted copying. With E contacts and N nodes, sorting and scanning take O(E log(E+1) + N) time and O(E + N) space.

Revisit this model if information expires, ties follow a different convention or links consume a shared budget. For example, a reviewer who needs both parts of a proof can act only after the later part arrives. Two independent incoming edges would admit the earlier part alone. Encode that prerequisite in the [local update rule](../../model-agent-interactions/SKILL.md) and check the actual state before claiming a completed review. Exclusion requires an exhaustive contact record for the claimed scope.

## Scheduled agent reads

Use the shared `agents` system and a deadline of 0–128 ticks. The query concerns structural dependence on the source's **initial** bit. For each receiver, keep an input if flipping that bit alone changes its Boolean table output for at least one assignment. Draw the edge from the input site to the receiver. Paths use `[sender, receiver, tick, slot]` with ticks and slots starting at 1. Only completed ticks count for the deadline and arrival.

- In a parallel tick every site reads the previous snapshot at slot 1. A signal can move at most one edge.
- In a random tick one site updates at slot 1. Any permitted choice suffices. A path may wait at a site when another site can update instead. Waiting steps are implicit.
- In a serial sweep, slot j updates the j-th site in the supplied order. Later sites read the new values. Updating a site replaces its old dependencies, including any earlier signal unless an active input carries it forward.

Initially only the source carries a path. For each update, a site acquires a path exactly when an active input currently has one. For a random tick, union the possibilities for each site separately. Each new hop needs just one predecessor and any next site can be selected, so a surviving predecessor path can be extended without requiring simultaneous arrivals elsewhere. Store a predecessor for each path. With N sites, H ticks and at most D inputs per site, the table scan costs O(N D 2ᴰ) and propagation costs O(H N (1 + D)) with O(N (1 + D + H)) auxiliary storage.

**Check cancellation before inferring influence.** Suppose two agents both copy the same source and a third computes the XOR of those copies. Each XOR input matters when varied alone. After parallel copying, both inputs agree and their XOR is always zero. A path may exist even when changing the source cannot change the target. Test that stronger claim with [paired agent trajectories](../../model-agent-interactions/SKILL.md) and a common schedule. Conversely, in the stated fixed schedule model, absence of a structural path rules out influence along those reads by the deadline. This conclusion excludes external channels and schedules selected from the data.

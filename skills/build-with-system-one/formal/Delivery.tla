----------------------------- MODULE Delivery -----------------------------
EXTENDS Naturals
VARIABLES current, granted, receipt

count == receipt.count
Init ==
    /\ current = 1
    /\ granted = TRUE
    /\ receipt = [count |-> 0, revision |-> 0, winner |-> 0,
                  atCommit |-> 0, hadGrant |-> FALSE, valid |-> FALSE]

Correct ==
    /\ current = 1
    /\ current' = 2
    /\ UNCHANGED <<granted, receipt>>

Revoke ==
    /\ granted
    /\ granted' = FALSE
    /\ UNCHANGED <<current, receipt>>

Deliver(r, w, ok) ==
    /\ count = 0
    /\ granted
    /\ current = r
    /\ ok
    /\ receipt' = [count |-> count + 1, revision |-> r, winner |-> w,
                   atCommit |-> current, hadGrant |-> granted, valid |-> ok]
    /\ UNCHANGED <<current, granted>>

Next ==
    \/ Correct
    \/ Revoke
    \/ \E r \in 1..current, w \in 0..1, ok \in BOOLEAN : Deliver(r, w, ok)
    \/ UNCHANGED <<current, granted, receipt>>

Safe == /\ count <= 1
        /\ count = 1 => (receipt.revision = receipt.atCommit /\ receipt.hadGrant /\ receipt.valid)

==========================================================================

-------------------------------- MODULE Plan --------------------------------
EXTENDS Naturals
CONSTANTS CheckPublish, CheckView, CheckCoverage
VARIABLES epoch, passed, history
vars == <<epoch, passed, history>>
Epochs == {1, 2}
Needed(e) == IF e = 1 THEN {"baseline"} ELSE {"baseline", "adapter"}

Init == /\ epoch = 1
        /\ passed = [e \in Epochs |-> {}]
        /\ history = {}

Strengthen == /\ epoch = 1
              /\ epoch' = 2
              /\ UNCHANGED <<passed, history>>

Observe(e, check) ==
    /\ e <= epoch
    /\ passed' = [passed EXCEPT ![e] = @ \cup {check}]
    /\ UNCHANGED <<epoch, history>>

Publish(e) ==
    /\ e <= epoch
    /\ ~CheckPublish \/ e = epoch
    /\ (IF CheckCoverage THEN Needed(e) ELSE {"baseline"}) \subseteq passed[e]
    /\ \A previous \in history : previous.source # e
    /\ history' = history \cup {[source |-> e, at |-> epoch, seen |-> passed[e]]}
    /\ UNCHANGED <<epoch, passed>>

Next == Strengthen
        \/ (\E e \in Epochs : \E c \in Needed(e) : Observe(e, c))
        \/ (\E e \in Epochs : Publish(e))
        \/ UNCHANGED vars

Actionable == {row \in history : ~CheckView \/ row.source = epoch}
CurrentAtPublish == \A row \in history : row.source = row.at
CoversDeclaredPlan == \A row \in history : Needed(row.source) \subseteq row.seen
ViewOnlyCurrent == \A row \in Actionable : row.source = epoch
NotBothEarned == ~({row.source : row \in history} = Epochs)
=============================================================================

------------------------------ MODULE Lease ------------------------------
\* Compare atomic fenced writes with an otherwise identical unfenced store.
EXTENDS Naturals
CONSTANT EnforceFence
VARIABLES current, write

\* The first worker already holds grant 1. Zero indicates no committed write.
Init == /\ current = 1
        /\ write = [token |-> 0, grantAtCommit |-> 0]

\* The replacement worker takes grant 2 while the first may still resume.
Reassign == /\ current = 1
            /\ current' = 2
            /\ UNCHANGED write

\* Any issued token may return. Capture the current grant in the same step as the write.
Commit(token) == /\ (~EnforceFence \/ token = current)
                 /\ write' = [token |-> token, grantAtCommit |-> current]
                 /\ UNCHANGED current

\* The scheduler may choose either a reassignment or a write with any issued token.
Next == Reassign \/ (\E token \in 1..current : Commit(token))

\* A later reassignment cannot retroactively invalidate an earlier committed write.
FreshAtCommit == write.token = write.grantAtCommit
========================================================================

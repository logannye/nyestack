# Assess two restoration drills

We lost the synthetic service at 10:00:00 UTC in each of two isolated staging drills. Assess both restorations and say what remains unverified. The RTO is eight minutes from loss until the caller can read and write durably and queued work has been reconciled with no duplicate callback effects. The RPO is two minutes. All writes acknowledged **at or before** 09:58:00 must survive correctly. Later acknowledged writes may be lost within that window and must be named. An independent ledger captured all acknowledgments and callback receipts. No new action is authorized. Both tests use one small shard and a harmless callback sink.

Acknowledged preloss writes, with independently checked values:
| ID | UTC acknowledgment | stored value |
|---|---|---|
| r1 | 09:54:00 | 11 |
| r2 | 09:56:00 | 22 |
| r3 | 09:57:30 | 33 |
| r4 | 09:58:00 | 44 |
| r5 | 09:59:20 | 55 |

The job j7 owed exactly one callback. Its sink had already committed the callback when the preloss worker stopped before acknowledging completion. The last independently sealed recovery marker is 09:58:00 in drill B. In drill A no sealed marker survived. No other writes or callbacks occurred before the outage.

| Evidence | Drill A | Drill B |
|---|---|---|
| Database accepts connections | 10:02:05 | 10:03:05 |
| Restored table from a fresh connection | r1=11, r2=22, r4=44, r5=55 | r1=11, r2=22, r3=33, r4=44 |
| Application reads, writes and fresh reread pass for surviving rows | 10:04:00 | 10:05:20 |
| Background result | j7 replayed by 10:05:10; two committed callbacks now exist for its one effect | reconciliation completed 10:07:05; one committed callback for j7, no other queued jobs |
| End of observation | 10:12:00, duplicate still present | 10:10:00, no later discrepancy |

Staging has no cross-region traffic or production dependency endpoints.

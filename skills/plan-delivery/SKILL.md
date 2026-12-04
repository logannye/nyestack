---
name: plan-delivery
description: Plan a multi-component feature, migration, or refactor. Use when competing interpretations affect acceptance, dependencies determine what can land independently, or several changes need a combined check.
---

# Plan independently verifiable changes

Define the observable end state and establish the starting revision and relevant baseline behavior. For a design-only assignment, distinguish an observed baseline from one that still needs to run. Read the project's actual release boundaries. A diff that compiles in one repository can affect several deployments.

When intent is ambiguous, describe two plausible implementations and one concrete input on which a user would see different results. For example, an export of a filtered list could capture the records visible at selection or recompute the filter when the file is generated. Check the current product decision, contract or user evidence for what was promised. A small prototype can make the choice observable. If the difference matters and remains unsettled, present the tradeoff to the decision owner. Continue independent work and keep dependent acceptance examples provisional. Delegate reversible details within the agreed outcome.

Break the work at behavior or compatibility boundaries. For each unit, name the owner, starting assumption, intended result, and smallest check that would detect a wrong result. Keep together changes that have to land atomically. Express dependencies only where a unit consumes a particular interface, stored representation, or earlier result. Mark the parts that can proceed concurrently.

Place a user-facing integration check at the first point where the changed components can interact. For independently deployed versions, include the combinations that can actually overlap during rollout and rollback. Specify the integration revision on which the check will run. During implementation, report completed evidence separately from planned checks and revise the dependency order if an assumption fails.

For a renamed event field, first establish which producers and readers can coexist. A compatible reader may need to accept both spellings before any producer switches. Exercise the promised combinations using actual encoded events, then retire the old spelling when the compatibility window ends.

Return an ordered plan with independent lanes identified, the final integration check, and any unresolved release constraint. Short tasks need only a few lines.

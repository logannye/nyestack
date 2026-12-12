---
name: design-interface
description: Design or revise an API, service boundary, or shared module by working from its callers, state ownership, and promised recovery behavior. Use before parallel implementations depend on the same interface.
---

# Design from the caller's side

For the controls, wording and flow a person uses, open `design-user-experience`.

Trace a current or intended caller from the action it wants to perform to the outcome it needs to distinguish. Find the owner of each durable fact. Note existing compatibility commitments and where independently deployed callers might learn about errors late.

If versions can coexist or saved data can outlive the change, use `assess-impact` to identify the producer and reader pairs that must work. Include queued records and supported rollback readers. Use `migrate-interface` when planning or carrying out replacement and retirement.

When several callers repeat the same workaround, reopen ownership. Sketch the API as if the requirement had existed from the start. Compare the same normal and recovery calls before and after. Move a decision to its owner only if the callers can actually stop making it. Even a single-caller adapter may need to retain a buffer, release a resource, support rollback or translate an older contract. Identify where each responsibility survives before deleting it.

For a consequential boundary, sketch two credible interfaces. Compare the code a caller writes, the knowledge it must possess, and the recovery choices it can make. Select a shape with a clear state owner and defined outcomes. For a reversible local helper, one usage sketch may settle the question.

Write a short caller example for normal use and another for the hardest promised recovery case. Use only the proposed public surface. Identify who creates the request identity, who records the outcome, what the caller can read, and which party may retry. If the implementation cannot distinguish two outcomes, expose that uncertainty in the contract.

For example, after an export submission times out, the caller may already have created a job. A recovery example that looks up the submission by its durable client key makes the required ownership visible. A recovery example that queries a private jobs table exposes an unfinished interface.

Deliver the chosen signatures or wire shapes, both caller examples when warranted, the failure semantics, and one sentence explaining the tradeoff that decided the design. Identify any behavior the producer and consumer still need to agree on.

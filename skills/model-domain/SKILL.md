---
name: model-domain
description: Model domain state and legal transitions when flags, mutable fields, or duplicated branches permit invalid combinations or erase legitimate distinctions. Use for stateful features and persisted representations.
---

# Model the domain

Start with the terms callers use. Collect representative inputs, historical records where applicable, and the operations that read or write each value. Determine which combinations have different business consequences. Preserve distinctions such as absent, unknown, and explicitly negative when they lead to different decisions.

Choose the smallest representation that expresses those rules. A tagged value may suffice for mutually exclusive states. A transition table can help when legality depends on both the current state and an event. Keep independent dimensions separate when they can vary independently. Give each transition an owner and state its observable effect, including what a repeat or rejected event does.

When a caller can mix up values or skip a required transition, give the distinction a type. For example, an opaque `Elements` count prevents a byte count from silently taking its place. Use typestate where an operation belongs only to a particular state. Let validation consume a `Draft` and return a `Ready` value through a controlled constructor. Only `Ready` can be submitted. Keep dynamic facts such as current permissions at the point of use.

Check the public API from a consumer's scope. The supported conversion and transition should compile. Substituting the wrong unit, forging a private field or submitting a draft should each fail at the offending expression for the intended reason. In a dynamic language, require equivalent runtime rejection before any effect.

Try the proposed design with one forbidden combination and one uncommon lawful history. Walk each through construction, persistence, and the caller-facing operation. For existing data, specify how the old form maps to the new model or which documented error applies. A default chosen solely to make deserialization succeed can change the meaning of a stored fact.

For example, the same payment attempt cannot settle as both declined and captured. A captured payment may subsequently have a reversal pending. Check that expressing the first invariant still allows a caller to observe the second history.

Deliver the state shapes, the transitions that matter to the requested behavior, the two concrete histories, and the treatment of older data. When the existing local representation already expresses the rules clearly, explain that finding and retain it.

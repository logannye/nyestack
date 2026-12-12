---
name: validate-boundaries
description: Design or review parsing, validation, and normalization where external data enters domain logic. Use when APIs, batch imports, stored records, or message consumers must interpret inputs consistently.
---

# Validate boundaries

Trace one real value from its external representation to the first decision that relies on it. Identify which component owns parsing and which owns the business decision. Read the documented format, supported older versions, and actual callers before choosing a default.

## Preserve meaning through conversion

1. Find the meaningful distinctions in the raw input. An absent field, explicit null, zero, empty string, unsupported unit, or unknown version can each carry a different promise. Focus on distinctions that change a result or error the caller observes.
2. For each consequential case, write the raw example, its expected domain value or rejection, and the source of that expectation. Locate any irreversible conversion such as defaulting, rounding, or stripping the time zone. Resolve ambiguity before that conversion discards information.
3. Parse once at the boundary into a representation that carries the invariant. Keep request, file, and transport objects out of the core decision. If the contract requires atomic rejection, check for unintended effects after rejection.
4. Run the examples through the real adapters that promise equivalent semantics. Compare their public results or read back the stored domain state. Record intentional format differences and any adapter that could not be exercised.

For an inventory API and a CSV import, use the same item with an explicit quantity of zero, an omitted quantity, and an unsupported unit. Zero must survive normalization if the contract allows an item with no stock. The omission and error follow their own documented paths.

When a wire value represents a unit or a validated state, decode it through the same checked constructor used by local callers. Include old records, generated decoders and foreign adapters. For four-byte records, eight bytes can become two elements. Reject nine bytes before integer division hides the remainder. Check sign, target width and overflow before casting or multiplying. Confirm that a raw byte count cannot substitute for the validated count and that malformed inputs leave the recipient unchanged.

Hand back the boundary owner, the verified cases and adapter versions, and any decision about data meaning that remains unresolved.

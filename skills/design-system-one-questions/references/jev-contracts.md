# Jev visual and wire contracts

These notes cover the native TypeSafe interface documented on December 15, 2026. Recheck the [model table](https://docs.typesafe.ai/models), [native API](https://docs.typesafe.ai/api/system-one), [OpenAPI schema](https://api.typesafe.ai/openapi.json) and the project's installed SDK when changing models or providers. A third-party gateway may rename primitives or return different fields.

## Request shape and bounds

Direct JSON requests to `POST /v1/systemone` carry `model`, one `state` and a nonempty `questions` map. A response carries the resolved `model`, `answers` keyed by the submitted IDs, and `usage`. A versioned model ID makes results attributable. Moving aliases can change the model underneath an unchanged question set.

- Jev 1.13.0 and 1.14.0 support Choice, Score and Noul and opt-in image input. Only 1.14.0 of these two supports Box. The documented default context limits for both are 64k tokens for the full request and 32k for state plus any single question. The separate `TypeSafe-Danger-Zone-Long-Context: true` opt-in raises both to 262k. More context can obscure evidence even when the request fits.
- Choice accepts a maximum of 255 options. A one-option schema is legal but makes no selection. If there are more candidates, use retrieval or a bounded taxonomy traversal and test whether it retains the correct candidate. For extraction, use code to identify candidate spans, attach descriptions and stable keys, then resolve the selected key to the original value. A companion Noul should describe the candidate set in its own question or shared state.
- Use two to ten distinct non-null anchors for a Score. The OpenAPI schema accepts a single anchor. The [JavaScript type](https://docs.typesafe.ai/sdk/javascript/api/type-aliases/ScoreCriteria) requires at least two. The [structure guide](https://docs.typesafe.ai/primitives/advanced) allows null entries, which the wire schema excludes. Compare the serialized levels with the intended rubric. Preserve their order. Only permutation of *unordered* Choice options is an invariance check.
- A probability distribution may sum to approximately one. Validate finite values, expected support and types before routing. Missing fields, unsupported shapes, and API failure should lead to an explicit failure or review path. An unanswered Noul cannot be treated as a negative reading. [Request rules](https://docs.typesafe.ai/api/errors)

## Images and Box

The [image guide](https://docs.typesafe.ai/images) and [Box specification](https://docs.typesafe.ai/primitives/box) mark these capabilities experimental. Use the image opt-in header `TypeSafe-Danger-Zone-Images: true` on requests with an image or Box. Box needs an image in the request. No native audio or video input is documented for these models.

Use a supported SDK asset helper, or a top-level `assets` map with collision-resistant references in `state`, `instructions` or `criteria`. Upload multipart bytes or use the documented base64 JSON format. Store shared images in state once. Validate format, dimensions and both uploaded and expanded sizes against the current guide. Rotate pixels upright before submission and retain the transform for crops or tiles.

Box answers carry `box.left`, `box.right`, `box.top`, `box.bottom` and `confidence`. Bounds are fractions of width and height measured from the top left. Check finite edges, range and positive area. Apply width to horizontal edges and height to vertical edges on the *submitted* image. Translate coordinates back to the original if it was cropped or padded. The wire schema permits a null confidence even though the primitive guide describes a number. Preserve null as unavailable. Never interpret the coordinates or a high confidence as proof of presence.

Test absence, multiple plausible targets, small objects, rotation, and confidence unavailable. Name each distinct target in a separate question. For an indistinguishable group, estimate multiplicity or split regions in code before relying on one rectangle. A field that cannot be read from the image needs an unreadable or review outcome.

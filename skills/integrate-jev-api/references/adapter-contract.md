# Jev adapter reference

Reviewed on 2026-12-15 against TypeSafe's native OpenAPI 0.2.0, [Python SDK documentation](https://docs.typesafe.ai/sdk/python/changelog) through 0.7.6 and [JavaScript SDK documentation](https://docs.typesafe.ai/sdk/javascript/changelog) through 0.7.0. Check the installed client, endpoint and [model changelog](https://docs.typesafe.ai/changelog) when implementing.

Before sending evidence, check the account's [data policies](https://docs.typesafe.ai/legal) and the application's own logs. Verify retention separately from training use. Keep credentials, sensitive inputs and unredacted replies out of ordinary diagnostic fixtures.

## Request and response shapes

| Surface | Construct and read |
|---|---|
| Native HTTP | Send a server-side bearer credential on `POST https://api.typesafe.ai/v1/systemone`. The body requires `model`, one `state` (string, object, or array), and a nonempty `questions` object keyed by your IDs. The successful envelope has `model`, `answers` keyed by the same IDs, and `usage`. See [System One](https://docs.typesafe.ai/api/system-one). |
| Python | Use `typesafe_sdk.TypeSafeClient` or `AsyncTypeSafeClient`, with `system_one(state=..., questions=..., model=...)`. Read `result.answers[id]`. Use client context management and reuse connections. Python exposes Score legend and probability keys as integers. Its forward-compatible parser can skip unknown answer kinds, so compare returned IDs with the request even when deserialization succeeded. Raw access is available for controlled diagnosis. [Python basic usage](https://docs.typesafe.ai/sdk/python/usage/basic), [advanced usage](https://docs.typesafe.ai/sdk/python/usage/advanced). |
| JavaScript / TypeScript | Use the server-side `TypeSafeClient` from `@typesafe-ai/sdk` and `systemOne({ model, state, questions }, options)`. Helpers infer answer types from the questions. For request metadata use `.withResponse()` on the returned API promise. Keep credentials out of browser bundles. [JavaScript SDK](https://docs.typesafe.ai/sdk/javascript), [API promise](https://docs.typesafe.ai/sdk/javascript/api/classes/APIPromise). |

The native schema requires integer `input_tokens` and `output_tokens`. Both documented SDKs can represent unavailable usage as null. Preserve missing accounting as unknown. Do not credit a free or zero-token evaluation from missing counts. [OpenAPI](https://api.typesafe.ai/openapi.json), [Python responses](https://docs.typesafe.ai/sdk/python/api/types/responses), [JavaScript usage](https://docs.typesafe.ai/sdk/javascript/api/interfaces/Usage).

| Discriminant | Integration check |
|---|---|
| `choice` | Request named options (up to 255). The selected label is an allowed key with maximal probability, subject to ties and documented numeric precision. Check that the distribution covers the submitted keys and that `confidence` is present. |
| `score` | Send an ordered array of levels. The wire schema accepts 1–10 entries and the authoring guide recommends at least two. Native legend and distribution keys are stringified zero-based indices. Match legend entries to the submitted rubric in order. The score lies between 0 and the last index and can be fractional. Use a tolerance if recomputing its weighted mean. |
| `noul` | Read `answers[id].noul` as a number in [0, 1]. Zero is valid. The API does not provide a separate confidence for this primitive. Avoid Boolean coercion, including truthiness tests of 0.01 or a missing key defaulting to 0. |
| `box` | Read `answers[id].box.{top,bottom,left,right}` as normalized edges from the image's upper left. Validate edge order and usable area for the downstream operation. Confidence may be null. Carry the image identity, dimensions and transforms if mapping back to a source or cropping. A box alone does not establish presence. |

See the [primitive reference](https://docs.typesafe.ai/primitives), [Score guidance](https://docs.typesafe.ai/primitives/score), [native schema](https://api.typesafe.ai/openapi.json), and [Box reference](https://docs.typesafe.ai/primitives/box).

## Framework wrappers

Capture a synthetic request at the transport boundary and replay its reply through the installed wrapper. Compare the native fields with the values the application actually reads.

| Wrapper | What to verify |
|---|---|
| [Pydantic AI](https://docs.typesafe.ai/cookbooks/pydantic_ai_quickstart) | Import a Score enum from a Python file when a notebook loses level descriptions. Check the emitted anchors in order. A rounded enum loses the distribution and Boolean fields share a threshold. Preserve probabilities for distinct action policies. |
| [DSPy](https://docs.typesafe.ai/cookbooks/dspy_quickstart) | Check where each signature field lands in state, instructions or criteria. Preserve the native Noul probability separately from DSPy's derived confidence and Boolean value. For [tuned questions](https://docs.typesafe.ai/cookbooks/question_tuning), version any fitted combiner and feature order with the criteria. |
| [n8n](https://docs.typesafe.ai/cookbooks/n8n_quickstart) | Disable Simplify when the next node needs the distribution or usage. Exercise every [triage path](https://docs.typesafe.ai/cookbooks/n8n_support_triage) with a clear team match and a risk flag. All required checks must survive branching. |
| [LangChain](https://docs.typesafe.ai/cookbooks/langchain_safety_gate) | Inspect the actual tool arguments after middleware. In a mock ledger with $49 refundable, reject $85 even if the gate agrees with the user's intent. Admit a permitted $24.50 refund under the same conditions. Recheck authority and balance at commit. |

## Limits and media

- The documented 1.13/1.14 models allow 64k tokens across the request and 32k for the state plus any one question by default. An opt-in long-context header raises both limits to 262k. There is no independent fixed question-count ceiling. Splitting questions cannot fix an oversized state-plus-one-question. Trim or partition evidence with its identity intact and revalidate the decision on that scope. [Model limits](https://docs.typesafe.ai/models).
- Wire bodies must fit 32 MiB before and after HTTP decompression. Use UTF-8 JSON without a BOM, finite numbers and at most 64 levels of nesting in state, instructions and criteria. Exact large identifiers can be strings. Compression accepts one gzip or zstd layer subject to the documented zstd window. Account for both request and token rates. [Request rules](https://docs.typesafe.ai/api/errors).
- The reviewed models support experimental images under `TypeSafe-Danger-Zone-Images: true`. Box requires 1.14 support. An older SDK's use of a preview alias is not a capability check. Use PNG or JPEG, with each dimension 280–1568 px and at most 16 MiB per file. Track separate 32 MiB limits for the wire body, processed distinct images, and the expanded request. Repeated references can expand the same asset several times. [Image limits](https://docs.typesafe.ai/images).
- For native multipart, send the JSON `request` part first and bind each uniquely named image part to exactly one asset. For native base64, include format and padded base64. Each asset must be referenced in a string value. Use collision-resistant references. Preserve orientation and transforms across resizing. For actual transport acceptance tests, generate a legal-size benign fixture. The reviewed OpenAPI Box request example contains a 16×16 PNG, below the current documented limit. [Image upload rules](https://docs.typesafe.ai/images), [OpenAPI example](https://api.typesafe.ai/openapi.json).

## Retry and failure controls

Both referenced SDK defaults specify two retries after the initial attempt for eligible failures such as 408, 429, 5xx including 529, connection failures and timeouts. Honor supported server retry hints and bound jittered backoff. Check the installed version. Python `RetryPolicy.timeout` caps the full retry cycle in seconds. JavaScript `timeout` caps each attempt in milliseconds, so enforce a caller deadline across retries with an abort signal. Charging and side effects are separate concerns from transient transport recovery. [Python retry policy](https://docs.typesafe.ai/sdk/python/api/retries), [JavaScript retry policy](https://docs.typesafe.ai/sdk/javascript/api/interfaces/RetryPolicy), [JavaScript request options](https://docs.typesafe.ai/sdk/javascript/api/interfaces/RequestOptions).

Classify 400/422 as request or validation failures, 413 as size, and 415 as unsupported encoding. Correct their cause before retrying. A 401/403 needs credentials or permission, and a billing refusal needs account attention. A cancelled caller should not launch new attempts. Use synthetic failure fixtures to check these paths without consuming credits or moving real customer evidence.

## Offline example for one observation

This example exercises the answer boundary of a single-question native adapter. The caller checks HTTP status, JSON decoding and envelope metadata separately. Reuse the zero-value and missing-answer controls in tests of the real adapter.

```python
# Read one pinned-model observation without converting an integration failure to "no".
from math import isfinite


def read_support(reply, expected_model):
    """Accept the requested Noul only when the reply covers the same model and question."""
    answers = reply.get("answers")
    if reply.get("model") != expected_model or not isinstance(answers, dict):
        raise ValueError("unverified response identity")
    if set(answers) != {"supported"}:
        raise ValueError("incomplete or unexpected answers")
    answer = answers["supported"]
    if not isinstance(answer, dict) or answer.get("type") != "noul":
        raise ValueError("unexpected answer kind")
    p = answer.get("noul")
    # A Boolean is also a Python integer. The native contract requires a probability.
    if type(p) not in (float, int) or not 0 <= p <= 1 or not isfinite(p):
        raise ValueError("invalid probability")
    return p


pinned = "jev-1.14.0"
assert read_support({"model": pinned, "answers": {"supported": {"type": "noul", "noul": 0}}}, pinned) == 0
for bad in ({}, {"supported": {"type": "choice"}}, {"supported": {"type": "noul", "noul": True}}):
    try:
        read_support({"model": pinned, "answers": bad}, pinned)
    except ValueError:
        continue
    raise AssertionError("invalid response passed validation")
```

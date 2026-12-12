---
name: design-responsive-interactions
description: Design and verify real-time feedback for direct manipulation and live updates. Use when people must keep control as results arrive, gestures are interrupted, or the viewport changes.
---

# Keep the interaction under the user's control

Pick an action such as scrubbing a timeline or selecting a row in a live feed. Identify what the user must see immediately, what can wait, what can still be undone and what establishes completion. Set separate targets for visible feedback, update freshness and confirmation where each matters. Use `design-user-experience` for layout, wording and the overall flow, `measure-performance` for a benchmark comparison and `design-interface` for an API contract.

## Keep feedback current

- Update the local selection or position promptly. Move expensive computation and writes off the path to the next frame. Coalesce replaceable previews under load while preserving meaningful samples, ordered edits and the final release position.
- Associate results with the relevant item, request and revision. Deliver an older result after a newer one and check each visible state. Guard against late errors as well as late successes. For a live stream, define when to show stale data and how to recover after a gap without moving selection to a different item.
- Distinguish preview, pending, acknowledged and applied states where they differ. On failure, show what survived and keep recovery reachable. For a consequential save, use `verify-journey` to read back the intended value independently through a supported surface.

## Change the conditions mid-action

Exercise the same task with supported touch, pointer and keyboard paths. Provide a single-pointer alternative to dragging. Check accessible names, values, visible focus and meaningful status announcements. Avoid announcing every sample. Preserve essential feedback with reduced motion.

Cross each relevant breakpoint in both directions with an active selection or draft. Try zoom and the on-screen keyboard. Check actual hit targets, scroll access and whether overlays obscure the next action. Keep focus on the equivalent control when the layout replaces it.

During a drag, change the viewport or scroll the container. Recompute hit testing against current geometry or cancel predictably. Interrupt with lost capture, backgrounding or Escape as applicable. Check that temporary state clears, a late release cannot commit a cancelled gesture and the next gesture works.

When comparing two designs, replay one input sequence on both from the same reset state. For example, select the front object, resize mid-gesture, release, save and reopen. Check visible focus and selection on intermediate frames, the picked source ID and the reopened value independently. A correct ID with an invisible highlight fails the feedback promise. Matching pixels with the wrong ID fail the selection promise.

## Observe the presented result

Drive the public interface under representative load. Trace input or data arrival to the first presented frame showing the correct change, then time acknowledgment and completion separately. Record clock boundaries. Label handler, render callback or network timings as partial measurements when presentation is unobserved.

At a fixed refresh rate the interval is `1000 / Hz` milliseconds, shared with layout, rendering and other work. Inspect actual frame spacing during continuous input, especially at variable refresh. Report stalls, missed updates and timeouts alongside the latency distribution and sample count. Include the build, device, viewport, input path, workload, replay steps, targets and untested conditions.

## Example of a late preview

In a synthetic trim editor, drag past 4 seconds and release at 7 seconds at time zero. The sidebar becomes a bottom sheet. Allow 30 ms for visible feedback in this test. At 20 ms the sheet shows 7 and a pending save. The matching preview appears at 40 ms. The preview for 4 arrives at 60 ms. Save acknowledgment arrives at 85 ms and a fresh read at 100 ms returns 7.

Accept the late arrival if the preview stays at 7. Reject even a single presented frame reverting to 4 after the newer preview, despite identical save timing and readback. Repeat with cancellation before release and expect zero saves.

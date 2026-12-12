---
name: draft-engineering-drawings
description: Create, revise or audit dimensioned engineering blueprints, CAD sheets, architectural plans and fabrication drawings when readers need to locate, size or inspect physical features. Decorative blueprint styling alone is outside scope.
---

# Draft and verify a dimensioned drawing

Identify the decision the reader will make from the sheet and the requested issue status. Recover the controlling revisions, drawing conventions, units, projection, sheet size and output formats. Preserve the editable source on revisions. For a review, locate each finding by sheet, view and feature and leave the original intact.

1. **Trace the dimensions.** For each critical value record the source location, endpoints, measurement direction, units and applicable tolerance. Distinguish measured, specified, derived and proposed values. Show the calculation for derived dimensions. Use uncalibrated images only for layout. Leave unsupported sizes and tolerances open. Where sources disagree, apply documented precedence or show both readings and mark affected details provisional. Continue with unaffected geometry.
2. **Build the views from shared geometry.** Work at full size in model units with a named origin and axes. Apply scale when placing each view. Align orthographic views and show cut locations and viewing directions for sections. In a plan, distinguish finished faces from wall centerlines and tie opening heights to levels in elevation. For a part, locate features from the specified datums and show depth in section where the outline is ambiguous. Check handedness with an asymmetric feature.
3. **Make each callout unambiguous.** Attach extension lines to the intended faces, axes or centers. Derive values from the geometry and investigate text overrides. Dimension each requirement once and identify repeated reference values. Carry through specified tolerances and precision. Check dimension chains against overall spans before rounding and evaluate limiting clearances where the supplied limits permit. Keep object edges, centerlines, hidden lines, hatching and annotations distinct at print size. Label the sheet, revision, status, units and each view's scale or mark unscaled views explicitly.
4. **Check the exported files.** Reopen the delivered formats in an independent reader. Check CAD import units and feature coordinates. Verify physical page size and known spans along both axes of each scaled view with fit disabled. Use paper measurements to test export scale. Check physical dimensions against the source by tracing critical callouts to their endpoints independently of the drafting tool. Inspect each rendered sheet for clipping, missing symbols, overlapping leaders and stale detail references. After a correction, regenerate affected outputs and recheck them.

## When the source is a composite sheet

Keep the source image intact. Identify the viewport and record the source revision and control points used to register it. Fit each view separately. Check another known span or landmark outside the fit and report the residual in view or model units. A perfect fit to the chosen points alone says nothing about other features. If a label and an endpoint disagree, preserve the readings and show the affected geometry before applying an authorized change. Stretching the image to force agreement can hide the conflict.

## Catch a correct number on the wrong feature

On a 500 × 200 mm panel, a plan places the centerline of a 20 mm wide slot 120 mm from the left edge. A schedule puts its near face 120 mm from that edge. The implied centers are 120 and 130 mm. Keep the location unresolved until the governing source is established.

If the plan controls, a PDF view at 1:5 should span 100 × 40 mm on paper. The centerline lies 24 mm from the left edge and the near face lies 22 mm away. Accept a 120 mm callout to the centerline. Reject the same label attached to the near face, even when both overall spans pass. A 96 × 38.4 mm outline signals a separate scale error.

Return the requested files or review findings with their revisions, expected and observed checks, assumptions, unresolved conflicts and untested formats. Keep drawing accuracy, physical fit and approval for fabrication or construction separate.

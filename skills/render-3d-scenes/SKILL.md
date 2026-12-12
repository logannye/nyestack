---
name: render-3d-scenes
description: Build or refine a 3D scene, viewer, or offline render when the image must convey model geometry, depth, material, or object identity faithfully across camera views.
---

# Render a 3D scene from its model

Identify what the viewer should recognize, compare, or select at the delivery size. Pick a reference for the desired look and a source of truth for dimensions, placement, and identity. Mark inferred details and any intentional exaggeration. A cutaway can reveal a hidden joint while preserving its location. Pure 2D illustration, input latency, and the accuracy of simulated behavior require separate checks.

## Build the scene around the subject

1. **Establish scale and orientation.** Trace an asymmetric landmark from source units and axes through local pivots, parent transforms, and world space. Check a known distance and which side contains the landmark. A mirrored import can preserve every length. Inspect face winding and normals after reflections or nonuniform scaling.
2. **Compose with simple geometry.** Block out the silhouette, negative space, and important overlaps before adding detail. Choose orthographic projection for consistent scale along parallel planes or perspective for depth cues. Set the viewpoint, framing, and clipping planes against the actual bounds, including extreme poses. Inspect a second angle for floating parts, false contacts, and details that disappear edge-on.
3. **Spend detail where it reads.** Model edges, recesses, and thickness that change the outline or cast visible shadows. Use surface maps for finer relief. Keep bevels and mesh simplification within the permitted dimensional error. Preserve source identities through instancing and changes in level of detail when users can select parts.
4. **Shape the light.** Start with a neutral surface and place the main light to separate adjacent planes. Adjust fill, reflections, and contact shadows until the form reads at final size. Tune roughness and texture scale against the reference. Apply color decoding to encoded color textures and preserve numeric values in data maps. Inspect the final image for lost highlights, crushed shadows, or shifts in meaningful colors.

## Check the delivered view

Derive expected landmarks, overlaps, and tolerances from the source and intended camera independently of the renderer. Open the exported result or drive the actual viewer once assets have loaded. Compare those predictions with the visible output. For a live model, change one dimension and check both the affected outline and a landmark that should stay fixed. Inspect fine edges at delivery resolution and during motion where applicable. A flat object-ID pass can isolate geometry errors. Check the shaded result too, since glare or transparency can hide a correctly placed feature.

For picking, specify which objects are eligible through transparent, clipped, or hidden surfaces. Exercise a foreground hit, an exposed background object, and empty space. Check the selected source ID after moving the camera and resizing the viewport. Include the viewport offset and display scaling when mapping a pointer to image coordinates.

For a promised visual match, freeze the reference revision, viewport, display scale, renderer and version, camera, lighting, sampled frames and per-platform tolerance before making changes. Align captures by the same input events. Compare the difference images and inspect intermediate frames as well as the final view. Allow agreed antialiasing variation only when landmarks, visibility and picking still pass. Require exact pixels only for a deterministic target whose contract calls for them.

### Example of an occlusion check

Place a centered perspective camera at the origin looking down −Z with +Y up, a 90° vertical field of view, and a 400 × 400 image. Face two opaque, axis-aligned squares toward it. Give them distinct colors and IDs. Measure image coordinates from the top left.

| Square | Center | Side | Expected horizontal span at y = 150 |
|---|---|---|---|
| Front | (1, 0.5, −2) | 0.4 | 280 to 320 |
| Rear | (2, 1, −4) | 1.6 | 260 to 340 |

The focal length is 200 pixels. Both centers project to (300, 150) using `(200 + 200X/depth, 200 − 200Y/depth)` with positive depth `−Z`. The visible color and nearest selectable ID should belong to the front at (300, 150) and the rear at (330, 150). Expect neither at (350, 150). Reverse insertion order and require the same results. A picker that returns the first intersecting object in the list fails when the rear square comes first, even if the image stays identical.

Hand off the scene and asset revisions, renderer and camera settings, output dimensions, captures, measured discrepancies, and any untested views. Report visual judgments separately from measured geometry and selection results.

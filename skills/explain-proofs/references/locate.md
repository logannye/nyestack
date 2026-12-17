# Trace a Lean passage

Use the Lean source directory as the root. For `import Geometry.Disks` mapping to `project/src/Geometry/Disks.lean`, choose `project/src`. Work on one immutable edition. For several source roots, identify them separately and inspect the package configuration to bridge them.

Run `python3 -IB scripts/locate.py` from the skill directory for a synthetic example. Check the `demo` flag before citing any result. Run the same command with `/path/to/src --entry Main --find step --find unused --inventory` for real files.

## Read the evidence

The example gives three distinct observations.

- `Main` imports `A`. Its line 3 mentions `step`. At `A.lean` line 2 the declaration proves True. Read the expression in Main to establish that it applies the result directly. The path alone cannot tell you that.
- `Main` also imports `Extra`. Its declaration `unused` has no textual mentions in this sample. In a real project a registered instance can be used implicitly.
- `Other` lies outside the observed imports. A declaration there with the right name would still need a link to the target. Never resolve a collision by taking the first hit.

For each promising passage write down the consuming expression, the mathematical input it needs, and the supplied expression with the actual parameters substituted. Expand one layer further if the whole step disappears into a definition. Track any typeclass arguments, side conditions and normalization factors. If a tactic hides the inference, mark it unresolved until a supporting calculation or elaborated term is available.

`mentions` gives module and line, once per line, across the scanned root. `declarations` gives candidate starting lines, file digests and one shortest import path, or null outside the observed graph. `manifest_sha256` hashes the sorted module inventory, including paths, import lists and raw file digests. Changing an unrelated source file changes that fingerprint too. The snapshot excludes dependency packages outside the root, build settings and the toolchain. Pin those separately for replay.

"""Advance two unit-speed transport modes on a static integer grid."""

from fractions import Fraction
import json


def trace(outer, *, source=1, detector=3, resolution=1, reflect=True):
    if any(type(n) is not int for n in (outer, source, detector, resolution)):
        raise ValueError("Use integer positions and refinement")
    if not 0 <= source < detector < outer or resolution < 1 or type(reflect) is not bool:
        raise ValueError("Require 0 <= source < detector < outer, positive refinement and Boolean reflection")
    edge = outer * resolution
    probe = detector * resolution
    right = source * resolution
    left = None
    hits = []
    for step in range(2 * edge + 1):
        if right == probe or left == probe:
            hits.append(str(Fraction(step, resolution)))
        if right == edge and reflect:
            left = edge
        if left is not None:
            left -= 1
        right = right + 1 if right is not None and right < edge else None
    return dict(outer=outer, arrivals=hits, earliest_boundary_signal=outer-detector,
                reflected_path=2*outer-source-detector)


if __name__ == "__main__":
    print(json.dumps(dict(near=trace(8), far=trace(10), refined=trace(8, resolution=2),
                          outgoing=trace(8, reflect=False)), sort_keys=True))

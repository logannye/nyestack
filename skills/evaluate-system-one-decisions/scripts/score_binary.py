#!/usr/bin/env python3
"""Score one frozen, labeled binary cohort offline so absent predictions stay visible."""

import argparse
import json
import math
from pathlib import Path


def unique_fields(pairs):
    """Reject repeated object fields so a second label or forecast cannot replace the first."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def read_cases(manifest, predictions, truth=None):
    """Join forecasts to prelisted IDs and, when supplied, independently frozen labels."""
    ids = manifest.read_text(encoding="utf-8").splitlines()
    if not ids or any(not x or x != x.strip() for x in ids) or len(set(ids)) != len(ids):
        raise ValueError("manifest needs one distinct, nonblank ID per line")
    rows = {}
    for line in predictions.read_text(encoding="utf-8").splitlines():
        row = json.loads(line, object_pairs_hook=unique_fields)
        if not isinstance(row, dict) or not {"id", "label", "p"} <= row.keys():
            raise ValueError("each prediction requires id, label and p")
        key, label, p = row["id"], row["label"], row["p"]
        if not isinstance(key, str) or key in rows or type(label) is not bool:
            raise ValueError("expected unique string ID and boolean label")
        if p is not None and (type(p) not in (int, float) or not 0 <= p <= 1):
            raise ValueError("p must be a finite probability or null")
        rows[key] = (label, p)
    if set(ids) != rows.keys():
        raise ValueError("prediction IDs differ from the frozen manifest")
    if truth is not None:
        reference = {}
        for line in truth.read_text(encoding="utf-8").splitlines():
            row = json.loads(line, object_pairs_hook=unique_fields)
            if not isinstance(row, dict) or not {"id", "label"} <= row.keys():
                raise ValueError("frozen truth requires id and label")
            key, label = row["id"], row["label"]
            if not isinstance(key, str) or key in reference or type(label) is not bool:
                raise ValueError("frozen truth needs unique string IDs and boolean labels")
            reference[key] = label
        if reference != {key: pair[0] for key, pair in rows.items()}:
            raise ValueError("prediction labels or IDs differ from frozen truth")
    return [rows[key] for key in ids]


def score(cases, low, high):
    """Summarize automatic decisions, review load and calibration on available forecasts."""
    if not 0 <= low < high <= 1:
        raise ValueError("require 0 <= low < high <= 1")
    counts = dict(true_positive=0, false_positive=0, true_negative=0, false_negative=0,
                  review_band=0, missing_prediction=0)
    bins = [dict(count=0, sum_p=0.0, positives=0) for _ in range(10)]
    errors = []
    for label, p in cases:
        if p is None:
            counts["missing_prediction"] += 1
            continue
        # The probability 1.0 belongs to the final bin, which includes its upper endpoint.
        bucket = bins[min(int(p * 10), 9)]
        bucket["count"] += 1
        bucket["sum_p"] += p
        bucket["positives"] += label
        errors.append((p - int(label)) ** 2)
        if p >= high:
            counts["true_positive" if label else "false_positive"] += 1
        elif p <= low:
            counts["false_negative" if label else "true_negative"] += 1
        else:
            counts["review_band"] += 1
    calibration = []
    for i, b in enumerate(bins):
        if b["count"]:
            calibration.append(dict(lower=i / 10, upper=(i + 1) / 10, count=b["count"],
                                    mean_p=b["sum_p"] / b["count"],
                                    fraction_positive=b["positives"] / b["count"]))
    automatic = sum(counts[k] for k in ("true_positive", "false_positive", "true_negative", "false_negative"))
    return dict(labeled_cases=len(cases), forecasts=len(errors), low=low, high=high,
                automatic=automatic, automatic_coverage=automatic / len(cases), outcomes=counts,
                brier_on_available=math.fsum(errors) / len(errors) if errors else None,
                calibration_bins=calibration)


def main():
    """Read the builder's two local files and print the report, with no provider access."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--low", type=float, required=True)
    parser.add_argument("--high", type=float, required=True)
    parser.add_argument("--truth", type=Path, help="independently frozen JSONL with id and boolean label")
    args = parser.parse_args()
    try:
        result = score(read_cases(args.manifest, args.predictions, args.truth), args.low, args.high)
        result["compared_to_frozen_labels"] = args.truth is not None
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Invalid evaluation input: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

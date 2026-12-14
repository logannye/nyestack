"""Replay a preallocated family of one-sided fair-coin tests with fixed looks."""

from fractions import Fraction
import re

from science import array, fields, rational, integer


def tail(n, wins):
    """Count all binary strings with at least this many successes."""
    coefficient = 1
    count = 0
    for k in range(n, wins - 1, -1):
        count += coefficient
        coefficient = coefficient * k // (n - k + 1)
    return Fraction(count, 1 << n)


def check(problem, evidence):
    fields(problem, "problem", "alpha", "streams")
    alpha = rational(problem["alpha"], "alpha")
    if not 0 < alpha < 1:
        raise ValueError("alpha: choose a family error budget strictly between 0 and 1")
    streams = problem["streams"]
    if not isinstance(streams, dict) or not 1 <= len(streams) <= 64:
        raise ValueError("streams: supply 1 to 64 prespecified tests keyed by name")
    fields(evidence, "evidence", "outcomes", "reject")
    observations = fields(evidence["outcomes"], "outcomes", *streams)
    claims = array(evidence["reject"], "reject", 0, len(streams))
    if any(not isinstance(i, str) or i not in streams for i in claims) or len(set(claims)) != len(claims):
        raise ValueError("reject: list each reported rejection once using its planned name")
    total = Fraction(0)
    rejected = set()
    report = {}
    for name, looks in streams.items():
        if not re.fullmatch("[a-z][a-z0-9-]{0,47}", name):
            raise ValueError("streams: use short lowercase identifiers starting with a letter")
        bits = observations[name]
        if not isinstance(bits, str) or not re.fullmatch("[01]{1,512}", bits):
            raise ValueError(f"outcomes.{name}: supply 1 to 512 binary observations in order")
        last = 0
        report[name] = []
        for i, look in enumerate(array(looks, name, 1, 16)):
            path = f"{name}[{i}]"
            array(look, path, 2, 2)
            n = integer(look[0], f"{path}.n", 1, 512)
            spend = rational(look[1], f"{path}.spend")
            if not last < n or not 0 < spend < 1:
                raise ValueError(f"{path}: increase cumulative sample size and use a spend in (0,1)")
            total += spend
            if total.denominator.bit_length() > 2048:
                raise ValueError(f"{path}: choose allocations with a simpler common denominator")
            wins = bits[:n].count("1")
            p = tail(n, wins)
            if p <= spend:
                rejected.add(name)
            report[name].append({"n": n, "wins": wins, "p": str(p), "spend": str(spend),
                                 "crossed": p <= spend})
            last = n
        if len(bits) != last:
            raise ValueError(f"outcomes.{name}: provide all {last} planned observations, no extras")
    details = {"alpha": str(alpha), "allocated": str(total), "looks": report}
    if total > alpha:
        return "unresolved", dict(details, reason="Allocated error exceeds alpha. Hold the family claim.")
    details["reject"] = sorted(rejected)
    if rejected != set(claims):
        return "refuted", dict(details, reason="Reported rejections differ from the frozen decision rule.")
    return "verified", details

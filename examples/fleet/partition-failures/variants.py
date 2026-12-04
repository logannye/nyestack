"""Released and proposed implementations for four independently selectable stages."""


def reference_directory(entries):
    """Preserve the caller’s component names in a separate lookup table."""
    return dict(entries)


def candidate_directory(entries):
    """Normalize component names when constructing the table consumed by the lookup stage."""
    return {name.casefold(): owner for name, owner in entries.items()}


def reference_lookup(directory, component):
    """Find a component owner by comparing the normalized names in the supplied table."""
    return next(
        (
            owner
            for name, owner in directory.items()
            if name.casefold() == component.casefold()
        ),
        None,
    )


def candidate_lookup(directory, component):
    """Read the owner through an exact lookup of the supplied component name."""
    return directory.get(component)


def reference_duration(seconds, extra_ms):
    """Convert seconds and the millisecond remainder to one duration in milliseconds."""
    return seconds * 1000 + extra_ms


def candidate_duration(seconds, extra_ms):
    """Convert the combined duration to whole seconds before emitting milliseconds."""
    return int(seconds + extra_ms / 1000) * 1000


def reference_render(total, budget, owners):
    """Describe total duration, the budget decision and the owners in input order."""
    return dict(duration_ms=total, over_budget=total > budget, owners=owners)


def candidate_render(total, budget, owners):
    """Produce the report and materialize the owners as a list."""
    return {"owners": list(owners), "duration_ms": total, "over_budget": total > budget}

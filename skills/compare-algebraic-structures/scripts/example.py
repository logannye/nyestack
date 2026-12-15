"""Check descent, kernel and image of a proposed map between cyclic groups."""

import json


def compare(source, target, generator):
    if source < 1 or target < 1:
        raise ValueError("group orders must be positive")
    result = dict(source=source, target=target, generator=generator)
    discrepancy = (source * generator) % target
    if discrepancy:
        return dict(result, well_defined=False, disagreeing_images=[0, discrepancy])
    table = [(generator * x) % target for x in range(source)]
    image = sorted(set(table))
    kernel = [x for x, y in enumerate(table) if y == 0]
    return dict(result, well_defined=True, table=table, kernel=kernel, image=image,
                isomorphism=len(kernel) == 1 and len(image) == target)


if __name__ == "__main__":
    print(json.dumps([compare(4, 6, 1), compare(4, 6, 3), compare(6, 6, 5)], sort_keys=True))

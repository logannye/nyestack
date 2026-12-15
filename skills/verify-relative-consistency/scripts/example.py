"""Compare a Boolean model transformation with preservation of the full original valuation."""

from itertools import product
import json


def base(p, q):
    return p or q


def target(p, q):
    return p != q


def transfer(p, q):
    return p, not p


def example():
    valuations = list(product((False, True), repeat=2))
    sources = [v for v in valuations if base(*v)]
    targets = [v for v in valuations if target(*v)]
    return dict(base=sources, target=targets,
                forward=[dict(source=v, image=transfer(*v), valid=target(*transfer(*v))) for v in sources],
                reverse_failures=[v for v in targets if not base(*v)],
                identity_failures=[v for v in sources if not target(*v)])


if __name__ == "__main__":
    print(json.dumps(example(), sort_keys=True))

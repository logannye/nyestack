"""Compare weak and strong normalization on a finite, closed reduction graph."""

import json


def classify(graph):
    for state, successors in graph.items():
        for target in successors:
            if target not in graph:
                raise ValueError(f"{state} reduces to missing {target}, supply its successors")
    normal = {state for state, successors in graph.items() if not successors}

    def close(quantifier):
        known = normal.copy()
        while True:
            more = {state for state, successors in graph.items()
                    if quantifier(target in known for target in successors)}
            if more <= known:
                return known
            known.update(more)

    weak = close(any)
    strong = close(all)
    return dict(weak=sorted(weak), strong=sorted(strong), pointwise_failures=sorted(weak - strong),
                system_weak=len(weak) == len(graph), system_strong=len(strong) == len(graph))


def annotated(inside):
    graph = {"A": ["B"], "B": ["A"], "T[A]": ["v"], "T[B]": ["v"], "v": []}
    if inside:
        graph["T[A]"].append("T[B]")
        graph["T[B]"].append("T[A]")
    return classify(graph)


if __name__ == "__main__":
    print(json.dumps(dict(full=annotated(True), frozen=annotated(False)), sort_keys=True))

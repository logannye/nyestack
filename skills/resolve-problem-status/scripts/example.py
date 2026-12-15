"""Reconcile synthetic finite parameter scopes without inferring openness from missing reports."""

import json


def reconcile(target, sources):
    result = {}
    for n in target:
        supporting = {label for label, outcome, domain in sources if n in domain and outcome == "proof"}
        opposing = {label for label, outcome, domain in sources if n in domain and outcome == "refutation"}
        status = ("disputed" if supporting and opposing else "reported proof" if supporting else
                  "reported refutation" if opposing else "unassessed")
        result[n] = {"status": status, "reports": sorted(supporting | opposing)}
    return result


if __name__ == "__main__":
    print(json.dumps(reconcile(range(2, 7), [
        ("Theorem A", "proof", {2, 3, 4}), ("Example B", "refutation", {4, 5})])))

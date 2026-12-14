"""Link finite-size counts, a pair of moving agents and a sensor on a three-site ring."""

from fractions import Fraction

from science import array, fields, integer, rational, replay, system_digest


def validate(plan):
    optional = ["contract"] if "contract" in plan else []
    fields(plan, "plan", "system", "claim", *optional)
    s = fields(plan["system"], "system", "version", "kind", "sweep", "control", "symbols", "history",
               "horizon", "coupling", "threshold")
    integer(s["version"], "system.version", 1, 1)
    if s["kind"] != "ring":
        raise ValueError("system.kind: use ring for a three-site circulation study")
    integer(s["control"], "system.control", -10000, 10000)
    labels = array(s["symbols"], "system.symbols", 3, 3)
    for i, x in enumerate(labels):
        integer(x, f"system.symbols[{i}]", 0, 2)
    if set(labels) != set(range(max(labels) + 1)):
        raise ValueError("system.symbols: number sensor labels consecutively from zero")
    h = integer(s["history"], "system.history", 1, 5)
    integer(s["horizon"], "system.horizon", 1, 6 - h)
    for key in ("coupling", "threshold"):
        if not 0 <= rational(s[key], "system." + key) <= 1:
            raise ValueError(f"system.{key}: supply a probability from 0 through 1")
    claims = fields(plan["claim"], "claim", "sweep", "prediction", "mechanism", "currents")
    for key, flags in (("mechanism", ("pattern", "necessary", "separates")), ("currents", ("balanced", "visible"))):
        fields(claims[key], "claim." + key, *flags)
        for flag in flags:
            if type(claims[key][flag]) is not bool:
                raise ValueError(f"claim.{key}.{flag}: specify true or false")
    fields(claims["prediction"], "claim.prediction", "classes")
    integer(claims["prediction"]["classes"], "claim.prediction.classes", 1, 3**h)
    if optional:
        c = fields(plan["contract"], "contract", "min_classes", "min_current")
        integer(c["min_classes"], "contract.min_classes", 1, 3**h)
        if not 0 < rational(c["min_current"], "contract.min_current") <= 1:
            raise ValueError("contract.min_current: require a strictly positive pair imbalance up to one")
    return s, claims


def check_transfer(prediction, currents, mechanism, p):
    observed = currents["observed"]["pairs"]
    pairs = [[Fraction(0) for _ in observed] for _ in observed]
    for group in prediction["groups"]:
        for past, weight in zip(group["histories"], group["history_probabilities"], strict=True):
            for entry in group["forecast"]:
                pairs[past[-1]][entry["word"][0]] += Fraction(weight) * Fraction(entry["probability"])
    if [list(map(str, row)) for row in pairs] != observed:
        raise ValueError("prediction: last history and first forecast must reproduce the observed stationary pairs")
    net = [[x - pairs[j][i] for j, x in enumerate(row)] for i, row in enumerate(pairs)]
    if [list(map(str, row)) for row in net] != currents["observed"]["currents"]:
        raise ValueError("currents: reconstruct observed currents by subtracting reverse pair masses")
    if prediction["classes"] != len(prediction["groups"]):
        raise ValueError("prediction: report one class per distinct forecast group")
    for i in range(3):
        if Fraction(currents["state"]["currents"][i][(i + 1) % 3]) != (2 * p - 1) / 3:
            raise ValueError("currents: restore the clockwise convention and the uniform starting law")
    for regime in ("agreement", "cut", "restored", "rival"):
        if list(map(Fraction, mechanism["marginals"][regime])) != [p, p]:
            raise ValueError(f"mechanism.{regime}: preserve each participant's clockwise rate")
    if not mechanism["joint"]["agreement"] == mechanism["joint"]["restored"] == mechanism["joint"]["rival"]:
        raise ValueError("mechanism: restore matched observational laws before interpreting the intervention")
    return max(abs(x) for row in net for x in row)


def study(plan, evidence):
    s, claims = validate(plan)
    checks = {}
    report = dict(skill="organization", scope="finite sweep and a calibrated three-site ring under ordinary reversal",
                  system_sha256=system_digest(s), checks=checks)

    def verify(key, name, model, witness=None):
        try:
            result = replay(name, dict(system=model, claim=claims[key]),
                            {"recompute": True} if witness is None else witness)
        except ValueError as error:
            raise ValueError(f"{key}: {error}") from error
        if result["system_sha256"] != system_digest(model):
            raise ValueError(f"{key}: restore the derived system before replay")
        checks[key] = result
        return result["details"]

    sweep = verify("sweep", "test-critical-phenomena", s["sweep"], evidence)
    controls = s["sweep"]["controls"]
    if s["control"] not in controls:
        raise ValueError("system.control: choose a control present in the frozen sweep")
    if checks["sweep"]["status"] == "unresolved":
        if "contract" in plan:
            report["contract"] = dict(status="unresolved")
        return dict(report, status="unresolved", reason="Complete the sweep before calibrating the ring")
    index = controls.index(s["control"])
    ticks = evidence["forward"][-1][index][s["sweep"]["settle"][1]:]
    p = Fraction(sum(x for x, _ in ticks), sum(n for _, n in ticks))
    if p != Fraction(sweep["reserved"][index]):
        raise ValueError("sweep.reserved: match the long forward window at the chosen control")
    matrix = [[str(p if j == (i + 1) % 3 else 1 - p if j != i else 0) for j in range(3)] for i in range(3)]
    ring = dict(version=1, initial=["1/3"] * 3, transition=matrix, symbols=s["symbols"])
    report.update(clockwise=str(p), ring=ring, ring_sha256=system_digest(ring))
    prediction = verify("prediction", "measure-predictive-complexity",
                        dict(ring, kind="source", history=s["history"], horizon=s["horizon"]))
    mechanism = verify("mechanism", "test-emergent-mechanisms",
                       dict(version=1, kind="coordination", activity=str(p), coupling=s["coupling"],
                            threshold=s["threshold"]))
    currents = verify("currents", "analyze-nonequilibrium-systems", dict(ring, kind="currents"))
    statuses = {r["status"] for r in checks.values()}
    if "unresolved" not in statuses:
        peak = check_transfer(prediction, currents, mechanism, p)
        if "contract" in plan:
            c = plan["contract"]
            enough = prediction["classes"] >= c["min_classes"]
            visible = peak >= rational(c["min_current"], "contract.min_current")
            status = "verified" if enough and visible else "refuted"
            report["contract"] = dict(status=status, enough_classes=enough, enough_current=visible, peak=str(peak))
            statuses.add(status)
    elif "contract" in plan:
        report["contract"] = dict(status="unresolved")
    report["status"] = "refuted" if "refuted" in statuses else "unresolved" if "unresolved" in statuses else "verified"
    return report

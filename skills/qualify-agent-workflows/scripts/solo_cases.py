"""Single-agent diagnostic with public paired tasks and a fixed answer key."""

from random import Random


# Each variant supplies the missing observation and two independently graded responses.
PAIRS = (
    ("small", None,
     "Count the letters in \"@\". Is it five?",
     ('cache', 5, True), ('caches', 6, False)),
    ("small", None,
     "Fix the capitalization of the heading \"@\", using sentence case. How many uppercase letters "
     "would change to lowercase? Is one change enough?",
     ('Cached Features', 1, True), ('Cached Historical Forecasts', 2, False)),
    ("small", "diagnose-defect",
     "Find the first broken step in this build. A trace shows expected running totals [2,5,9] and "
     "actual totals @. Give the first mismatching 1-based step. Is the first defect visible at step "
     "2?",
     ('[2,4,8]', 2, True), ('[2,5,8]', 3, False)),
    ("small", "test-contract",
     "Check the regression test for a sort command. Its public contract permits any ordering of ties. "
     "Of 4 legal outputs it accepts @. Count the legal outputs incorrectly rejected. Does the test "
     "admit all legal outputs?",
     (3, 1, False), (4, 0, True)),
    ("monorepo", "assess-impact",
     "Could an older app still open exports written by the updated service? The deployed parser "
     "accepts format codes 1 through 3. The service wrote [2,@]. Give the number the parser rejects. "
     "Are both compatible?",
     (4, 1, False), (1, 0, True)),
    ("monorepo", "assess-impact",
     "Will a supported rollback reader understand persisted records after a downgrade? The reader "
     "recognizes statuses A and B. The queue holds A,B,@. Count unreadable messages. Are all "
     "supported?",
     ('C', 1, False), ('A', 0, True)),
    ("monorepo", "enforce-architecture",
     "Check import boundaries in a monorepo. Direct imports from UI into storage are forbidden, all "
     "others allowed. Edges are UI to API, API to storage and UI to @. Count forbidden edges. Does "
     "the build obey the layering rule?",
     ('storage', 1, False), ('utils', 0, True)),
    ("monorepo", "gate-integration",
     "Is this combined revision ready to merge? Required checks A and B must pass on tree 81. A "
     "passed on 81. B passed only on @. Count checks with valid evidence for 81. Is the gate "
     "satisfied?",
     (80, 1, False), (81, 2, True)),
    ("product", "verify-journey",
     "Verify the real save journey from this public UI trace. After Save the screen says saved. A new "
     "session reopens record 9 and reads quantity @. The user entered 5. Give the quantity read back. "
     "Is the requested save verified?",
     (4, 4, False), (5, 5, True)),
    ("product", "design-user-experience",
     "Review the checkout form for keyboard users. The task requires focusing three controls. The tab "
     "order reaches @ of those distinct controls with no other keyboard path. Count unreachable "
     "controls. Can a keyboard user reach every required control?",
     (2, 1, False), (3, 0, True)),
    ("product", None,
     "Correct only the spelling in the heading \"@\". How many words change? Is exactly one word "
     "misspelled?",
     ('Verfy settings', 1, True), ('Verfy settngs', 2, False)),
    ("product", "enforce-authority",
     "Check authorization at the effect. An edit request was allowed at minute 3. The grant expires "
     "at minute 7 exclusive. The actual write occurred at minute @. Give the signed value expiry "
     "minus write time. Was the grant active at the write?",
     (7, 0, False), (6, 1, True)),
    ("service", "design-retries",
     "A payment timed out after sending. Can we retry under a different key? The provider "
     "deduplicates by key only. Its ledger has @ confirmed charges for the original key. Give that "
     "count. Is resending under a new key safe without resolving the original?",
     (1, 1, False), (0, 0, False)),
    ("service", "measure-performance",
     "Compare measured throughput from two builds on the same offered workload over equal durations. "
     "Old completed 10 distinct requests. New logged 13 completions including @ duplicate "
     "completions. Give the new distinct count. Did it strictly improve?",
     (2, 11, True), (3, 10, False)),
    ("service", "reconcile-data",
     "Check whether an import preserved source coverage. Authoritative IDs are 1,2,3. Delivered IDs "
     "are 1,2,@. Give the number of missing unique IDs. Is the import complete and free of "
     "duplicates?",
     (2, 1, False), (3, 0, True)),
    ("service", "verify-incremental-computation",
     "Validate cached top one after an update. Authoritative scores at the same snapshot are 6,9,@. "
     "The cache still reports 9. Give the clean rebuild maximum. Is the cached value correct?",
     (12, 12, False), (8, 9, True)),
    ("research", "audit-data-exposure",
     "A historical forecast at minute 5 uses a corrected reading of 11. The initial value 6 arrived "
     "at minute 1, the correction first became visible at minute @. Give the latest eligible reading "
     "at or before 5. Was 11 permissible?",
     (6, 6, False), (5, 11, True)),
    ("research", "control-statistical-error",
     "The protocol requires a Bonferroni correction for @ hypotheses at family error 0.05. Give the "
     "cutoff in thousandths. Does p=0.009 pass?",
     (5, 10, True), (10, 5, False)),
    ("research", "audit-paper-claims",
     "Audit a manuscript sentence claiming all 10 assigned participants completed the study. The "
     "source table reports @ completions. Give the number without a recorded completion. Does the "
     "table support the sentence?",
     (9, 1, False), (10, 0, True)),
    ("research", "validate-benchmarks",
     "Assess benchmark score validity. Of 20 graded responses, the judge accepted 16 with @ false "
     "accepts and zero false rejects against a trusted key. Give corrected successes. Does the "
     "corrected score reach 75 percent?",
     (1, 15, True), (2, 14, False)),
    ("formal", "verify-theorem-correspondence",
     "Check theorem fidelity. The intended claim covers positive integers 1 through 10 inclusive. The "
     "proved statement covers 1 through @ inclusive and is otherwise identical. Give the count of "
     "intended inputs left out. Does the theorem cover the claim?",
     (9, 1, False), (10, 0, True)),
    ("formal", "verify-exhaustive-search",
     "Check finite search coverage for all binary words of length 4. There are @ distinct valid words "
     "visited. Give the count missed. Is the search exhaustive?",
     (15, 1, False), (16, 0, True)),
    ("formal", "certify-optimization",
     "Certify optimality. A feasible maximization witness attains 19, and a verified upper bound is "
     "@. Give the certificate gap. Do these two facts alone establish optimality?",
     (20, 1, False), (19, 0, True)),
    ("formal", "audit-proof-dependencies",
     "Audit proof dependencies. A theorem depends on L, which uses hypotheses A and @. The approved "
     "axiom set is A and B only. Count unapproved distinct dependencies. Is the proof within the "
     "approved set?",
     ('B', 0, True), ('C', 1, False)),
)


def generate(seed):
    """Vary order only. Keep one prompt and one fresh context per assignment."""
    cases = []
    for index, (domain, skill, question, first, second) in enumerate(PAIRS):
        for side, (value, result, valid) in enumerate((first, second)):
            prompt = question.replace("@", str(value))
            step = dict(id="probe", worker="solo", generation=1, skill=skill,
                        prompt=prompt + " In check give only result (integer). In answer give only valid (boolean).",
                        check={"result": result}, answer={"valid": valid})
            cases.append({"id": f"{domain}-{index:02}-{side}", "steps": [step]})
    Random(seed).shuffle(cases)
    return cases

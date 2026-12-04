# How many agents can this repository absorb?

Use this when choosing a worker limit, diagnosing a queue that keeps growing, or assessing a claim that agent throughput improved. Routine division of work can stop once contracts and ownership are clear.

## Find the constraint

Start with accepted, independently useful tasks per elapsed hour. Define acceptance using the consumer's observable outcome on the integrated candidate. Count each requested outcome once even when it takes several PRs. Record active writers, ready tasks, oldest ready age, runner and reviewer wait, repeated validations and rework. Separate time waiting for scarce resources from execution time.

Look for semantic conflicts even when files do not overlap. For example, one worker may decrease data retention while another extends retries past the new retention window. Give changes that alter the same contract a shared acceptance fixture and integration order. Let unrelated work proceed. Parallelize verification of the same candidate when runners are available. One accountable integration owner can delegate execution without becoming a serial reviewer of every line.

## Compare concurrency levels

Choose comparable work with enough independent tasks to occupy the proposed workers. Freeze acceptance, risk mix, model/tool settings, execution permissions, baseline and resource limits. Use matched task blocks or replay each backlog in isolated worktrees from the same base, with fresh workers. Keep authoring state and answers independent across runs. Vary concurrency in steps and repeat or interleave blocks where workload variation matters. A move from one to two and then four active writers is one possible pilot. If introducing new skills and more workers, compare old and new skills at the same worker count before attributing any gain to the skills.

| Record for each level | Why it changes the decision |
|---|---|
| Eligible, admitted, accepted, pending, abandoned and failed tasks | Shows which work disappeared from a throughput claim. Declare the cutoff and categories. |
| Accepted tasks per elapsed hour and per engineer-hour, cost per accepted task | Separates faster completion from more spending or review labor. Include retries, verification and helper agents. |
| First submitted candidates accepted unchanged / all first submitted candidates, and work before submission | Separates a clean first submission from moving the same repair cycles into a private branch. Record substantive edits separately from queue-only rebases. |
| Queue age, candidate rebuilds, CI minutes, review time, retries by cause | Reveals whether scarce capacity has moved from writing to verification. |
| Reverts, fix-forwards, incidents, and unmet user-visible performance budgets | Detects work that appeared complete and came back. Link corrections to the originating change where possible. Report the observation window, fully observed releases, pending releases and unknown attribution. |

Set a worthwhile gain and tolerable cost, queue delay, defect severity and user-facing performance limits before running. Choose a workload with the product's request mix, concurrency and resource limits. Check correctness, completions and timeouts alongside tail latency. Higher engineering throughput cannot compensate for missing required evidence or a failed product budget.

If queue age and rechecks climb while accepted throughput stalls, hold new admissions to that queue, drain or repair the bottleneck, then retry at the last sustainable limit. A missing required result or a failing combined candidate stays blocked. Give expensive investigations a separate budget. Return the highest **tested** sustainable concurrency, evidence and uncertainty. If no level qualifies, keep the incumbent and identify the next experiment. The experiment grants no new merge or deployment permissions.

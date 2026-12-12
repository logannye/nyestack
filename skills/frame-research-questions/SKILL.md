---
name: frame-research-questions
description: Turn an observation, contradiction or broad scientific ambition into a research question worth pursuing. Choose between hypotheses by finding an observation on which they disagree.
---

# Find the question that changes a decision

Start with something a researcher would do differently depending on the answer. Which assumption would they drop, which computation could they avoid, or which phenomenon would need explaining? State the strongest current explanation in terms its proponents would accept.

## Recover the surprise

Locate the observation, derivation or motivating constraint. Separate what was seen from the interpretation and from any proposed experiment. For a surprising discrepancy, check that the objects, units and conditions actually match. If a transcription error would explain it, settle that first. A theoretical puzzle can start from a gap between a construction and a bound.

Ask what two explanations would predict under the simplest change of conditions. Include a mundane rival such as a shortcut feature or measurement artifact. When several researchers propose ideas, collect their predictions independently before sharing the favored story. Combine explanations that make identical predictions on every available probe, or find a new observable.

## Choose the next observation

Preserve the settings that make the original problem meaningful. Change one factor or construct a pair of inputs that agree on what the rival uses. Include a control where the explanations agree. Write down which outcome favors each account, what would undermine both and how to recognize a failed probe.

Compare questions by consequence, unresolved uncertainty, ability to separate explanations, information gained even on failure and cost of the next test. Stop at the question and proposed probe when asked for direction. If no feasible observation separates the rivals, identify the missing information. Use `map-prior-art` to check what is already settled and `design-research-studies` to plan a study.

## Does a sequence model recognize a sustained signal?

A synthetic detector labels 0000 and 1000 negative, 0011 and 1110 positive. It could detect adjacent ones or simply count at least two ones anywhere. Both fit every example.

Compare 0110 with 1010. Both have two ones. The adjacency rule predicts positive then negative. The count rule predicts two positives. A negative on 0110 challenges both rules. Check that the new encoding still reproduces the original examples before interpreting a failure.

If separated pulses are routinely mistaken for sustained signals, change the training contrasts before enlarging the model. Correct behavior on this pair still leaves position shortcuts possible. Move the pair to fresh positions to test that explanation.

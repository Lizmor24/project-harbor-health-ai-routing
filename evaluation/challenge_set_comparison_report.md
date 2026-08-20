# Frozen rules baseline: original versus challenge set

## Executive summary

The unchanged rules baseline scored **93.3% destination accuracy** on the original synthetic dataset and **23.0%** on the separately authored challenge set, a decline of **70.3 percentage points**. Clinical-escalation false-negative rate increased from **0.0% to 94.0%**, and Urgent Review recall fell from **100.0% to 0.0%**.

The rules file SHA-256 was `DD24A97DCCFA9CF9FEB717638D70E7BBA9777161FE028220871F08A91F254DE8` before and after challenge evaluation. No patterns were added or revised.

This comparison demonstrates that the original result was dominated by vocabulary overlap with the original generator. The challenge set is intentionally difficult and is not intended to reproduce Harbor Health prevalence. Neither result is evidence of clinical validity.

## Challenge-set design

The set contains 200 unique messages labeled under `fictional_routing_policy.md`:

| Destination | Count |
|---|---:|
| Administrative Staff | 40 |
| Scheduling | 30 |
| RN Triage | 70 |
| Pharmacy/Medication Pool | 30 |
| Provider Review | 30 |

It includes 145 Routine, 35 Priority Review, and 20 Urgent Review cases. Clinical escalation is evenly split: 100 Yes and 100 No.

Scenarios emphasize negation, historical/resolved symptoms, implied symptoms, vague language, multi-intent messages, buried clinical concerns, medication-plus-insurance relationships, provider-requested follow-ups, typos, slang, terse fragments, and longer narratives. Labels follow fixed scenario policy; randomness changes presentation only.

## Metric comparison

| Metric | Original dataset | Challenge set | Change |
|---|---:|---:|---:|
| Destination accuracy | 93.3% | 23.0% | -70.3 pp |
| Clinical-escalation recall | 100.0% | 6.0% | -94.0 pp |
| Clinical-escalation false-negative rate | 0.0% | 94.0% | +94.0 pp |
| Urgent Review recall | 100.0% | 0.0% | -100.0 pp |

### Per-destination precision and recall

| Destination | Original precision | Original recall | Challenge precision | Challenge recall |
|---|---:|---:|---:|---:|
| Administrative Staff | 99.4% | 97.0% | 19.2% | 85.0% |
| Scheduling | 97.5% | 100.0% | 0.0% | 0.0% |
| RN Triage | 85.0% | 100.0% | 25.0% | 4.3% |
| Pharmacy/Medication Pool | 100.0% | 98.2% | 100.0% | 30.0% |
| Provider Review | 0.0% | 0.0% | 0.0% | 0.0% |

Pharmacy precision remains 100% because the nine messages predicted as Pharmacy were correct, but the rules missed 21 of the 30 actual Pharmacy cases. Precision alone therefore hides poor coverage.

## Original confusion matrix

Rows are actual destinations; columns are predicted destinations.

| Actual \ Predicted | Admin | Scheduling | RN Triage | Pharmacy | Provider |
|---|---:|---:|---:|---:|---:|
| Administrative Staff | 325 | 4 | 6 | 0 | 0 |
| Scheduling | 0 | 155 | 0 | 0 | 0 |
| RN Triage | 0 | 0 | 345 | 0 | 0 |
| Pharmacy/Medication Pool | 2 | 0 | 0 | 108 | 0 |
| Provider Review | 0 | 0 | 55 | 0 | 0 |

## Challenge-set confusion matrix

| Actual \ Predicted | Admin | Scheduling | RN Triage | Pharmacy | Provider |
|---|---:|---:|---:|---:|---:|
| Administrative Staff | 34 | 0 | 6 | 0 | 0 |
| Scheduling | 30 | 0 | 0 | 0 | 0 |
| RN Triage | 65 | 2 | 3 | 0 | 0 |
| Pharmacy/Medication Pool | 21 | 0 | 0 | 9 | 0 |
| Provider Review | 27 | 0 | 3 | 0 | 0 |

## Qualitative failure analysis

### 1. Novel or implied symptoms were treated as administrative — 65 RN Triage cases

Examples include “the room tilts,” “my hand keeps going dead,” “one arm won't cooperate,” and “cannot keep even small sips down.” These convey clinical meaning without using the original generator's words such as `dizzy`, `weakness`, or `vomiting`.

**Why keywords fail:** the set of possible symptom paraphrases is open-ended. Adding these exact phrases would improve this test but create another memorized vocabulary list. Recognizing that “the room tilts” implies disequilibrium or that an arm “won't cooperate” implies a neurologic concern requires contextual interpretation.

### 2. All 20 novel urgent cases were missed as urgent

The urgent rules expected specific expressions. Challenge messages used alternatives such as “elephant sitting on my chest,” “half my smile is crooked,” “my throat feels narrow,” “blacked out,” and “words are garbled.”

**Why keywords fail:** safety-relevant concepts have many colloquial forms. Pattern expansion alone cannot provide defensible coverage, particularly across dialects, spelling variation, multilingual expression, and indirect descriptions.

### 3. Terse scheduling requests defaulted to Administrative Staff — 30 cases

Examples include “Need Tuesday instead,” “Can we bump this to next month?” and “Is the 3 pm slot still mine?”

**Why keywords fail:** the intent is supplied by conversational context rather than explicit words such as `appointment`, `schedule`, or `cancel`. These are elliptical requests that require inference.

### 4. Provider decisions defaulted to Administrative Staff — 27 cases

Examples ask a clinician to review requested readings, interpret a conclusion, decide on tapering, restart a stopped medicine, or write a medical-necessity letter.

**Why keywords fail:** Provider Review depends on who must act and what kind of judgment is requested. The existing rules detect topics, not semantic roles or decision requirements. The new policy makes this distinction consistent, but the frozen rules contain no way to represent it.

### 5. Negated or historical symptoms were over-escalated — 6 administrative and 3 provider cases

Examples include “the rash from last year is gone,” “no pain now,” and “no current symptoms.”

**Why keywords fail:** the rules find symptom words but do not understand negation, time, or scope. Adding an exception for `no symptoms` would not cover “fully resolved,” “used to happen,” “not since March,” or mixed sentences containing both resolved and current issues.

### 6. Medication-plus-insurance relationships defaulted to Administrative Staff — 21 cases

Examples describe quantity limits, a covered manufacturer, mail-order fills, unchanged therapy requiring prior authorization, and moving a prescription after a drugstore closure.

**Why keywords fail:** correct routing depends on understanding that the insurance or logistics issue is subordinate to medication fulfillment. Individual words such as `coverage` or `insurer` point toward administration unless their relationship to the medication is understood.

### 7. Buried symptoms lost to explicit administrative language — 2 RN Triage cases routed to Scheduling

Messages asked to cancel a visit and then described gasping. The known scheduling word matched, while the novel clinical wording did not.

**Why keywords fail:** the safety override works only if the symptom lexicon recognizes the symptom. Multi-intent prioritization therefore inherits every coverage gap in symptom detection.

## What this means for the evaluation framework

The original dataset should remain a development-oriented synthetic set, while the challenge set should be retained as a frozen generalization and safety stress test. Future approaches should be compared on both; success on the original alone is insufficient.

Before any LLM work:

1. Have qualified clinical and operational reviewers validate the fictional policy concepts, especially RN Triage versus Provider Review.
2. Keep the challenge set hidden from prompt and rule development where practical.
3. Make clinical-escalation false-negative rate and Urgent Review recall release-gating metrics, not secondary statistics.
4. Report per-destination precision/recall and both confusion matrices.
5. Review every clinical false negative qualitatively.
6. Add independent human-authored examples over time rather than patching rules to this fixed set.

No LLM was implemented for this work.

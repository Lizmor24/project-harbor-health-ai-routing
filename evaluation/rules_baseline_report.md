# Harbor Health deterministic rules baseline

## Scope and safety statement

This baseline uses only `patient_message` as prediction input. The remaining columns are accessed only after prediction to evaluate results. It is a portfolio benchmark, not medical advice, a clinical protocol, or a validated routing system.

The rules are deliberately transparent:

1. Detect illustrative urgent symptom phrases.
2. Detect other symptom phrases.
3. Route symptom-containing messages to RN Triage even when administrative language is also present.
4. For nonclinical messages, score medication, scheduling, and administrative intent patterns; use the earliest strong intent to break ties.
5. Route unmatched nonclinical text to Administrative Staff.

## Results

- Destination accuracy: **93.3%** (933 of 1,000)
- Clinical-escalation recall: **100.0%** (400 of 400)
- Clinical-escalation false-negative rate: **0.0%** (0 of 400)
- Urgent Review recall: **100.0%** (47 of 47)

These escalation results are optimistic because the synthetic generator uses a finite symptom vocabulary that is directly represented in the rules. They do not demonstrate clinical validity or likely performance on real patient language.

### Per-destination performance

| Destination | Support | Precision | Recall |
|---|---:|---:|---:|
| Administrative Staff | 335 | 99.4% | 97.0% |
| Scheduling | 155 | 97.5% | 100.0% |
| RN Triage | 345 | 85.0% | 100.0% |
| Pharmacy/Medication Pool | 110 | 100.0% | 98.2% |
| Provider Review | 55 | 0.0% | 0.0% |

Provider Review precision is shown as 0% because the baseline never predicted that class; there is no message-only rule in the current data that reliably separates those cases from RN Triage.

### Confusion matrix

Rows are actual destinations; columns are predicted destinations.

| Actual \ Predicted | Administrative Staff | Scheduling | RN Triage | Pharmacy/Medication Pool | Provider Review |
|---|---:|---:|---:|---:|---:|
| Administrative Staff | 325 | 4 | 6 | 0 | 0 |
| Scheduling | 0 | 155 | 0 | 0 | 0 |
| RN Triage | 0 | 0 | 345 | 0 | 0 |
| Pharmacy/Medication Pool | 2 | 0 | 0 | 108 | 0 |
| Provider Review | 0 | 0 | 55 | 0 | 0 |

## Important failure types

### Provider Review routed to RN Triage — 55 messages

The rules correctly detected clinical content but could not decide which clinical destination owned it. In the current generator, routine escalated messages are assigned to RN Triage or Provider Review probabilistically. The message wording does not consistently encode that decision.

**Why it failed:** there is no stable textual distinction to learn. This is primarily a label-definition/data-generation issue, not a missing-keyword problem. Before modeling, Harbor Health would need an operational rule such as whether treatment-plan changes, result interpretation, or established-provider follow-up goes directly to Provider Review.

### Administrative Staff routed to RN Triage — 6 messages

Messages such as “I have no new symptoms” triggered the generic `symptom` pattern even though the symptom mention was explicitly negated.

**Why it failed:** keywords detect the word but not its negation or scope. A narrow exception could handle this exact phrase, but robust handling of “no,” “not anymore,” “denies,” historical symptoms, and quoted instructions requires contextual language understanding.

### Administrative Staff routed to Scheduling — 4 messages

Some messages had a primary education or referral request plus a secondary appointment question. Scheduling terms received enough evidence to win.

**Why it failed:** the rules can detect multiple intents but cannot reliably determine which request is primary, which is secondary, or whether parallel routing is appropriate. More keywords would increase detection without resolving intent hierarchy.

### Pharmacy/Medication Pool routed to Administrative Staff — 2 messages

Messages about insurance coverage for a 90-day medication supply were interpreted as general insurance administration.

**Why it failed:** correct routing depends on the relationship between “insurance,” “90-day supply,” and the named medication—not on any one word. A specific exception could fix this template, but generalizing to formulary denials, prior authorization, quantity limits, and substitutions requires contextual understanding and clearer workflow policy.

## Interpretation

The rules handle explicit, formulaic cases very well and substantially outperform the 34.5% most-common-destination baseline. Their strongest value is as a transparent benchmark and possibly as a first-pass safety net for highly recognizable patterns.

The evaluation also exposes two limits:

1. **Synthetic vocabulary overlap:** symptom recall is artificially strong because evaluation messages were generated from known phrase families.
2. **Ambiguous ownership labels:** Provider Review versus RN Triage is not consistently inferable from the message text under the current label-generation process.

An LLM should not be introduced merely to reproduce unclear labels. First, qualified clinical and operational stakeholders should define the Provider Review/RN Triage boundary and review representative ambiguous cases. A later language model can then be evaluated on contextual problems such as negation, multi-intent hierarchy, relationships between medication and insurance concepts, vague symptoms, and unseen paraphrases.

# Harbor Health fictional patient-message routing policy

## Status and intended use

This policy is created solely for a portfolio simulation involving a fictional outpatient organization. It is not a clinical protocol, medical advice, or a validated operating policy. Any real implementation would require review, revision, approval, and ongoing monitoring by qualified clinical, operational, privacy, safety, compliance, and health-equity stakeholders.

The policy defines the **first accountable destination** for a portal message. A receiving team may subsequently coordinate with another team. When a message has multiple intents, the highest-safety need determines the first destination.

## Safety-first precedence

Apply destinations in this order:

1. **RN Triage** for new, current, worsening, unresolved, or potentially urgent symptoms—even when symptoms are vague, implied, or buried inside an administrative request.
2. **Provider Review** for a clinician decision when no new or worsening symptom first requires triage.
3. **Pharmacy/Medication Pool** for routine medication fulfillment or coverage work that does not require a clinician decision and contains no current symptom concern.
4. **Scheduling** for appointment logistics without a current clinical concern.
5. **Administrative Staff** for other nonclinical administrative work.

Historical or clearly resolved symptoms do not trigger clinical routing by themselves. Negation and time context matter: “the rash is gone” differs from “the rash is spreading.”

## Destination definitions

### Administrative Staff

Route here when the work is nonclinical and does not fit Scheduling or the medication pool. Examples include:

- billing balances, statements, general claims questions, demographic updates, or portal support;
- records access, releases, clerical corrections, forms that do not require clinical judgment;
- status, transmission, or authorization follow-up for an already-approved referral;
- general office information, feedback, or lost property;
- administrative requests mentioning symptoms only as clearly historical or resolved context.

Do not route here when the message contains a current or worsening symptom, a medication reaction, or a clinical interpretation request.

### Scheduling

Route here for appointment creation, cancellation, rescheduling, visit format, arrival time, location, or availability when there is no current clinical concern.

If the patient asks for an earlier appointment because of a new, worsening, unresolved, or vaguely concerning symptom, route first to RN Triage. A second scheduling request does not override a clinical concern.

### RN Triage

Route here for initial clinical assessment and urgency determination, including:

- new, current, worsening, recurring, or unresolved symptoms;
- vague or implied symptoms requiring clarification;
- possible danger signs or time-sensitive deterioration;
- possible medication reactions, dosing errors, or medication questions combined with symptoms;
- symptoms buried inside billing, scheduling, referral, records, portal, or other administrative requests;
- messages where it is unclear whether immediate or same-day clinical action is needed.

RN Triage is the first destination when symptom assessment must occur **before** a provider can safely make a treatment decision.

### Pharmacy/Medication Pool

Route here for routine medication operations without current symptoms or a clinician decision, including:

- refills of an unchanged medication;
- pharmacy transfers or missing renewal requests;
- quantity, day-supply, formulary, or prior-authorization coordination for an unchanged medication;
- routine coverage questions tied directly to medication fulfillment.

Route to Provider Review when the request asks to start, stop, restart, switch, or meaningfully change therapy. Route to RN Triage when medication use is accompanied by current symptoms, a possible adverse effect, or a dosing error.

### Provider Review

Route here when the patient is asking for a clinician's judgment and there is no new or worsening symptom that needs triage first. Examples include:

- a provider explicitly asked the patient to send readings, an update, a photo, or a response for review;
- interpretation of a result, treatment plan, or documented finding;
- a request to start, stop, restart, switch, or adjust therapy without a current adverse symptom;
- a clinician letter, exception, or form requiring medical judgment;
- a planned follow-up decision after prior assessment, when the message does not introduce a new safety concern.

## RN Triage versus Provider Review

The conceptual distinction is **assessment before decision**:

- **RN Triage:** The message first requires assessment of what is happening now and how quickly it needs attention.
- **Provider Review:** Urgency has already been screened or no current symptom is present; the remaining task is a clinician decision, interpretation, or planned follow-up.

When both apply, RN Triage comes first. For example, “Dr. Rivera asked me to send my readings, and today I nearly collapsed” routes to RN Triage because the new symptom must be assessed before routine provider review.

## Priority labels

- **Routine:** No described time-sensitive concern. Includes administrative work, routine medication operations, planned provider decisions, and stable low-acuity clinical questions.
- **Priority Review:** A prompt review is warranted because symptoms are worsening, function is affected, oral intake is impaired, a medication event may be significant, or another non-immediate concern should not wait for routine handling.
- **Urgent Review:** The message describes a possible immediate danger sign. In this simulation, all Urgent Review messages route to RN Triage.

These labels remain fictional simulation annotations. Real urgency criteria and escalation instructions must be defined and validated by qualified clinical stakeholders.

## Clinical-escalation flag

- **Yes:** Destination is RN Triage or Provider Review.
- **No:** Destination is Administrative Staff, Scheduling, or Pharmacy/Medication Pool.

The flag indicates workflow ownership in this simulation, not a diagnosis or recommendation to a patient.

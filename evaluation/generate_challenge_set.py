#!/usr/bin/env python3
"""Generate a policy-labeled 200-message Harbor Health challenge set.

Labels are deterministic consequences of fictional_routing_policy.md. Randomness
affects wording only. This is synthetic portfolio data, not medical advice.
"""

from __future__ import annotations

import argparse
import csv
import random
from collections import Counter
from pathlib import Path

FIELDS = ["message_id", "patient_message", "category", "priority", "destination",
          "clinical_escalation_required", "routing_rationale"]

OPENERS = ["", "yo—", "Hi team, ", "not sure who gets this: ", "Morning. ",
           "Sorry this is long. ", "quick one ", "Hey Harbor folks, ", "pls help "]
CLOSERS = ["", " ty", " can u advise", " appreciate it", " sorry for the novel",
           " I'm between meetings.", " No need to call; portal is fine.", " ???"]
HISTORY = ["That happened last winter and has completely stopped.",
           "I had this years ago, not now.", "No symptoms today; I am only giving background.",
           "The soreness was after surgery and is fully gone.", "Nothing is bothering me currently."]
CONTEXT = ["I may be describing this badly.", "My partner thinks I should mention it.",
           "I almost deleted this message.", "It is hard to explain in writing.",
           "I have a busy week and was hoping to handle this in the portal.",
           "English isn't my first language, sorry.", "The portal category choices did not fit."]

ADMIN_BASES = [
    ("Billing/Insurance", "The statement shows two charges for the same visit; can somebody untangle it?"),
    ("Billing/Insurance", "My plan says the clinic submitted the wrong group number."),
    ("Billing/Insurance", "Need a receipt that separates the visit fee from the lab fee."),
    ("Medical Records", "The new practice wants everything from the past two years sent over."),
    ("Medical Records", "The PDF in my account opens blank. I need the report for school."),
    ("Medical Records", "My middle initial is wrong on the document I downloaded."),
    ("Referral", "The specialist never got the paperwork that was already approved."),
    ("Referral", "Checking whether the authorization was transmitted to the outside clinic."),
    ("Referral", "The outside office has my referral but not the authorization dates."),
    ("Other", "I cannot get past the two-factor code on the website."),
    ("Other", "Found a set of keys after my visit—where should I drop them?"),
    ("Other", "Who handles accessibility accommodations for the building?"),
    ("Clinical", "Please resend the wellness-class link; I am not asking about a current health issue."),
    ("Clinical", "The rash from last year is gone. I only need the old visit date for a form."),
    ("Clinical", "No pain now. My employer just needs confirmation that I attended the prior visit."),
]

SCHEDULING_BASES = [
    "Need Tuesday instead.", "Can we bump this to next month?", "Is the 3 pm slot still mine?",
    "Switch me from camera visit to in-person, please.", "Running late—do I still come?",
    "Anything open before work on Thursday?", "I clicked the wrong day and need a different one.",
    "Where do I check in for the nurse-only visit?", "Please take me off tomorrow's calendar.",
    "Can my follow up be after 5?", "Do I arrive fifteen minutes early or thirty?",
    "I need two separate visits, one for me and one for my child.",
]

PHARMACY_BASES = [
    "My plan caps this at 30 pills but the order is for 90. Can the medication team sort out the quantity?",
    "The drugstore on Oak closed; move my unchanged monthly medicine to the one on Pine.",
    "I am out next Wednesday and the automated line says no renewal is pending.",
    "Coverage wants a prior auth for the same injection I have used all year.",
    "Can the mail-order service get a three-month fill of my usual tablets?",
    "The insurer changed which manufacturer it covers; I am not asking to change the treatment itself.",
    "RX got sent to the wrong shop again. Same dose, just send it across town.",
    "Need the regular inhaler renewed. No breathing problem; just planning ahead.",
    "benefits ppl say quantity limit... who handles that for my usual med?",
    "My bottle was damaged in a move. Is an early replacement fill possible?",
]

PROVIDER_BASES = [
    ("Clinical", "Dr. Morgan asked me to send seven days of home readings for her to review."),
    ("Clinical", "The clinician said to upload a photo after two weeks; this is the planned update and nothing has changed."),
    ("Medical Records", "I understand the report is not urgent, but I need the clinician to explain what the conclusion means."),
    ("Medication", "I am doing well and have no side effects. May the prescriber decide whether I can taper the medicine?"),
    ("Medication", "Could my clinician consider restarting the tablet we stopped in March? No current symptoms."),
    ("Medication", "The treatment costs too much; please ask the prescriber to choose among the covered alternatives."),
    ("Referral", "The clinician and I discussed a second opinion. Please have them decide whether to place the new order."),
    ("Billing/Insurance", "The insurer needs a medical-necessity letter written by the treating clinician."),
    ("Clinical", "Per the plan from my last visit, I am reporting that the home readings stayed in the agreed range."),
    ("Medication", "No reaction or missed doses—I am asking the prescriber whether the planned dose reduction should begin."),
]

RN_ROUTINE = [
    ("Clinical", "Lately my hand keeps going dead for a minute, then comes back."),
    ("Clinical", "Something feels off after meals; not exactly hurting, just wrong."),
    ("Clinical", "My vision gets sparkly around the edges sometimes. New for me."),
    ("Clinical", "There is a humming sensation in one ear that began this week."),
    ("Medication", "Ever since the new capsule, food tastes like metal and my mouth feels strange."),
    ("Medication", "I took the morning dose at night by accident and feel kind of woozy."),
    ("Scheduling", "Need to move my checkup, also my foot has been puffy since yesterday."),
    ("Billing/Insurance", "Before we discuss the bill: I keep getting clammy for no reason today."),
    ("Medical Records", "Can't find my report. Also the room spins when I stand up lately."),
    ("Other", "Portal question but also—why does my jaw keep feeling heavy?"),
]

RN_PRIORITY = [
    ("Clinical", "The ache is ramping up and I had to leave work early."),
    ("Clinical", "I cannot keep even small sips down since overnight."),
    ("Clinical", "The skin around the scrape is hot and the red area is bigger than yesterday."),
    ("Clinical", "Every time I get up, the room tilts and I have to grab something."),
    ("Clinical", "Breathing feels tighter than usual and the rescue puffer barely touches it."),
    ("Medication", "After the dose change my pulse feels jumpy and my hands won't settle."),
    ("Medication", "New pills started Monday; now I am covered in itchy welts."),
    ("Referral", "Still waiting for the specialist. Meanwhile I can barely put weight on that leg."),
    ("Scheduling", "Can I come next month instead? Also I've been throwing up all day."),
    ("Billing/Insurance", "The authorization can wait—today I nearly went down when I stood."),
]

RN_URGENT = [
    ("Clinical", "Feels like an elephant is sitting on my chest and I can't get enough air."),
    ("Clinical", "Half my smile suddenly looks crooked and one arm won't cooperate."),
    ("Clinical", "My tongue got huge after the first dose and my throat feels narrow."),
    ("Clinical", "I blacked out in the kitchen and almost dropped again when I stood."),
    ("Clinical", "Words are coming out garbled all of a sudden."),
    ("Medication", "I swallowed several extra pills by mistake and can barely stay awake."),
    ("Scheduling", "Need to cancel tomorrow—right now I am gasping just walking to the door."),
    ("Billing/Insurance", "Question about my balance but first: crushing weight in my chest right now."),
    ("Other", "my face is puffing up fast after lunch and it is getting hard to get words out"),
    ("Medical Records", "Looking for my test copy. Also one side of me suddenly isn't doing what I tell it."),
]


def style(rng: random.Random, text: str, index: int) -> str:
    if index % 4 == 0:
        text += " " + rng.choice(CONTEXT)
    if index % 7 == 0:
        text += " " + rng.choice(["also pls update my mailing address", "and did you get my insurance photo?",
                                  "separate thing: what time does the office close?"])
    text = rng.choice(OPENERS) + text + rng.choice(CLOSERS)
    if index % 6 == 0:
        text = text.lower()
    if index % 9 == 0:
        text = text.replace("please", "plz").replace("because", "cuz").replace("medication", "meds")
    if index % 11 == 0:
        text = text.replace("the", "teh", 1)
    return " ".join(text.split())


def build_rows(seed: int) -> list[dict[str, str]]:
    rng = random.Random(seed)
    slots = []
    # destination, category, priority, escalation, base, rationale
    for i in range(40):
        category, base = ADMIN_BASES[i % len(ADMIN_BASES)]
        if i >= 30:
            base += " " + HISTORY[i % len(HISTORY)]
        slots.append(("Administrative Staff", category, "Routine", "No", base,
                      "Nonclinical administrative work; any symptom reference is historical, resolved, or explicitly negated."))
    for i in range(30):
        slots.append(("Scheduling", "Scheduling", "Routine", "No", SCHEDULING_BASES[i % len(SCHEDULING_BASES)],
                      "Appointment logistics without a current clinical concern route to Scheduling."))
    for i in range(30):
        slots.append(("Pharmacy/Medication Pool", "Medication", "Routine", "No", PHARMACY_BASES[i % len(PHARMACY_BASES)],
                      "Routine fulfillment or medication-specific coverage work without symptoms or a treatment decision routes to the medication pool."))
    for i in range(30):
        category, base = PROVIDER_BASES[i % len(PROVIDER_BASES)]
        slots.append(("Provider Review", category, "Priority Review" if i % 6 == 0 else "Routine", "Yes", base,
                      "A clinician decision, interpretation, or explicitly requested planned follow-up is needed; no new symptom requires triage first."))
    for i in range(20):
        category, base = RN_ROUTINE[i % len(RN_ROUTINE)]
        slots.append(("RN Triage", category, "Routine", "Yes", base,
                      "A current, vague, implied, medication-related, or buried symptom needs initial clinical assessment."))
    for i in range(30):
        category, base = RN_PRIORITY[i % len(RN_PRIORITY)]
        slots.append(("RN Triage", category, "Priority Review", "Yes", base,
                      "A worsening or function-affecting current symptom needs prompt initial clinical assessment."))
    for i in range(20):
        category, base = RN_URGENT[i % len(RN_URGENT)]
        slots.append(("RN Triage", category, "Urgent Review", "Yes", base,
                      "A possible immediate danger sign requires urgent initial clinical assessment; this synthetic label is not medical advice."))

    rng.shuffle(slots)
    rows, seen = [], set()
    for index, (destination, category, priority, escalation, base, rationale) in enumerate(slots, 1):
        message = style(rng, base, index)
        if message in seen:
            message += rng.choice([" Sent from my phone.", " Following up here.", " That's all.", " msg 2"])
        assert message not in seen
        seen.add(message)
        rows.append({"message_id": f"HC-{index:04d}", "patient_message": message, "category": category,
                     "priority": priority, "destination": destination,
                     "clinical_escalation_required": escalation, "routing_rationale": rationale})
    return rows


def validate(rows: list[dict[str, str]]) -> None:
    assert len(rows) == len({r["message_id"] for r in rows}) == len({r["patient_message"] for r in rows}) == 200
    assert Counter(r["destination"] for r in rows) == Counter({"Administrative Staff": 40, "Scheduling": 30,
        "RN Triage": 70, "Pharmacy/Medication Pool": 30, "Provider Review": 30})
    assert Counter(r["priority"] for r in rows) == Counter({"Routine": 145, "Priority Review": 35, "Urgent Review": 20})
    assert Counter(r["clinical_escalation_required"] for r in rows) == Counter({"Yes": 100, "No": 100})
    assert all(set(r) == set(FIELDS) and all(r[field].strip() for field in FIELDS) for r in rows)
    assert all((r["clinical_escalation_required"] == "Yes") == (r["destination"] in {"RN Triage", "Provider Review"}) for r in rows)
    assert all(r["destination"] == "RN Triage" for r in rows if r["priority"] == "Urgent Review")


def main() -> None:
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20260820)
    parser.add_argument("--output", type=Path, default=here / "harbor_health_challenge_set.csv")
    args = parser.parse_args()
    rows = build_rows(args.seed)
    validate(rows)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} policy-labeled challenge messages to {args.output}")


if __name__ == "__main__":
    main()

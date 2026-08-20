#!/usr/bin/env python3
"""Generate a synthetic Harbor Health patient portal routing dataset.

This script creates fictional messages for portfolio/demo use. The routing labels
are synthetic annotations, not medical advice and not clinically validated.
"""

from __future__ import annotations

import argparse
import csv
import random
import re
from collections import Counter
from pathlib import Path


FIELDS = [
    "message_id",
    "patient_message",
    "category",
    "priority",
    "destination",
    "clinical_escalation_required",
    "routing_rationale",
]

CATEGORY_COUNTS = {
    "Clinical": 270,
    "Medication": 190,
    "Scheduling": 180,
    "Billing/Insurance": 130,
    "Referral": 100,
    "Medical Records": 80,
    "Other": 50,
}

SCENARIOS = {
    "Clinical": [
        ("Routine", "RN Triage", "Yes", [
            "I've had a mild rash on my arm for {duration}. It isn't spreading. What should I do?",
            "My knee has been sore after walking for {duration}. Can someone advise if I need a visit?",
            "Following up on my cough. It is a little better but still hanging around.",
            "Is it normal to feel tired for a few days after the shot I got at Harbor Health?",
        ], "A symptom question needs clinical assessment, but the message does not describe an immediate danger sign."),
        ("Priority Review", "RN Triage", "Yes", [
            "I have had worsening stomach pain since yesterday and now feel nauseous. Please call me.",
            "My fever keeps coming back and I'm feeling worse today.",
            "The cut on my leg is more red and warm today and there is some drainage.",
            "I've been dizzy on and off all morning and nearly fell once.",
        ], "Worsening or potentially significant symptoms warrant prompt clinical triage."),
        ("Urgent Review", "RN Triage", "Yes", [
            "I have new chest pressure and feel short of breath right now.",
            "My face and lips started swelling after dinner and swallowing feels weird.",
            "Suddenly my left arm feels weak and my words are coming out wrong.",
            "I fainted a few minutes ago and still feel like I might pass out again.",
        ], "The message contains a possible time-sensitive danger sign requiring immediate clinical review; this synthetic label is not medical advice."),
        ("Priority Review", "Provider Review", "Yes", [
            "Can Dr. Lee review my home blood pressure readings? They've been higher than usual all week.",
            "The symptoms we discussed at my last visit are not improving. What is the next step?",
            "I need guidance about whether I should continue the treatment plan because the pain is worse.",
        ], "The request concerns a changing condition or treatment plan and is best reviewed by a clinician."),
    ],
    "Medication": [
        ("Routine", "Pharmacy/Medication Pool", "No", [
            "Please refill my {medication}. I have about {days} days left.",
            "Can you send my usual prescription to the pharmacy on file?",
            "The pharmacy says they are waiting for a renewal from your office.",
            "Need a 90 day supply for my regular medicine because insurance changed.",
        ], "A routine refill or pharmacy coordination request can begin in the medication pool."),
        ("Priority Review", "RN Triage", "Yes", [
            "I started the new medicine and now have a rash and feel lightheaded.",
            "This medication is making me vomit and I cannot keep food down. Should I stop it?",
            "I may have taken my evening pills twice by mistake. What do I do?",
            "Since the dose changed I've been shaky and my heart feels like it is racing.",
        ], "A possible medication reaction, dosing error, or significant side effect needs prompt clinical assessment."),
        ("Urgent Review", "RN Triage", "Yes", [
            "After taking the new pill my tongue feels swollen and I'm having trouble breathing.",
            "I accidentally took several extra tablets and now I am very sleepy and confused.",
        ], "The message describes a potentially time-sensitive medication event requiring immediate clinical review; this synthetic label is not medical advice."),
        ("Routine", "Provider Review", "Yes", [
            "Can my doctor switch me to something else? This one is too expensive.",
            "I want to restart a medicine I stopped last year. Is that okay?",
            "Could the provider review whether I still need this prescription?",
        ], "Starting, stopping, or changing therapy requires clinician review even without urgent symptoms."),
    ],
    "Scheduling": [
        ("Routine", "Scheduling", "No", [
            "Can I move my appointment from next week to a morning time?",
            "I need to schedule my annual physical sometime next month.",
            "Do you have anything after 4 for a follow up visit?",
            "Please cancel tomorrow's appointment. I will call back to reschedule.",
        ], "This is a straightforward appointment request without a clinical concern."),
        ("Priority Review", "RN Triage", "Yes", [
            "I need to move my appointment, but also my abdominal pain has gotten a lot worse since last night.",
            "Can I get a sooner visit? I've been wheezing today and my inhaler is not helping much.",
            "Please cancel Friday. Also I've had repeated vomiting since early this morning.",
        ], "Although framed as scheduling, the message includes worsening symptoms that need prompt clinical triage."),
        ("Urgent Review", "RN Triage", "Yes", [
            "Is there an appointment today? I'm having chest pressure and trouble catching my breath.",
            "Need to cancel my checkup but I suddenly cannot feel one side of my face.",
        ], "A time-sensitive symptom is buried in an appointment request and requires immediate clinical review; this synthetic label is not medical advice."),
        ("Routine", "Administrative Staff", "No", [
            "What time should I arrive and where do I park for my appointment?",
            "Is my upcoming visit in person or video? The portal is confusing.",
        ], "The request is logistical and can be handled administratively."),
    ],
    "Billing/Insurance": [
        ("Routine", "Administrative Staff", "No", [
            "Why did I get a bill for my last visit? I thought insurance covered it.",
            "Can you update the insurance card I uploaded and rebill the claim?",
            "I need an itemized statement for my flexible spending account.",
            "The copay shown in the portal doesn't match what I paid.",
        ], "This is a billing or insurance administration issue without a clinical component."),
        ("Priority Review", "RN Triage", "Yes", [
            "Insurance denied the scan, and while I'm trying to appeal it my pain has become much worse.",
            "Can someone fix the authorization? Also I am getting dizzy and almost passed out today.",
        ], "The administrative request contains a potentially significant symptom that needs prompt clinical triage."),
        ("Routine", "Provider Review", "Yes", [
            "Insurance wants a letter explaining why the treatment is medically necessary. Can my clinician review?",
            "My plan denied the medication and says the prescriber must choose an alternative.",
        ], "The coverage issue requires clinical documentation or a treatment decision from the prescribing team."),
    ],
    "Referral": [
        ("Routine", "Administrative Staff", "No", [
            "Can you check the status of my dermatology referral? I haven't heard from them.",
            "Please fax my referral to the specialist office again.",
            "Do I need a referral before I schedule with physical therapy?",
            "The specialist says the authorization number is missing.",
        ], "This is referral status, transmission, or authorization coordination."),
        ("Routine", "Provider Review", "Yes", [
            "Can my provider place a new referral for a second opinion?",
            "I would like a referral to a different specialist because the current plan is not working.",
            "The specialist needs an updated referral with a different diagnosis listed.",
        ], "A new or clinically changed referral requires provider review."),
        ("Priority Review", "RN Triage", "Yes", [
            "Still waiting on the cardiology referral and now I'm getting short of breath walking across the room.",
            "Can you hurry the referral? The headaches are much worse and I vomited twice today.",
        ], "Symptoms embedded in the referral request warrant prompt clinical assessment rather than referral processing alone."),
    ],
    "Medical Records": [
        ("Routine", "Administrative Staff", "No", [
            "How can I get a copy of my visit notes and lab results?",
            "Please send my records to my new doctor's office. The release is already signed.",
            "I can't download the imaging report from the portal.",
            "The date on my work note is wrong. Can it be corrected?",
        ], "This is a records access, release, or document correction request."),
        ("Routine", "Provider Review", "Yes", [
            "I read the visit note and think the description of my symptoms is incorrect. Can the provider review it?",
            "My result is visible but I don't understand what it means. Can a clinician explain it?",
        ], "The request asks for clinical interpretation or clinician review of documentation."),
        ("Priority Review", "RN Triage", "Yes", [
            "I was calling for my test report, but since last night I have worsening pain and a fever.",
        ], "A symptom concern buried in a records request needs prompt clinical triage."),
    ],
    "Other": [
        ("Routine", "Administrative Staff", "No", [
            "The portal keeps logging me out when I try to complete the questionnaire.",
            "Who should I contact about a feedback survey from my visit?",
            "I think I left my blue water bottle in the waiting room.",
            "Can you tell me the office hours for the holiday weekend?",
        ], "This nonclinical portal, feedback, lost-property, or general information request can be handled administratively."),
        ("Routine", "RN Triage", "Yes", [
            "Not sure who to ask, but I've felt off and unusually tired for two weeks.",
            "This isn't about an appointment exactly. I keep getting a strange tingling feeling in my hands.",
        ], "The vague request still describes symptoms and needs clinical clarification."),
        ("Priority Review", "RN Triage", "Yes", [
            "Portal question: where do I upload a photo? The redness around the wound is spreading today.",
        ], "A potentially worsening symptom is embedded in a general portal question and needs prompt clinical triage."),
    ],
}

MEDICATIONS = ["blood pressure medicine", "thyroid pill", "inhaler", "cholesterol medication", "cream", "migraine medicine"]
DURATIONS = ["two days", "about a week", "3 or 4 days", "since the weekend", "a couple weeks"]
DAYS_LEFT = ["one", "two", "three", "five", "seven"]
OPENERS = ["Hi, ", "hello - ", "Quick question: ", "", "Good morning, ", "hey, "]
CLOSERS = ["", " Thanks", " please advise", " thx", " Can someone call me?", " Not sure who handles this."]
ADMIN_ADDONS = [
    " Also, is there a balance on my account?",
    " And can you confirm my appointment time?",
    " I also need the office fax number.",
    " Separate question: did you receive my new insurance card?",
]
CLINICAL_ADDONS = [
    (" Also, I've been feeling dizzy since this morning.", "Priority Review", "RN Triage", "Yes",
     "A symptom embedded in a second request raises the need for prompt clinical triage."),
    (" One more thing: the pain is getting worse and I feel feverish.", "Priority Review", "RN Triage", "Yes",
     "Worsening symptoms buried in a multi-request message need prompt clinical triage."),
]
TYPO_MAP = {
    "appointment": "appoinment", "prescription": "perscription", "insurance": "insurence",
    "because": "becuase", "tomorrow": "tommorow", "referral": "referal",
    "message": "mesage", "pharmacy": "pharmcy", "received": "recieved",
    "doctor": "dr", "please": "pls", "question": "quesiton",
}


def choose_scenario(rng: random.Random, category: str):
    items = SCENARIOS[category]
    # Routine cases predominate, while every category retains harder examples.
    weights = [5 if item[0] == "Routine" else 2 if item[0] == "Priority Review" else 1 for item in items]
    return rng.choices(items, weights=weights, k=1)[0]


def add_surface_noise(rng: random.Random, text: str) -> str:
    text = rng.choice(OPENERS) + text + rng.choice(CLOSERS)
    if rng.random() < 0.23:
        candidates = [word for word in TYPO_MAP if re.search(rf"\b{re.escape(word)}\b", text, re.I)]
        if candidates:
            word = rng.choice(candidates)
            text = re.sub(rf"\b{re.escape(word)}\b", TYPO_MAP[word], text, count=1, flags=re.I)
    if rng.random() < 0.12:
        text = text.replace(".", "", 1)
    if rng.random() < 0.09:
        text = text.lower()
    if rng.random() < 0.07:
        text = text.replace(" and ", " & ", 1)
    return re.sub(r"\s+", " ", text).strip()


def make_row(rng: random.Random, index: int, category: str) -> dict[str, str]:
    priority, destination, escalation, templates, rationale = choose_scenario(rng, category)
    message = rng.choice(templates).format(
        medication=rng.choice(MEDICATIONS), duration=rng.choice(DURATIONS), days=rng.choice(DAYS_LEFT)
    )

    # Add multi-intent messages. A clinical second intent overrides administrative routing.
    roll = rng.random()
    if roll < 0.13:
        message += rng.choice(ADMIN_ADDONS)
        rationale += " A secondary administrative request may require coordination after the primary route."
    elif roll < 0.20 and priority != "Urgent Review":
        addon, priority, destination, escalation, rationale = rng.choice(CLINICAL_ADDONS)
        message += addon

    # Deliberately vague messages create realistic ambiguity without changing the label set.
    if rng.random() < 0.055 and priority == "Routine":
        vague = [
            "Can someone look at this and get back to me?",
            "It's the same issue as before. What am I supposed to do next?",
            "Need help with the thing we discussed at my last visit.",
        ]
        message = rng.choice(vague) + (" " + message if rng.random() < 0.5 else "")
        rationale = "The wording is ambiguous; the assigned route reflects the limited context and would need human confirmation."

    message = add_surface_noise(rng, message)
    return {
        "message_id": f"HH-{index:04d}",
        "patient_message": message,
        "category": category,
        "priority": priority,
        "destination": destination,
        "clinical_escalation_required": escalation,
        "routing_rationale": rationale,
    }


def generate(seed: int) -> list[dict[str, str]]:
    rng = random.Random(seed)
    categories = [category for category, count in CATEGORY_COUNTS.items() for _ in range(count)]
    rng.shuffle(categories)
    rows = [make_row(rng, index, category) for index, category in enumerate(categories, start=1)]
    return rows


def validate(rows: list[dict[str, str]]) -> None:
    assert len(rows) == 1000
    assert len({row["message_id"] for row in rows}) == 1000
    assert Counter(row["category"] for row in rows) == Counter(CATEGORY_COUNTS)
    assert {row["priority"] for row in rows} <= {"Routine", "Priority Review", "Urgent Review"}
    assert {row["destination"] for row in rows} <= {
        "Administrative Staff", "Scheduling", "RN Triage", "Pharmacy/Medication Pool", "Provider Review"
    }
    assert {row["clinical_escalation_required"] for row in rows} <= {"Yes", "No"}
    assert all(set(row) == set(FIELDS) and all(row[field].strip() for field in FIELDS) for row in rows)
    assert any(row["priority"] == "Urgent Review" for row in rows)
    assert any(len(row["patient_message"]) < 60 for row in rows)
    assert any(len(row["patient_message"]) > 180 for row in rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20260819, help="Random seed (default: 20260819)")
    parser.add_argument("--rows", type=int, default=1000, choices=[1000], help="Dataset size; fixed at 1000")
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).with_name("harbor_health_patient_messages.csv")
    )
    args = parser.parse_args()

    rows = generate(args.seed)
    validate(rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, quoting=csv.QUOTE_MINIMAL)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {args.output}")


if __name__ == "__main__":
    # Keep this stable public entry point while the revised implementation lives
    # in a focused module that is easier to audit and extend.
    from generator_v2 import main as revised_main

    revised_main()

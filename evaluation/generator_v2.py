"""Revised synthetic message generator with enforced uniqueness and balance."""

from __future__ import annotations

import argparse
import csv
import random
import re
from collections import Counter
from pathlib import Path

FIELDS = ["message_id", "patient_message", "category", "priority", "destination",
          "clinical_escalation_required", "routing_rationale"]

# Exact targets: 1,000 rows, 400 (40%) clinical escalations, 600 non-escalations.
DESIGN = {
    "Clinical": [("Routine", "Yes", 100), ("Priority Review", "Yes", 105),
                 ("Urgent Review", "Yes", 35), ("Routine", "No", 30)],
    "Medication": [("Routine", "Yes", 40), ("Priority Review", "Yes", 32),
                   ("Urgent Review", "Yes", 8), ("Routine", "No", 110)],
    "Scheduling": [("Priority Review", "Yes", 22), ("Urgent Review", "Yes", 3),
                   ("Routine", "No", 155)],
    "Billing/Insurance": [("Routine", "Yes", 4), ("Priority Review", "Yes", 6),
                          ("Routine", "No", 120)],
    "Referral": [("Routine", "Yes", 8), ("Priority Review", "Yes", 12), ("Routine", "No", 80)],
    "Medical Records": [("Routine", "Yes", 4), ("Priority Review", "Yes", 6), ("Routine", "No", 70)],
    "Other": [("Routine", "Yes", 7), ("Priority Review", "Yes", 7),
              ("Urgent Review", "Yes", 1), ("Routine", "No", 35)],
}

OPENERS = ["", "Hi, ", "Hello there—", "Good morning. ", "hey ", "Quick question: ",
           "Sorry to bother you, but ", "Not sure which team gets this. ",
           "Can somebody help? ", "I tried calling earlier. ", "Writing because ",
           "This may be nothing, but "]
SIGNOFFS = ["", " Thanks.", " thank you", " Pls let me know.", " Can someone message me back?",
            " I'm at work so portal reply is easiest.", " Sorry if this is the wrong inbox.",
            " No rush unless you think it matters.", " I appreciate it.", " thx"]
TIMEFRAMES = ["since this morning", "since last night", "for two days", "for about a week",
              "on and off for three weeks", "since the weekend", "for maybe an hour",
              "over the last few months", "for 4 or 5 days", "after dinner yesterday"]
DETAILS = ["I have not tried anything for it yet.", "It comes and goes.",
           "It is worse after I eat.", "I can still do normal activities.",
           "It woke me up last night.", "I don't know if the two things are related.",
           "This feels different from last time.", "I am traveling later this week.",
           "I may be overthinking it.", "I mentioned it briefly at my last visit.",
           "I do not have a thermometer at home.", "My spouse told me I should send a message.",
           "I can provide more details if needed."]
ADMIN_SECOND_REQUESTS = ["Also, can you confirm the time of my next appointment?",
                         "Separate question: did the office receive my new insurance card?",
                         "And I still need a copy of my last visit summary.",
                         "While I have you, what are the Friday office hours?",
                         "Could you also update the pharmacy listed in my chart?",
                         "I also need to move next month's checkup."]
SYMPTOMS = {
    "Routine": ["a mild itchy patch on my {body}", "an ache in my {body}",
                "a cough that is slowly improving", "feeling more tired than usual",
                "occasional tingling in my {body}", "a stuffy nose and scratchy throat",
                "a small bump that has not changed", "brief headaches in the afternoon",
                "some stomach discomfort after meals"],
    "Priority Review": ["worsening pain in my {body}", "a fever that keeps returning",
                        "dizziness and nearly falling", "vomiting and trouble keeping fluids down",
                        "redness that is spreading around the cut", "wheezing that is not improving",
                        "a pounding heartbeat with shakiness", "a severe headache that is getting worse",
                        "new swelling and significant pain"],
    "Urgent Review": ["chest pressure with trouble catching my breath",
                      "sudden weakness on one side", "swelling of my lips and difficulty swallowing",
                      "fainting and feeling like I may pass out again",
                      "new confusion after taking extra tablets", "sudden trouble speaking clearly"],
}
BODY_PARTS = ["knee", "lower back", "left hand", "ankle", "side", "shoulder", "abdomen", "wrist"]
MEDICATIONS = ["blood pressure medicine", "thyroid pill", "daily inhaler", "cholesterol tablet",
               "migraine medicine", "antibiotic", "new cream", "sleep medicine", "allergy pill"]
APPOINTMENT_TYPES = ["annual physical", "follow-up", "new-patient visit", "video visit",
                     "lab appointment", "blood pressure check", "post-hospital visit", "routine checkup"]
SPECIALISTS = ["dermatology", "cardiology", "orthopedics", "physical therapy", "gastroenterology",
               "neurology", "allergy", "women's health", "sports medicine"]
DOCUMENTS = ["visit note", "lab report", "imaging report", "work note", "vaccine record",
             "after-visit summary", "complete chart", "school form"]
TYPO_MAP = {"appointment": "appoinment", "prescription": "perscription", "insurance": "insurence",
            "because": "becuase", "tomorrow": "tommorow", "referral": "referal",
            "message": "mesage", "pharmacy": "pharmcy", "received": "recieved",
            "please": "pls", "schedule": "schedual", "cancel": "cancle", "results": "resluts"}


def symptom(rng: random.Random, priority: str) -> str:
    return rng.choice(SYMPTOMS[priority]).format(body=rng.choice(BODY_PARTS))


def nonclinical_base(rng: random.Random, category: str) -> str:
    med, appt = rng.choice(MEDICATIONS), rng.choice(APPOINTMENT_TYPES)
    specialist, document = rng.choice(SPECIALISTS), rng.choice(DOCUMENTS)
    days = rng.choice(["one", "two", "three", "five", "six", "seven"])
    pools = {
        "Clinical": ["Where can I find Harbor Health's general information about staying active?",
                     "Do you offer a class about nutrition or healthy sleep?",
                     "Can the office send the handout we discussed about routine prevention?",
                     "I have no new symptoms; I only need the name of the education program mentioned at my visit."],
        "Medication": [f"Please renew my {med}; I have {days} doses left.",
                       f"Can the usual {med} be sent to the pharmacy already on file?",
                       f"The label on my {med} is hard to read. Can the medication team confirm the written directions?",
                       f"I need a travel refill of my {med}. I am not having side effects.",
                       f"The pharmacy says there are no refills for my {med}.",
                       f"Insurance will only cover a 90-day supply of my {med}."],
        "Scheduling": [f"Could I move my {appt} to a morning sometime next month?",
                       f"I need to book a {appt}; afternoons are easiest.",
                       f"Please cancel the {appt} on the portal. I will reschedule later.",
                       f"Is the upcoming {appt} in person or by video, and when should I arrive?"],
        "Billing/Insurance": ["The copay in the portal does not match my receipt. Can billing check it?",
                              "Please update the insurance card I uploaded and resubmit the claim.",
                              "Could I get an itemized statement for my spending account?",
                              "Why does the last visit show as self-pay when my coverage was active?",
                              "My insurer says the claim used the wrong member number."],
        "Referral": [f"Can you check whether my {specialist} referral was sent?",
                     f"The {specialist} office says the authorization number is missing.",
                     f"Please fax the existing referral to the {specialist} office again.",
                     f"Do I schedule the approved {specialist} referral myself, or will they call me?"],
        "Medical Records": [f"How do I download my {document} from the portal?",
                            f"Please send the signed release and my {document} to the new office.",
                            f"There is a wrong date on my {document}. Who can correct it?",
                            f"I can see the {document}, but the download button does nothing."],
        "Other": ["The portal signs me out whenever I open the questionnaire.",
                  "What are the office hours over the holiday weekend?",
                  "I may have left a water bottle in the waiting room.",
                  "Where should I send feedback about my recent visit?",
                  "The portal notification will not clear even after I read it."],
    }
    return rng.choice(pools[category])


def clinical_base(rng: random.Random, category: str, priority: str) -> str:
    sx, when = symptom(rng, priority), rng.choice(TIMEFRAMES)
    med, specialist, document = rng.choice(MEDICATIONS), rng.choice(SPECIALISTS), rng.choice(DOCUMENTS)
    symptom_sentence = f"I've had {sx} {when}."
    pools = {
        "Clinical": [f"{symptom_sentence} Should I make an appointment or talk with a nurse?",
                     f"I'm checking in because of {sx} {when}. What should the next step be?",
                     f"The main issue is {sx}; it started {when}. I am not sure how concerned to be.",
                     f"At first I thought it would pass, but I still have {sx} {when}."],
        "Medication": [f"Since starting the {med}, I have had {sx} {when}. Should I keep taking it?",
                       f"Question about my {med}: could it explain {sx} {when}?",
                       f"I may have taken the {med} incorrectly, and now I have {sx}. What should I do?",
                       f"The dose of my {med} changed recently. Since then there has been {sx}."],
        "Scheduling": [f"Can I change my appointment time? Also, {symptom_sentence}",
                       f"I was only trying to book a visit, but now I have {sx} {when}. Is there something sooner?",
                       f"Please cancel Friday's appointment. Separate issue: {symptom_sentence}",
                       f"Do you have a same-day opening? The reason I ask is {sx} {when}."],
        "Billing/Insurance": [f"Insurance denied the test and I need help with the appeal. Meanwhile I have {sx} {when}.",
                              f"Can billing fix the authorization? I also need to mention {sx} {when}.",
                              f"The claim is why I opened this message, but the bigger issue now is {sx} {when}."],
        "Referral": [f"I'm still waiting for the {specialist} referral, and now I have {sx} {when}.",
                     f"Could someone check the referral status? Also, {symptom_sentence}",
                     f"The {specialist} office cannot schedule me yet. Since yesterday the problem includes {sx}."],
        "Medical Records": [f"I was looking for my {document}, but I also have {sx} {when}.",
                            f"Can someone explain the {document}? Since then I've noticed {sx} {when}.",
                            f"The portal question is about a missing {document}. More importantly, {symptom_sentence}"],
        "Other": [f"Not sure where this belongs. I've had {sx} {when}.",
                  f"This started as a portal question, but I should mention {sx} {when}.",
                  f"I do not know what category to choose. The problem is {sx} {when}."],
    }
    return rng.choice(pools[category])


def style_message(rng: random.Random, text: str) -> str:
    detail_count = rng.choices([0, 1, 2, 3], weights=[25, 43, 24, 8], k=1)[0]
    for detail in rng.sample(DETAILS, k=detail_count):
        text += " " + detail
    if rng.random() < 0.20:
        text += " " + rng.choice(ADMIN_SECOND_REQUESTS)
    text = rng.choice(OPENERS) + text + rng.choice(SIGNOFFS)
    if rng.random() < 0.30:
        candidates = [w for w in TYPO_MAP if re.search(rf"\b{re.escape(w)}\b", text, re.I)]
        for word in rng.sample(candidates, k=min(len(candidates), rng.choice([1, 1, 2]))):
            text = re.sub(rf"\b{re.escape(word)}\b", TYPO_MAP[word], text, count=1, flags=re.I)
    if rng.random() < 0.16:
        text = text.lower()
    if rng.random() < 0.13:
        text = text.replace(".", "", 1)
    if rng.random() < 0.11:
        text = text.replace(" and ", " & ", 1)
    if rng.random() < 0.06:
        text = text.replace("you", "u", 1)
    return re.sub(r"\s+", " ", text).strip()


def labels(category: str, priority: str, escalation: str, rng: random.Random) -> tuple[str, str]:
    if escalation == "No":
        destination = {"Clinical": "Administrative Staff", "Medication": "Pharmacy/Medication Pool",
                       "Scheduling": "Scheduling", "Billing/Insurance": "Administrative Staff",
                       "Referral": "Administrative Staff", "Medical Records": "Administrative Staff",
                       "Other": "Administrative Staff"}[category]
        rationale = {
            "Clinical": "This is a general health-information request without a described symptom requiring clinical review.",
            "Medication": "This is routine refill or pharmacy coordination without a reported symptom or treatment change.",
            "Scheduling": "This is an appointment or visit-logistics request without a clinical concern.",
            "Billing/Insurance": "This is a billing or coverage-administration issue without a clinical component.",
            "Referral": "This concerns an existing referral's status, transmission, scheduling, or authorization.",
            "Medical Records": "This is a records access, release, download, or clerical-correction request.",
            "Other": "This is a nonclinical portal, office-information, feedback, or lost-property request.",
        }[category]
        return destination, rationale
    destination = "RN Triage" if priority != "Routine" or rng.random() < 0.72 else "Provider Review"
    if priority == "Urgent Review":
        rationale = "The message includes a possible time-sensitive danger sign requiring immediate clinical review; this synthetic label is not medical advice."
    elif priority == "Priority Review":
        rationale = "The message describes worsening or potentially significant symptoms requiring prompt clinical assessment."
    elif category == "Medication":
        rationale = "The medication question involves symptoms, a possible side effect, or a treatment decision requiring clinical review."
    else:
        rationale = "The message contains a symptom or clinical interpretation request requiring clinical review, without a stated immediate danger sign."
    if category not in {"Clinical", "Medication"}:
        rationale += " The clinical concern is embedded in an administrative or ambiguous request."
    return destination, rationale


def generate(seed: int) -> list[dict[str, str]]:
    rng = random.Random(seed)
    slots = [(cat, pri, esc) for cat, groups in DESIGN.items() for pri, esc, count in groups for _ in range(count)]
    rng.shuffle(slots)
    rows, seen = [], set()
    for index, (category, priority, escalation) in enumerate(slots, start=1):
        for _ in range(250):
            base = clinical_base(rng, category, priority) if escalation == "Yes" else nonclinical_base(rng, category)
            message = style_message(rng, base)
            if message not in seen:
                break
        else:
            raise RuntimeError(f"Unable to create unique text for row {index}")
        seen.add(message)
        destination, rationale = labels(category, priority, escalation, rng)
        rows.append({"message_id": f"HH-{index:04d}", "patient_message": message,
                     "category": category, "priority": priority, "destination": destination,
                     "clinical_escalation_required": escalation, "routing_rationale": rationale})
    return rows


def validate(rows: list[dict[str, str]]) -> None:
    expected_categories = {cat: sum(x[2] for x in groups) for cat, groups in DESIGN.items()}
    assert len(rows) == len({r["message_id"] for r in rows}) == len({r["patient_message"] for r in rows}) == 1000
    assert Counter(r["category"] for r in rows) == Counter(expected_categories)
    assert Counter(r["clinical_escalation_required"] for r in rows) == Counter({"Yes": 400, "No": 600})
    assert Counter(r["priority"] for r in rows) == Counter({"Routine": 763, "Priority Review": 190, "Urgent Review": 47})
    assert {r["destination"] for r in rows} <= {"Administrative Staff", "Scheduling", "RN Triage",
                                                     "Pharmacy/Medication Pool", "Provider Review"}
    assert all(set(r) == set(FIELDS) and all(r[field].strip() for field in FIELDS) for r in rows)
    lengths = [len(r["patient_message"]) for r in rows]
    assert min(lengths) < 55 and max(lengths) > 250


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20260819)
    parser.add_argument("--rows", type=int, default=1000, choices=[1000])
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("harbor_health_patient_messages.csv"))
    args = parser.parse_args()
    rows = generate(args.seed)
    validate(rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} unique messages to {args.output}")


if __name__ == "__main__":
    main()

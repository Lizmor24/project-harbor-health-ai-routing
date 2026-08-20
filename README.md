# Harbor Health — AI Patient Message Routing Assistant

A portfolio case study and interactive prototype exploring how AI could support patient-message routing in a fictional outpatient healthcare organization.

## Live prototype

This repository is ready for static deployment with GitHub Pages. The interactive demo is contained in the repository root (`index.html`, `styles.css`, `app.js`) and requires no API key, database, authentication, or paid service.

> **Important:** The deployed interface uses pre-scripted, simulated AI recommendations. It is a human-in-the-loop workflow demonstration, not a clinically validated or production-ready medical system.

## Problem explored

Harbor Health is a fictional health system experiencing high patient-portal message volume, routing delays, avoidable clinical escalations, and staff burden. The proposed workflow uses AI as decision support for medical assistants (MAs): the system recommends a destination and priority, explains the basis for the recommendation, and leaves the routing decision with the human reviewer.

The prototype intentionally emphasizes **augmentation before automation**.

## Human-in-the-loop design

The MA-facing interface supports:

- reviewing the original patient message;
- viewing a recommended destination and priority;
- reviewing a short routing rationale;
- confirming the route;
- changing the route and optionally documenting why; and
- escalating ambiguous cases for additional human review.

The interface does **not** display an AI confidence percentage. The design prioritizes review of the recommendation rationale rather than encouraging reliance on a confidence score.

## What is implemented

### Interactive front end

The root-level static application demonstrates five fictional scenarios, including administrative routing, clinical triage, a buried clinical concern, provider review, and an ambiguous case requiring human review.

### Synthetic evaluation data

`evaluation/harbor_health_patient_messages.csv` contains 1,000 synthetic portal messages used for exploratory evaluation. `evaluation/harbor_health_challenge_set.csv` contains a separate 200-message challenge set designed to test generalization to novel language and more difficult cases.

No real patient data or protected health information is used.

### Deterministic baseline

A message-only rules baseline was evaluated before introducing an LLM. It achieved 93.3% destination accuracy on the original synthetic dataset, but performance fell to 23.0% on the frozen challenge set. Clinical-escalation false-negative rate increased to 94.0%, and urgent-review recall fell to 0%.

This result highlighted a key implementation risk: apparent performance on familiar synthetic language did not generalize to novel phrasing. The project therefore treats the challenge set and safety-focused error analysis as more informative than the initial headline accuracy.

See:

- `evaluation/rules_baseline_report.md`
- `evaluation/challenge_set_comparison_report.md`
- `evaluation/fictional_routing_policy.md`

### LLM evaluation pipeline

`evaluation/llm_routing.py` and `evaluation/llm_routing_prompt.md` contain a prepared pipeline for evaluating an LLM against the frozen challenge set using structured outputs and a fixed fictional routing policy.

**The LLM evaluation was not executed.** No LLM performance results are claimed in this repository. Running that pipeline would require separately configured API access.

## Repository structure

```text
harbor-health-ai-routing/
├── index.html
├── styles.css
├── app.js
├── README.md
├── .gitignore
└── evaluation/
    ├── fictional_routing_policy.md
    ├── harbor_health_patient_messages.csv
    ├── harbor_health_challenge_set.csv
    ├── generate_dataset.py
    ├── generator_v2.py
    ├── generate_challenge_set.py
    ├── rules_baseline.py
    ├── rules_baseline_report.md
    ├── rules_baseline_metrics.json
    ├── rules_baseline_predictions.csv
    ├── challenge_set_comparison_report.md
    ├── rules_challenge_metrics.json
    ├── rules_challenge_predictions.csv
    ├── llm_routing.py
    └── llm_routing_prompt.md
```

## Run the prototype locally

No installation is required. Open `index.html` in a modern browser, or from the repository root run:

```bash
python -m http.server 8080
```

Then visit `http://localhost:8080`.

## Deploy with GitHub Pages

1. Create a GitHub repository and upload the contents of this folder.
2. In the repository, open **Settings → Pages**.
3. Under **Build and deployment**, choose **Deploy from a branch**.
4. Select the `main` branch and `/ (root)` folder.
5. Save. GitHub Pages will provide the public deployment URL after the site builds.

Because the demo is static, no environment variables or backend hosting are required for the deployed portfolio experience.

## Safety and limitations

This project is a portfolio simulation. All organizations, patients, messages, labels, routing policies, and recommendations are fictional. The routing policy has not been clinically validated. The system must not be used for patient care, diagnosis, treatment, medical advice, or real clinical routing.

A real-world implementation would require, at minimum, qualified clinical and operational stakeholder validation, representative data, privacy/security review, EHR integration design, prospective testing, human-factors validation, monitoring, governance, and organization-specific safety thresholds.

## Evaluation philosophy

The project intentionally evaluates more than overall accuracy. For a healthcare workflow, the consequences of errors differ. Safety-focused measures include clinical-escalation recall, false-negative rate, urgent-review recall, under-triage, per-destination performance, and qualitative review of clinically important failures. Human outcomes such as workload, stress, appropriate reliance, overrides, and adoption would also be evaluated in a real pilot.

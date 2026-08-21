# Harbor Health AI Patient Message Routing Assistant

A lightweight, front-end-only portfolio prototype showing a proposed human-in-the-loop patient-message review workflow for a fictional outpatient organization.

## Important safety note

All patients, messages, recommendations, and workflow actions are fictional and pre-scripted. The prototype is not clinically validated and must not be used for patient care. It does not provide medical advice or connect to an EHR, patient portal, database, or live AI service.

## Run locally

No installation, API key, account, or paid service is required.

### Simplest option

Open `index.html` directly in a modern browser.

### Local web server

From this folder, run either:

```shell
python -m http.server 8080
```

or:

```shell
npx serve .
```

Then open `http://localhost:8080`.

## Demonstrated scenarios

The inbox includes five pre-scripted cases:

1. Straightforward billing administration
2. Straightforward clinical triage
3. A clinical concern buried in a scheduling request
4. A planned decision for Provider Review
5. An ambiguous message requiring human review

## Interactions

- Select messages from the review queue.
- Accept the simulated recommendation.
- Change the destination and optionally document an override reason.
- Escalate a message for additional human review.
- Search the scripted message queue.
- Use the responsive queue drawer on smaller screens.
- Open **Insights** to explore clearly labeled simulated pilot analytics.
- Open **Ask Harbor AI** to try deterministic, pre-scripted workflow assistance.

Actions are held only in browser memory and disappear when the page reloads.

## Insights dashboard

The **Simulated Pilot Metrics** view demonstrates how a future pilot might report message volume, staff confirmation and override activity, human-review escalation, handling time, and initial misrouting. It also includes simple destination, priority, outcome, and override-reason visualizations.

Every dashboard value is invented for this portfolio demonstration. The Human Impact measures are hypothetical survey concepts, not real deployment results or research findings.

## Ask Harbor AI

Ask Harbor AI is an internal staff workflow assistant—not a patient-facing medical chatbot. It can:

- Identify which scripted messages may need attention first.
- List messages awaiting clinical review.
- Explain a simulated routing recommendation.
- Summarize the current fictional queue.
- Report route changes recorded during the current demo session.

The assistant uses deterministic keyword matching and pre-scripted responses in `app.js`. It does not call an LLM, OpenAI API, or any external or paid service. Its responses are simulated and operate entirely in the browser.

### Safety boundaries

The assistant does not diagnose, recommend treatment, provide medication advice, answer clinical questions for clinicians, or create patient-facing medical guidance. When a user asks for clinical guidance, it returns a boundary response and directs the workflow back to qualified clinical staff. These controls are illustrative and would require clinical, operational, privacy, security, accessibility, and usability validation before any real implementation.

## What is simulated

- Patient identities and portal messages
- AI routing destinations, priorities, and rationales
- All pilot and Human Impact metrics
- Ask Harbor AI questions and responses
- Staff decisions stored temporarily in browser memory

There is no authentication, persistence, database, EHR integration, live model, or external API connection.

## Files

- `index.html` — application structure
- `styles.css` — responsive visual design
- `app.js` — scripted data and interactions

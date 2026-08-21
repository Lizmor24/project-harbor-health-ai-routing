const ROUTES = [
  "Administrative Staff",
  "Scheduling",
  "RN Triage",
  "Pharmacy/Medication Pool",
  "Provider Review"
];

const messages = [
  {
    id: "MSG-1048",
    patient: "Elena C.",
    initials: "EC",
    subject: "Question about my statement",
    preview: "The amount on my statement doesn't match…",
    time: "8 min",
    received: "Received 8 min ago",
    message: "Hi, the amount on my statement doesn't match the receipt I got at the front desk. It looks like the same visit may be listed twice. Can someone check this for me? Thanks.",
    destination: "Administrative Staff",
    priority: "Routine",
    rationale: "The message concerns a possible duplicate charge and does not describe a clinical concern.",
    scenario: "Administrative"
  },
  {
    id: "MSG-1049",
    patient: "Marcus T.",
    initials: "MT",
    subject: "Feeling unsteady today",
    preview: "Every time I stand up, the room tilts…",
    time: "11 min",
    received: "Received 11 min ago",
    message: "Every time I stand up today the room tilts and I have to grab onto something. This is new for me and it happened three times this morning. Not sure if I need to come in.",
    destination: "RN Triage",
    priority: "Priority Review",
    rationale: "The patient describes a new, recurring symptom affecting balance that needs prompt clinical assessment.",
    scenario: "Clinical",
    attention: true
  },
  {
    id: "MSG-1050",
    patient: "Priya N.",
    initials: "PN",
    subject: "Move appointment",
    preview: "Can I change Friday? Also my foot is…",
    time: "16 min",
    received: "Received 16 min ago",
    message: "Could I move my Friday appointment to next week? Also, my foot has gotten puffy since yesterday and I can barely get my shoe on. I wasn't sure if that matters for scheduling.",
    destination: "RN Triage",
    priority: "Priority Review",
    rationale: "A current and worsening clinical concern is embedded in the scheduling request, so clinical review takes precedence.",
    scenario: "Buried concern",
    attention: true
  },
  {
    id: "MSG-1051",
    patient: "Jordan R.",
    initials: "JR",
    subject: "Readings for Dr. Morgan",
    preview: "Dr. Morgan asked me to send a week…",
    time: "24 min",
    received: "Received 24 min ago",
    message: "Dr. Morgan asked me to send a week of my home readings so she can decide whether to keep the current plan. I attached the list. Everything has stayed in the range we discussed and I don't have any new symptoms.",
    destination: "Provider Review",
    priority: "Routine",
    rationale: "This is a planned follow-up requesting a clinician decision, with no new or worsening symptom requiring triage first.",
    scenario: "Provider decision"
  },
  {
    id: "MSG-1052",
    patient: "Sam K.",
    initials: "SK",
    subject: "Not sure where this goes",
    preview: "Need help with the thing from last time…",
    time: "31 min",
    received: "Received 31 min ago",
    message: "Need help with the thing from last time. It's not exactly the same but kind of related. Can somebody look at it and tell me who I should talk to?",
    destination: "Human Review Required",
    priority: "Routine",
    rationale: "The message does not provide enough information to identify either the requested service or a reliable first destination.",
    scenario: "Ambiguous",
    human: true
  }
];

const state = {
  selected: 0,
  decisions: new Map(),
  search: ""
};

const $ = (selector) => document.querySelector(selector);
const elements = {
  list: $("#message-list"),
  search: $("#queue-search"),
  patientName: $("#patient-name"),
  patientInitials: $("#patient-initials"),
  subject: $("#message-subject"),
  message: $("#patient-message"),
  destination: $("#destination-badge"),
  priority: $("#priority-badge"),
  rationale: $("#routing-rationale"),
  received: $("#received-time"),
  position: $("#message-position"),
  form: $("#change-form"),
  defaultActions: $("#default-actions"),
  routeOptions: $("#route-options"),
  reason: $("#override-reason"),
  toast: $("#toast"),
  queue: $(".queue-panel"),
  overlay: $("#mobile-overlay"),
  assistantPanel: $("#ask-ai-panel"),
  assistantLauncher: $("#ask-ai-launcher"),
  assistantMessages: $("#assistant-messages"),
  assistantInput: $("#assistant-input"),
  assistantForm: $("#assistant-form")
};

function priorityClass(priority) {
  if (priority === "Urgent Review") return "urgent";
  if (priority === "Priority Review") return "priority";
  return "routine";
}

function filteredMessages() {
  const query = state.search.trim().toLowerCase();
  if (!query) return messages.map((message, index) => ({ message, index }));
  return messages
    .map((message, index) => ({ message, index }))
    .filter(({ message }) => [message.patient, message.subject, message.message, message.scenario]
      .some((value) => value.toLowerCase().includes(query)));
}

function renderQueue() {
  const filtered = filteredMessages();
  elements.list.innerHTML = filtered.length ? filtered.map(({ message, index }) => {
    const decision = state.decisions.get(message.id);
    const tagClass = message.human ? "human" : priorityClass(message.priority);
    return `
      <button class="queue-item ${index === state.selected ? "active" : ""}" data-index="${index}" type="button" aria-current="${index === state.selected ? "true" : "false"}">
        <div class="queue-item-top">
          <div class="queue-item-name">${decision ? "" : '<span class="unread-dot"></span>'}<span>${message.patient}</span></div>
          <span class="queue-time">${message.time}</span>
        </div>
        <p class="queue-subject">${message.subject}</p>
        <p class="queue-preview">${message.preview}</p>
        <div class="queue-item-bottom">
          <span class="mini-tag ${tagClass}">${message.human ? "Human review" : message.priority}</span>
          ${decision ? `<span class="mini-tag">${decision.type}</span>` : ""}
        </div>
      </button>`;
  }).join("") : '<div class="empty-state">No messages match your search.</div>';

  elements.list.querySelectorAll(".queue-item").forEach((item) => {
    item.addEventListener("click", () => selectMessage(Number(item.dataset.index)));
  });
}

function renderRecommendation(message) {
  elements.destination.textContent = message.destination;
  elements.destination.className = `destination-badge ${message.human ? "human" : ""}`;
  elements.priority.textContent = message.priority;
  elements.priority.className = `priority-badge ${priorityClass(message.priority)}`;
  elements.rationale.textContent = message.rationale;
}

function renderSelected() {
  const message = messages[state.selected];
  elements.patientName.textContent = message.patient;
  elements.patientInitials.textContent = message.initials;
  elements.subject.textContent = message.subject;
  elements.message.textContent = message.message;
  elements.received.textContent = message.received;
  elements.position.textContent = `${state.selected + 1} of ${messages.length}`;
  renderRecommendation(message);
  closeChangeForm();
  renderQueue();
}

function selectMessage(index) {
  state.selected = index;
  renderSelected();
  closeMobileQueue();
  document.querySelector(".review-panel").scrollTo?.({ top: 0, behavior: "smooth" });
}

function openChangeForm() {
  const current = messages[state.selected];
  elements.routeOptions.innerHTML = ROUTES.map((route, index) => `
    <div class="route-option">
      <input type="radio" id="route-${index}" name="new-route" value="${route}" ${route === current.destination ? "checked" : ""}>
      <label for="route-${index}">${route}</label>
    </div>`).join("");
  elements.reason.value = "";
  elements.defaultActions.hidden = true;
  elements.form.hidden = false;
  elements.form.querySelector("input:checked, input")?.focus();
}

function closeChangeForm() {
  elements.form.hidden = true;
  elements.defaultActions.hidden = false;
}

let toastTimer;
function showToast(message) {
  clearTimeout(toastTimer);
  elements.toast.textContent = message;
  elements.toast.classList.add("show");
  toastTimer = setTimeout(() => elements.toast.classList.remove("show"), 3200);
}

function recordDecision(type, detail = "") {
  const message = messages[state.selected];
  state.decisions.set(message.id, { type, detail });
  renderQueue();
}

function openMobileQueue() {
  elements.queue.classList.add("open");
  elements.overlay.classList.add("open");
}

function closeMobileQueue() {
  elements.queue.classList.remove("open");
  elements.overlay.classList.remove("open");
}

function switchView(viewName) {
  document.querySelectorAll(".app-view").forEach((view) => {
    const active = view.id === `${viewName}-view`;
    view.hidden = !active;
    view.classList.toggle("active", active);
  });
  document.querySelectorAll(".nav-item").forEach((button) => {
    const active = button.dataset.view === viewName;
    button.classList.toggle("active", active);
    button.setAttribute("aria-current", active ? "page" : "false");
  });
  closeMobileQueue();
}

function addAssistantMessage(role, text) {
  const bubble = document.createElement("div");
  bubble.className = `assistant-message ${role}`;
  bubble.textContent = text;
  elements.assistantMessages.appendChild(bubble);
  elements.assistantMessages.scrollTop = elements.assistantMessages.scrollHeight;
}

function openAssistant() {
  elements.assistantPanel.hidden = false;
  elements.assistantLauncher.hidden = true;
  elements.assistantLauncher.setAttribute("aria-expanded", "true");
  elements.assistantInput.focus();
}

function closeAssistant() {
  elements.assistantPanel.hidden = true;
  elements.assistantLauncher.hidden = false;
  elements.assistantLauncher.setAttribute("aria-expanded", "false");
}

function deterministicAssistantResponse(question) {
  const normalized = question.toLowerCase();
  const selected = messages[state.selected];

  if (normalized.includes("attention first") || normalized.includes("first priority")) {
    return "Start with Marcus T. (new recurring unsteadiness) and Priya N. (worsening foot swelling buried in a scheduling request). Both are marked Priority Review and routed to RN Triage in this simulated queue.";
  }
  if (normalized.includes("awaiting clinical") || normalized.includes("clinical review")) {
    return "Three fictional messages are awaiting clinical review:\n• Marcus T. — RN Triage, Priority Review\n• Priya N. — RN Triage, Priority Review\n• Jordan R. — Provider Review, Routine";
  }
  if (normalized.includes("why") && normalized.includes("rn triage")) {
    if (selected.destination === "RN Triage") {
      return `${selected.patient} was routed to RN Triage because ${selected.rationale.charAt(0).toLowerCase()}${selected.rationale.slice(1)} This explains the workflow recommendation; it is not a diagnosis or treatment recommendation.`;
    }
    return `The selected message from ${selected.patient} is not routed to RN Triage. In this demo, Marcus T. and Priya N. are routed there because each reports a current concern needing clinical assessment.`;
  }
  if (normalized.includes("overridden") || normalized.includes("route changes") || normalized.includes("changed today")) {
    const overrides = messages.filter((message) => state.decisions.get(message.id)?.type === "Route changed");
    return overrides.length
      ? `Routes changed during this demo session: ${overrides.map((message) => `${message.patient} (${state.decisions.get(message.id).detail})`).join("; ")}.`
      : "No routes have been changed during this demo session. Use Change Route on a message to create an override; the optional reason will be included here.";
  }
  if (normalized.includes("summarize") && normalized.includes("queue")) {
    return `The current fictional queue contains 5 messages: 2 for RN Triage, 1 for Administrative Staff, 1 for Provider Review, and 1 requiring Human Review. Two are Priority Review and three are Routine. Staff have recorded ${state.decisions.size} decision${state.decisions.size === 1 ? "" : "s"} in this browser session.`;
  }
  const clinicalRequest = /(diagnos|treat|dosage|dose|should (the patient|they|i)|what medicine|medical advice|what does .* mean|is .* dangerous|prescri)/.test(normalized);
  if (clinicalRequest) {
    return "I can’t diagnose, recommend treatment, provide medication advice, or answer a clinical question on behalf of a clinician. I can help identify the appropriate workflow destination or surface the message for qualified clinical review.";
  }
  return "I can help summarize this fictional queue, identify messages awaiting review, explain a simulated routing recommendation, or list staff overrides. I cannot provide diagnosis, treatment, medication advice, or patient-facing medical guidance.";
}

function submitAssistantQuestion(question) {
  const trimmed = question.trim();
  if (!trimmed) return;
  addAssistantMessage("user", trimmed);
  addAssistantMessage("assistant", deterministicAssistantResponse(trimmed));
  elements.assistantInput.value = "";
}

elements.search.addEventListener("input", (event) => {
  state.search = event.target.value;
  renderQueue();
});

$("#previous-message").addEventListener("click", () => selectMessage((state.selected - 1 + messages.length) % messages.length));
$("#next-message").addEventListener("click", () => selectMessage((state.selected + 1) % messages.length));
$("#change-button").addEventListener("click", openChangeForm);
$("#close-change-form").addEventListener("click", closeChangeForm);
$("#cancel-change").addEventListener("click", closeChangeForm);
$("#accept-button").addEventListener("click", () => {
  const current = messages[state.selected];
  recordDecision("Accepted", current.destination);
  showToast(`Recommendation accepted · Routed to ${current.destination}`);
});
$("#escalate-button").addEventListener("click", () => {
  recordDecision("Escalated", "Human review");
  showToast("Message escalated for additional human review");
});
elements.form.addEventListener("submit", (event) => {
  event.preventDefault();
  const selectedRoute = new FormData(elements.form).get("new-route");
  if (!selectedRoute) return;
  recordDecision("Route changed", `${selectedRoute}${elements.reason.value.trim() ? ` · ${elements.reason.value.trim()}` : ""}`);
  closeChangeForm();
  showToast(`Route updated to ${selectedRoute}`);
});
$("#mobile-queue-button").addEventListener("click", openMobileQueue);
elements.overlay.addEventListener("click", closeMobileQueue);
document.querySelectorAll(".nav-item").forEach((button) => button.addEventListener("click", () => switchView(button.dataset.view)));
$("#ask-ai-launcher").addEventListener("click", openAssistant);
$("#close-assistant").addEventListener("click", closeAssistant);
document.querySelectorAll(".assistant-prompt").forEach((button) => button.addEventListener("click", () => submitAssistantQuestion(button.textContent)));
elements.assistantForm.addEventListener("submit", (event) => {
  event.preventDefault();
  submitAssistantQuestion(elements.assistantInput.value);
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    closeChangeForm();
    closeMobileQueue();
    closeAssistant();
  }
});

renderSelected();

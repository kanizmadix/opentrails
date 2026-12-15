import { api, tryApi } from "../api.js";
import { escapeText, formatMoney, renderDays } from "../itinerary-view.js";

const form = document.getElementById("itin-form");
const out = document.getElementById("itin-results");
const summary = document.getElementById("itin-summary");
const submit = form.querySelector('button[type="submit"]');

const budgetItems = {
  accommodation: "Accommodation", food: "Food", transport: "Transport",
  activities: "Activities", miscellaneous: "Other",
};

function renderItinerary(data) {
  out.innerHTML = renderDays(data.days);
  const dayCount = `${data.days.length} ${data.days.length === 1 ? "day" : "days"}`;
  summary.innerHTML = `
    <div class="card">
      <h2 class="t-title-3">${escapeText(data.title)}</h2>
      <p class="muted t-small">${escapeText(data.request.destination)} · ${dayCount}</p>
      ${data.summary ? `<p>${escapeText(data.summary)}</p>` : ""}
      ${data.budget ? `<div class="budget">
        ${Object.entries(budgetItems).map(([key, label]) => `
          <div class="budget-row"><span>${label}</span><span>${escapeText(formatMoney(data.budget[key]))}</span></div>
        `).join("")}
        <div class="budget-row total"><span>Total</span><span>${escapeText(formatMoney(data.budget.total))}</span></div>
      </div>` : ""}
      <div class="itin-share-bar">
        <button class="btn btn-primary" id="save-trip-btn">Save trip</button>
        <button class="btn btn-ghost" id="share-trip-btn">Copy planner link</button>
      </div>
    </div>`;

  const saveButton = summary.querySelector("#save-trip-btn");
  let tripId;
  saveButton.addEventListener("click", async () => {
    saveButton.disabled = true;
    const saved = await tryApi(async () => {
      if (!tripId) {
        const { destination, start_date, end_date, travelers, budget_usd } = data.request;
        const trip = await api.post("/trips", {
          name: data.title.slice(0, 200), destination, start_date, end_date, travelers, budget_usd,
        });
        tripId = trip.id;
      }
      return api.post("/itinerary/save", data, { params: { trip_id: tripId } });
    });
    if (!saved) {
      saveButton.disabled = false;
      return;
    }
    const link = document.createElement("a");
    link.className = "btn btn-primary";
    link.textContent = "View saved trip";
    link.href = `/trip?id=${encodeURIComponent(tripId)}`;
    saveButton.replaceWith(link);
    window.toast?.success("Trip saved.");
  });

  summary.querySelector("#share-trip-btn").addEventListener("click", async () => {
    const planner = new URL("/itinerary", location.origin);
    planner.searchParams.set("dest", data.request.destination);
    try {
      await navigator.clipboard.writeText(planner.href);
      window.toast?.success("Planner link copied.");
    } catch {
      window.toast?.warning("Couldn't copy the planner link.");
    }
  });
}

async function generate(event) {
  event.preventDefault();
  const fd = new FormData(form);
  const destination = fd.get("destination").trim();
  const travelers = Number(fd.get("travelers"));
  const selectedBudget = fd.get("budget");
  const currency = fd.get("currency");
  const vibes = fd.getAll("vibe");
  if (!destination) {
    window.toast?.warning("Enter a destination.");
    return;
  }
  submit.disabled = true;
  summary.replaceChildren();
  window.skeleton?.inject(out, "card", 3);
  const data = await tryApi(async () => {
    let budget = selectedBudget === "" ? null : Number(selectedBudget) * travelers;
    if (budget > 0 && currency !== "USD") {
      const conversion = await api.get("/destinations/currency", { params: { from: currency, to: "USD", amount: budget } });
      budget = conversion.amount;
    }
    return api.post("/itinerary/generate", {
      destination, travelers,
      start_date: fd.get("start_date"),
      end_date: fd.get("end_date"),
      budget_usd: budget,
      interests: vibes.filter((vibe) => !["relaxed", "active"].includes(vibe)),
      pace: vibes.includes("relaxed") ? "relaxed" : vibes.includes("active") ? "packed" : "balanced",
    });
  });
  submit.disabled = false;
  if (data) {
    renderItinerary(data);
  } else {
    out.textContent = "Couldn’t generate an itinerary. Check the message and try again.";
  }
}

form.addEventListener("submit", generate);
const city = new URLSearchParams(location.search).get("dest");
if (city) form.elements.destination.value = city;

for (const chip of form.querySelectorAll(".vibe-row .chip")) {
  chip.addEventListener("click", () => {
    const pressed = chip.getAttribute("aria-pressed") === "true";
    chip.setAttribute("aria-pressed", String(!pressed));
    chip.querySelector("input").disabled = pressed;
  });
}

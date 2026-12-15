export function escapeText(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

export function formatMoney(money) {
  if (!money || !Number.isFinite(money.amount)) return "";
  try {
    return new Intl.NumberFormat(undefined, { style: "currency", currency: money.currency }).format(money.amount);
  } catch {
    return `${money.amount} ${money.currency ?? ""}`.trim();
  }
}

export function renderDays(days) {
  const text = escapeText;
  return `<div class="timeline">${days.map((day) => `
    <section class="timeline-day">
      <div class="timeline-day-header">
        <div><div class="t-eyebrow">Day ${text(day.day)}</div>
          <h3 class="timeline-day-title">${text(day.title)}</h3></div>
        <time class="timeline-day-date">${text(day.date)}</time>
      </div>
      <div class="timeline-activities">
        ${day.activities.map((activity) => `
          <div class="activity">
            <span class="activity-time">${text(activity.time_of_day)}</span>
            <div class="activity-body">
              <span class="activity-title">${text(activity.title)}</span>
              <span class="activity-desc">${text(activity.description)}</span>
              <div class="activity-meta">
                ${activity.duration_minutes ? `<span>${text(activity.duration_minutes)} min</span>` : ""}
                ${activity.cost_estimate ? `<span>${text(formatMoney(activity.cost_estimate))}</span>` : ""}
                ${activity.location_name ? `<span>${text(activity.location_name)}</span>` : ""}
              </div>
              ${activity.transit_from_previous ? `<span class="activity-desc">${text(activity.transit_from_previous)}</span>` : ""}
            </div>
          </div>`).join("") || '<p class="muted t-small">No activities listed.</p>'}
      </div>
      ${day.meal_suggestions.length ? `<p class="muted">Meals: ${text(day.meal_suggestions.join(" · "))}</p>` : ""}
      ${day.notes ? `<p class="muted">${text(day.notes)}</p>` : ""}
    </section>`).join("")}</div>`;
}

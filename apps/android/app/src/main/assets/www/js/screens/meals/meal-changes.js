import { mealWhenLabel } from "../../ui/labels.js";
import { dateTimeLabel, escapeHtml, plural, qtyLabel } from "../../utils/format.js";

// What happened to one food when a meal changed: how much was freed or reserved, what is free now, and whether another meal still uses it
export function affectedText(food) {

  const freed = Number(food.freed);
  const amount = qtyLabel(Math.abs(freed), food.unit);
  const change = freed > 0 ? `${amount} ${food.name} is free again` : `${amount} more ${food.name} is reserved`;

  return `${change}, ${qtyLabel(food.free_after, food.unit)} free now. ${usesText(food)}`;

}

function usesText(food) {

  if (!food.other_meals.length) {
    return "No other meal uses it.";
  }

  return `Still planned for ${food.other_meals.map(meal => `${meal.description} (${mealWhenLabel(meal.date, meal.type).toLowerCase()})`).join(", ")}.`;

}

export function affectedList(foods) {

  const row = food => `
    <div class="affected-row">
      <div class="row between gap8"><strong>${escapeHtml(food.name)}</strong><span>${escapeHtml(qtyLabel(food.freed, food.unit))} freed</span></div>
      <p class="tiny">Free at home: ${escapeHtml(qtyLabel(food.free_before, food.unit))} before, ${escapeHtml(qtyLabel(food.free_after, food.unit))} now</p>
      <p class="tiny ${food.other_meals.length ? "" : "needs-use"}">${escapeHtml(usesText(food))}</p>
    </div>`;
  const needsUse = foods.filter(food => !food.other_meals.length);
  const planned = foods.filter(food => food.other_meals.length);

  return `
    ${needsUse.length ? `
      <h3 class="affected-heading">Needs a new use</h3>
      <div class="list-card mb16">${needsUse.map(row).join("")}</div>` : ""}
    ${planned.length ? `
      <h3 class="affected-heading">Still planned for other meals</h3>
      <div class="list-card mb16">${planned.map(row).join("")}</div>` : ""}`;

}

export function changeText({ change_type: type, details }) {

  switch (type) {
    case "CREATED":
      return "Planned this meal";
    case "RENAMED":
      return `Renamed from ${details.from} to ${details.to}`;
    case "RESCHEDULED":
      return `Moved from ${mealWhenLabel(details.from_date, details.from_type).toLowerCase()} to ${mealWhenLabel(details.to_date, details.to_type).toLowerCase()}. Everyone is asked again who is eating.`;
    case "REMARKS_CHANGED":
      return details.removed ? "Removed the remarks" : "Changed the remarks";
    case "CANCELLED":
      return details.freed_count ? `Cancelled, freeing ${plural(details.freed_count, "reserved food")}` : "Cancelled";
    case "COMPLETED":
      return "Marked the meal finished";
    case "FOOD_RESERVED":
      return `Reserved ${qtyLabel(details.quantity, details.unit)} ${details.name}`;
    case "FOOD_CHANGED":
      return `Changed ${details.name} from ${qtyLabel(details.from, details.unit)} to ${qtyLabel(details.to, details.unit)}`;
    case "FOOD_RELEASED":
      return `Removed ${qtyLabel(details.quantity, details.unit)} ${details.name}`;
    case "RECIPE_CHOSEN":
      return `Chose the recipe ${details.name}`;
    case "ATTENDANCE_CHANGED":
      return details.attendance_status === "ATTENDING" ? "Said they are eating" : "Said they are not eating";
    case "WISH_ADDED":
      return `Wished for ${details.description}`;
    case "WISH_DECLINED":
      return `Said the wish ${details.description} can't be done this time`;
    default:
      return "Changed the meal";
  }

}

export function changeList(changes) {

  return `
    <div class="card timeline" id="meal-changes">
      ${changes.map(change => `
        <div class="timeline-item">
          <strong>${escapeHtml(changeText(change))}</strong>
          <p class="tiny">${escapeHtml(change.user_name || "A former member")}, ${escapeHtml(dateTimeLabel(change.created_at))}</p>
        </div>`).join("") || '<p class="muted">No changes yet.</p>'}
    </div>`;

}

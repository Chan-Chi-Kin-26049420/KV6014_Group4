import { route, state } from "../data/state.js";
import { allocateFood } from "../services/meals.js";
import { availableStorage, nameOf } from "../services/food.js";
import { apiRequest, householdPath } from "../services/api.js";
import { header, tabbar, mealNavigation } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { $, screenElement } from "../ui/dom.js";
import { submitForm } from "../ui/forms.js";
import { go } from "../ui/navigation.js";
import { addDaysISO, compareMeals, dateFromISO, escapeHtml, mealLabel, startOfWeekISO, todayISO } from "../utils/format.js";

export function renderMeals() {
  tabbar("meals");
  const selectedDate = route.params.date || "";
  const meals = state.meals
    .filter(meal => !selectedDate || meal.meal_date === selectedDate)
    .sort(compareMeals);

  const weekStart = startOfWeekISO(selectedDate || todayISO());
  const mealDates = new Set(state.meals.map(meal => meal.meal_date));
  const days = Array.from({ length: 7 }, (_, index) => {
    const key = addDaysISO(weekStart, index);
    return { date: dateFromISO(key), key };
  });
  const previousWeek = addDaysISO(weekStart, -7);
  const nextWeek = addDaysISO(weekStart, 7);
  const dates = [...new Set(meals.map(meal => meal.meal_date))];
  const dateLabel = date => dateFromISO(date).toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" });

  screenElement.innerHTML = `${header("Meals", `<button class="pill" data-go="add-meal" data-date="${escapeHtml(selectedDate || todayISO())}">＋ Add meal</button>`)}
    ${mealNavigation("meals")}
    <div class="week-heading"><button class="icon-btn ghost" data-go="meals" data-date="${previousWeek}" aria-label="Previous week">‹</button><div><strong>Plan once, eat well</strong><p class="tiny">${dateFromISO(weekStart).toLocaleDateString(undefined, { month: "long", year: "numeric" })}</p></div><button class="icon-btn ghost" data-go="meals" data-date="${nextWeek}" aria-label="Next week">›</button></div>
    <div class="calendar">${days.map(({ date, key }) => `<button class="day ${selectedDate === key ? "active" : ""} ${mealDates.has(key) ? "has" : ""}" data-go="meals" data-date="${key}" aria-label="${dateLabel(key)}" aria-pressed="${selectedDate === key}" ${key === todayISO() ? 'aria-current="date"' : ""}><span>${date.toLocaleDateString(undefined, { weekday: "short" })}</span>${date.getDate()}<span>${key === todayISO() ? "Today" : "·"}</span></button>`).join("")}</div>
    <div class="date-filter"><div class="field"><label for="meal-date">Choose date</label><input id="meal-date" type="date" value="${escapeHtml(selectedDate)}"></div><button class="link" data-go="meals">All dates</button></div>
    <div class="tip">${selectedDate ? dateLabel(selectedDate) : "All planned dates"} · ${meals.length} ${meals.length === 1 ? "meal" : "meals"}</div>
    ${dates.map(date => `<div class="section-head"><h2>${dateLabel(date)}</h2></div><div class="meal-list">${meals.filter(meal => meal.meal_date === date).map(meal => `<button class="meal-card" data-go="meal" data-id="${meal.meal_id}"><span class="meal-emoji" aria-hidden="true">${ICONS.meals}</span><div class="meal-card-body"><p class="tiny meal-type meal-type-pill">${mealLabel(meal.meal_type)}</p><strong>${escapeHtml(meal.description)}</strong><p class="tiny mt8">${meal.recipe_id ? escapeHtml(state.recipes.find(recipe => recipe.recipe_id === meal.recipe_id)?.name || "Linked recipe") : "View meal and reserved food"}</p></div><span class="pill">${mealLabel(meal.status)}</span></button>`).join("")}</div>`).join("") || `<p class="card muted mt16">${selectedDate ? "No meals for this date." : "No meals yet. Add a meal to get started."}</p>`}`;

  $("#meal-date").onchange = event => go("meals", { date: event.target.value }, false);
}

export function renderMeal() {
  tabbar("meals");
  const meal = state.meals.find(item => item.meal_id === route.params.id);
  if (!meal) return go("meals", {}, false);
  const householdId = state.household.household_id;
  const current = () => state.household?.household_id === householdId && route.name === "meal" && route.params.id === meal.meal_id;
  const base = householdPath(`/meals/${meal.meal_id}`);
  const editable = meal.status === "PLANNED";
  const recipe = state.recipes.find(item => item.recipe_id === meal.recipe_id);
  screenElement.innerHTML = `${header(escapeHtml(meal.description))}<p class="muted mb16">${meal.meal_date} · ${mealLabel(meal.meal_type)} · ${meal.status}</p>
    ${recipe || meal.remarks ? `<section class="card mb16">
      ${recipe ? `<button class="link" data-go="recipe" data-id="${recipe.recipe_id}">Recipe: ${escapeHtml(recipe.name)}</button>` : ""}
      ${meal.remarks ? `<p class="recipe-instructions mt8">${escapeHtml(meal.remarks)}</p>` : ""}
    </section>` : ""}
    <div class="card mb16"><h2 class="mb8">Attendance</h2><div id="attendance">Loading responses…</div></div>
    <div class="card mb16"><h2 class="mb8">Reserved food</h2><div id="allocations">Loading reservations…</div></div>
    ${editable ? `<form id="allocation-form" class="card"><h2 class="mb16">Reserve food</h2>
      <div class="field"><label for="allocation-storage">Food</label><select id="allocation-storage" name="storage" required><option value="">Choose food</option>${availableStorage().map(storage => `<option value="${storage.storage_id}">${escapeHtml(nameOf(storage))} (${escapeHtml(storage.unit)})</option>`).join("")}</select></div>
      <div class="field"><label for="allocation-quantity">Quantity in the selected food’s unit</label><input id="allocation-quantity" name="quantity" type="number" min="0.01" step="0.01" required></div>
      <p class="error mt12" role="alert" hidden></p><button class="btn btn-primary mt16" type="submit">Reserve food</button></form>` : ""}
    <button class="btn btn-soft mt16" data-go="meals" data-date="${meal.meal_date}">Back to meals</button>`;
  apiRequest(`${base}/allocations`).then(allocations => {
    if (!current()) return;
    $("#allocations").innerHTML = allocations.map(allocation => {
      const storage = state.storage.find(item => item.storage_id === allocation.storage_id);
      return `<p class="mb8">${escapeHtml(storage ? nameOf(storage) : "Food record")} · ${escapeHtml(allocation.allocated_quantity)} ${escapeHtml(storage?.unit || "")}</p>`;
    }).join("") || '<p class="muted">No food reserved.</p>';
  }).catch(error => { if (current()) $("#allocations").textContent = error.message; });
  apiRequest(`${base}/attendance`).then(responses => {
    if (!current()) return;
    const mine = responses.find(response => response.user_id === state.user.user_id);
    const attending = responses.filter(response => response.attendance_status === "ATTENDING").length;
    $("#attendance").innerHTML = `<p class="muted mb12">${attending} attending · Your response: ${mine ? mine.attendance_status === "ATTENDING" ? "Attending" : "Not attending" : "No response"}</p>
      ${editable ? '<form id="attendance-form"><div class="field"><label for="attendance-status">Your attendance</label><select id="attendance-status" name="status"><option value="ATTENDING">Attending</option><option value="NOT_ATTENDING">Not attending</option></select></div><p class="error mt12" role="alert" hidden></p><button class="btn btn-soft mt12" type="submit">Save attendance</button></form>' : ""}`;
    const form = $("#attendance-form");
    if (form) {
      if (mine) form.status.value = mine.attendance_status;
      form.onsubmit = event => {
        event.preventDefault();
        submitForm(form, async () => {
          await apiRequest(`${base}/attendance/me`, { method: "PUT", body: { attendance_status: form.status.value } });
          if (current()) go("meal", { id: meal.meal_id }, false);
        });
      };
    }
  }).catch(error => { if (current()) $("#attendance").textContent = error.message; });
  const form = $("#allocation-form");
  if (form) form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      await allocateFood(meal.meal_id, form.storage.value, form.quantity.value);
      if (current()) go("meal", { id: meal.meal_id }, false);
    });
  };
}

import { MEAL_TYPES } from "../config.js";
import { route, state } from "../data/state.js";
import { createMeal, allocateFood } from "../services/meals.js";
import { nameOf } from "../services/food.js";
import { apiRequest, householdPath } from "../services/api.js";
import { header, tabbar, householdSwitcher } from "../ui/components.js";
import { $, screenEl } from "../ui/dom.js";
import { submitForm } from "../ui/forms.js";
import { go } from "../ui/navigation.js";
import { escapeHtml, mealLabel, qtyLabel, todayISO } from "../utils/format.js";

export function renderMealPlan() {
  tabbar("meals");
  const selected = route.params.date || todayISO();
  const meals = state.meals.filter(meal => meal.meal_date === selected);
  screenEl.innerHTML = `${header("Meal plan")}
    <div class="field"><label for="meal-date">Date</label><input id="meal-date" type="date" value="${escapeHtml(selected)}"></div>
    <div class="card mb16">${meals.map(meal => `<button class="food-row food-link" data-go="meal" data-id="${meal.meal_id}"><div><strong>${escapeHtml(meal.description)}</strong><p class="tiny">${mealLabel(meal.meal_type)} · ${escapeHtml(meal.status)}</p></div><span class="pill">View</span></button>`).join("") || '<p class="muted">No meals planned for this date.</p>'}</div>
    <form id="meal-form" class="card"><h2 class="mb16">Plan a meal</h2>
      <div class="field"><label for="meal-description">Meal name</label><input id="meal-description" name="description" maxlength="200" required></div>
      <div class="field"><label for="meal-type">Meal</label><select id="meal-type" name="mealType">${MEAL_TYPES.map(type => `<option value="${type}">${mealLabel(type)}</option>`).join("")}</select></div>
      <div class="field"><label for="meal-recipe">Recipe (optional)</label><select id="meal-recipe" name="recipe"><option value="">No recipe</option>${state.recipes.map(recipe => `<option value="${recipe.recipe_id}">${escapeHtml(recipe.name)}</option>`).join("")}</select></div>
      <div class="field"><label for="meal-remarks">Remarks (optional)</label><textarea id="meal-remarks" name="remarks"></textarea></div>
      <p class="error mt12" role="alert" hidden></p><button class="btn btn-primary mt16" type="submit">Create meal</button></form>
      <button class="btn btn-soft mt16" data-go="recipes">Household recipes</button>`;
  $("#meal-date").onchange = event => go("meals", { date: event.target.value }, false);
  const form = $("#meal-form");
  form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      const meal = await createMeal({ meal_date: selected, meal_type: form.mealType.value,
        description: form.description.value.trim(), recipe_id: form.recipe.value || null,
        remarks: form.remarks.value.trim() || null });
      go("meal", { id: meal.meal_id });
    });
  };
}

export function renderMeal() {
  tabbar("meals");
  const meal = state.meals.find(item => item.meal_id === route.params.id);
  if (!meal) return go("meals", {}, false);
  const householdId = state.household.household_id;
  const current = () => state.household?.household_id === householdId && route.name === "meal" && route.params.id === meal.meal_id;
  const base = householdPath(`/meals/${meal.meal_id}`);
  const editable = meal.status === "PLANNED";
  screenEl.innerHTML = `${header(escapeHtml(meal.description))}<p class="muted mb16">${meal.meal_date} · ${mealLabel(meal.meal_type)} · ${meal.status}</p>
    <div class="card mb16"><h2 class="mb8">Attendance</h2><div id="attendance">Loading responses…</div></div>
    <div class="card mb16"><h2 class="mb8">Reserved food</h2><div id="allocations">Loading reservations…</div></div>
    ${editable ? `<form id="allocation-form" class="card"><h2 class="mb16">Reserve food</h2>
      <div class="field"><label for="allocation-storage">Food</label><select id="allocation-storage" name="storage" required><option value="">Choose food</option>${state.storage.map(storage => `<option value="${storage.storage_id}">${escapeHtml(nameOf(storage))} (${escapeHtml(storage.unit)})</option>`).join("")}</select></div>
      <div class="field"><label for="allocation-quantity">Quantity in the selected food’s unit</label><input id="allocation-quantity" name="quantity" type="number" min="0.01" step="0.01" required></div>
      <p class="error mt12" role="alert" hidden></p><button class="btn btn-primary mt16" type="submit">Reserve food</button></form>` : ""}
    <button class="btn btn-soft mt16" data-go="meals" data-date="${meal.meal_date}">Back to meal plan</button>`;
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
      ${editable ? '<form id="attendance-form"><label for="attendance-status">Your attendance</label><select id="attendance-status" name="status"><option value="ATTENDING">Attending</option><option value="NOT_ATTENDING">Not attending</option></select><p class="error mt12" role="alert" hidden></p><button class="btn btn-soft mt12" type="submit">Save attendance</button></form>' : ""}`;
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

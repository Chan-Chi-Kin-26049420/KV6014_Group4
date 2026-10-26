import { MEAL_TYPES } from "../config.js";
import { route, state } from "../data/state.js";
import { createMeal } from "../services/meals.js";
import { topbar } from "../ui/components.js";
import { $, screenElement, tabbarElement } from "../ui/dom.js";
import { submitForm } from "../ui/forms.js";
import { go } from "../ui/navigation.js";
import { escapeHtml, mealLabel, todayISO } from "../utils/format.js";

export function renderAddMeal() {
  tabbarElement.hidden = true;
  screenElement.classList.add("no-tabs");
  const selectedDate = route.params.date || todayISO();
  const householdId = state.household.household_id;
  const token = state.settings.token;

  screenElement.innerHTML = `${topbar("Add meal")}
    <form id="meal-form" class="card">
      <div class="field"><label for="new-meal-date">Date</label><input id="new-meal-date" name="mealDate" type="date" value="${escapeHtml(selectedDate)}" required></div>
      <div class="field"><label for="meal-description">Meal name</label><input id="meal-description" name="description" maxlength="200" required></div>
      <div class="field"><label for="meal-type">Meal type</label><select id="meal-type" name="mealType">${MEAL_TYPES.map(type => `<option value="${type}">${mealLabel(type)}</option>`).join("")}</select></div>
      <div class="field"><label for="meal-recipe">Recipe (optional)</label><select id="meal-recipe" name="recipe"><option value="">No recipe</option>${state.recipes.map(recipe => `<option value="${recipe.recipe_id}" ${recipe.recipe_id === route.params.id ? "selected" : ""}>${escapeHtml(recipe.name)}</option>`).join("")}</select></div>
      <div class="field"><label for="meal-remarks">Remarks (optional)</label><textarea id="meal-remarks" name="remarks"></textarea></div>
      <p class="error mt12" hidden></p><button class="btn btn-primary mt16" type="submit">Create meal</button>
    </form>
    <button class="btn btn-soft mt16" data-go="meals" data-date="${escapeHtml(selectedDate)}">Back to meals</button>`;

  const form = $("#meal-form");
  form.onsubmit = event => {
    event.preventDefault();
    return submitForm(form, async () => {
      const meal = await createMeal({
        meal_date: form.mealDate.value,
        meal_type: form.mealType.value,
        description: form.description.value.trim(),
        recipe_id: form.recipe.value || null,
        remarks: form.remarks.value.trim() || null
      });
      if (state.household?.household_id === householdId && state.settings.token === token && route.name === "add-meal") {
        go("meal", { id: meal.meal_id });
      }
    });
  };
}

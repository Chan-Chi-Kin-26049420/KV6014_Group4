import { MEAL_TYPES } from "../../data/options.js";
import { route } from "../../data/state.js";
import { createMeal } from "../../services/meals.js";
import { getRecipes } from "../../services/recipes.js";
import { hideTabbar, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField, selectField, textAreaField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { go } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, todayISO } from "../../utils/format.js";

export function renderAddMeal() {

  hideTabbar();

  // Opened from a date in the meal list or from a recipe
  const selectedDate = route.params.date || todayISO();
  const recipeId = route.params.id;

  loadScreen({ frame: topbar("Add meal"), label: "Loading recipes…" }, () => getRecipes(), (recipes, isCurrent) => {

    paint(`
      ${topbar("Add meal")}
      <form id="meal-form" class="card">
        ${inputField("Date", { id: "new-meal-date", name: "mealDate", type: "date", value: selectedDate, required: true })}
        ${inputField("Meal name", { id: "meal-description", name: "description", required: true, attributes: 'maxlength="200"' })}
        ${selectField("Meal type", { id: "meal-type", name: "mealType", options: MEAL_TYPES })}
        ${selectField("Recipe (optional)", { id: "meal-recipe", name: "recipe", value: recipeId, options: recipes.map(recipe => [recipe.recipe_id, recipe.name]), placeholder: "No recipe" })}
        ${textAreaField("Remarks (optional)", { id: "meal-remarks", name: "remarks" })}
        ${formError()}
        <button class="btn btn-primary mt16" type="submit">Create meal</button>
      </form>
      <button class="btn btn-soft mt16" data-go="meals" data-date="${escapeHtml(selectedDate)}">Back to meals</button>`);

    bindAddMeal(isCurrent);

  });

}

function bindAddMeal(isCurrent) {

  const form = $("#meal-form");
  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const meal = await createMeal({
        meal_date: form.mealDate.value,
        meal_type: form.mealType.value,
        description: form.description.value.trim(),
        recipe_id: form.recipe.value || null,
        remarks: form.remarks.value.trim() || null
      });

      if (isCurrent()) {
        go("meal", { id: meal.meal_id });
      }

    });

  };

}

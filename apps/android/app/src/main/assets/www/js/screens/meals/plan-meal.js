import { MEAL_TYPES } from "../../data/options.js";
import { rememberCurrentView, route } from "../../data/state.js";
import { chooseMealRecipe, getMeal, getMealWishes, planMealFromRecipe } from "../../services/meals.js";
import { getRecipe, getRecipeMatches } from "../../services/recipes.js";
import { hideTabbar, toast, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { checkField, formError, inputField, selectField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { mealWhenLabel } from "../../ui/labels.js";
import { go, goBack } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, plural, todayISO } from "../../utils/format.js";
import { ingredientLines } from "../recipes/ideas.js";

// An AI idea, new or a saved recipe it suggested, is handed to this page in memory with its meal and the wishes it caters for
let ideaToPlan = null;

export function planIdea(plan) {

  ideaToPlan = plan;
  go("plan-meal", { view: "meal", id: plan.mealId, text: "idea" });

}

// Use a recipe: for a meal already planned (from Find recipes), or as a new meal (from a recipe page)
// Its food at home is reserved and anything missing goes on the shopping list
export function renderPlanMeal() {

  hideTabbar();

  const forMeal = route.params.view === "meal";
  const plan = forMeal && route.params.text === "idea" ? ideaToPlan : null;

  if (forMeal && route.params.text === "idea" && plan?.mealId !== route.params.id) {
    return goBack("meals");
  }

  const isCurrent = rememberCurrentView("plan-meal");
  const title = forMeal ? "Use recipe" : "Plan meal";

  loadScreen({ frame: topbar(title), label: "Loading…" }, async () => {

    const recipeId = forMeal ? route.params.text : route.params.id;
    const [meal, wishes, match] = await Promise.all([
      forMeal ? getMeal(route.params.id) : null,
      forMeal ? getMealWishes(route.params.id) : [],
      plan ? plan.idea : findMatch(recipeId)
    ]);

    return { meal, wishes: wishes.filter(wish => wish.status === "OPEN"), match };

  }, ({ meal, wishes, match }) => {

    paint(`
      ${topbar(title)}
      <section class="card mb16">
        <h2>${escapeHtml(match.name)}</h2>
        ${match.reason ? `<p class="muted mt8">${escapeHtml(match.reason)}</p>` : ""}
        ${match.ingredients.length ? `<div class="mt12">${ingredientLines(match)}</div>` : ""}
      </section>

      <form id="plan-form" class="card">
        ${meal
          ? `<p class="plan-when"><span class="tiny">For</span><strong>${escapeHtml(meal.description)}</strong><span class="muted">${escapeHtml(mealWhenLabel(meal.meal_date, meal.meal_type))}</span></p>`
          : `${inputField("Date", { id: "plan-date", name: "mealDate", type: "date", value: todayISO(), required: true, attributes: `min="${todayISO()}"` })}
             ${selectField("Meal", { id: "plan-type", name: "mealType", value: "DINNER", options: MEAL_TYPES })}`}
        ${wishes.length ? `
          <fieldset class="field" id="plan-wishes">
            <legend>Which wishes does this cater for?</legend>
            ${wishes.map(wish => checkField(`${wish.description}, from ${wish.user_name}`, {
              name: "wish", value: wish.suggestion_id, checked: Boolean(plan?.idea.caters_for.includes(wish.suggestion_id))
            })).join("")}
          </fieldset>` : ""}
        <p class="tiny mb16">Food at home is reserved for the meal now. Anything missing goes on the shopping list.</p>
        ${formError()}
        <button class="btn btn-primary" type="submit">${meal ? "Use for this meal" : "Plan meal"}</button>
      </form>`);

    bindPlanForm(match, plan, meal, isCurrent);

  });

}

// A saved recipe with how the food at home covers it; a recipe nothing at home covers shows its plain ingredients
async function findMatch(recipeId) {

  const matches = await getRecipeMatches();
  const match = matches.find(item => item.recipe_id === recipeId);

  if (match) {
    return match;
  }

  const recipe = await getRecipe(recipeId);

  return {
    recipe_id: recipe.recipe_id,
    name: recipe.name,
    reason: null,
    ingredients: recipe.ingredients.map(ingredient => ({ ...ingredient, available: "0", missing: ingredient.quantity }))
  };

}

function bindPlanForm(match, plan, meal, isCurrent) {

  const form = $("#plan-form");

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const idea = plan?.idea;
      const planned = meal
        ? await chooseMealRecipe(meal.meal_id, {
          recipeId: idea ? idea.recipe_id : match.recipe_id,
          recipe: idea && !idea.recipe_id ? { name: idea.name, instructions: idea.instructions, servings: idea.servings, ingredients: idea.ingredients_to_save } : null,
          suggestionIds: [...form.querySelectorAll('input[name="wish"]:checked')].map(input => input.value)
        })
        : await planMealFromRecipe({ mealDate: form.mealDate.value, mealType: form.mealType.value, recipeId: match.recipe_id });

      if (!isCurrent()) {
        return;
      }

      ideaToPlan = null;
      toast(planned.missing.length ? `Recipe set. ${plural(planned.missing.length, "food")} to buy.` : "Recipe set with food from home.");
      go("meal", { id: planned.meal_id }, false);

    });

  };

}

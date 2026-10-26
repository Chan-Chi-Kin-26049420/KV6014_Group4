import { route, state } from "../data/state.js";
import { apiRequest, householdPath } from "../services/api.js";
import { header, tabbar, topbar } from "../ui/components.js";
import { $, screenElement } from "../ui/dom.js";
import { submitForm } from "../ui/forms.js";
import { go } from "../ui/navigation.js";
import { escapeHtml } from "../utils/format.js";

export function renderRecipes() {
  tabbar("meals");
  screenElement.innerHTML = `${header("Recipes")}
    <div class="card mb16">${state.recipes.map(recipe => `<button class="food-row food-link" data-go="recipe" data-id="${recipe.recipe_id}"><div><strong>${escapeHtml(recipe.name)}</strong><p class="tiny">${recipe.servings} servings</p></div><span class="pill">View</span></button>`).join("") || '<p class="muted">No recipes saved for this household.</p>'}</div>
    <form id="recipe-form" class="card"><h2 class="mb16">Add a recipe</h2>
      <div class="field"><label for="recipe-name">Name</label><input id="recipe-name" name="recipeName" required maxlength="200"></div>
      <div class="field"><label for="recipe-instructions">Instructions</label><textarea id="recipe-instructions" name="instructions" required></textarea></div>
      <div class="field"><label for="recipe-servings">Servings</label><input id="recipe-servings" name="servings" type="number" min="1" step="1" value="2" required></div>
      <p class="error mt12" hidden></p><button class="btn btn-primary mt16" type="submit">Save recipe</button></form>`;
  const form = $("#recipe-form");
  form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      const recipe = await apiRequest(householdPath("/recipes"), { method: "POST", body: {
        name: form.recipeName.value.trim(), instructions: form.instructions.value.trim(), servings: Number(form.servings.value), source_type: "USER"
      } });
      state.recipes.push(recipe);
      go("recipe", { id: recipe.recipe_id });
    });
  };
}
export function renderRecipe() {
  tabbar("meals");
  const recipe = state.recipes.find(item => item.recipe_id === route.params.id);
  if (!recipe) return go("recipes", {}, false);
  screenElement.innerHTML = `${topbar(escapeHtml(recipe.name))}<div class="card"><p class="muted mb16">${recipe.servings} servings</p><p class="recipe-instructions">${escapeHtml(recipe.instructions)}</p></div><button class="btn btn-primary mt16" data-go="meals">Choose a meal</button>`;
}

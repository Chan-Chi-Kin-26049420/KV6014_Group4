import { route, state } from "../data/state.js";
import { apiRequest, householdPath } from "../services/api.js";
import { topbar } from "../ui/components.js";
import { $, screenElement, tabbarElement } from "../ui/dom.js";
import { submitForm } from "../ui/forms.js";
import { go } from "../ui/navigation.js";

export function renderAddRecipe() {
  tabbarElement.hidden = true;
  screenElement.classList.add("no-tabs");
  const householdId = state.household.household_id;
  const token = state.settings.token;

  screenElement.innerHTML = `${topbar("Add recipe")}
    <form id="recipe-form" class="card">
      <div class="field"><label for="recipe-name">Name</label><input id="recipe-name" name="recipeName" required maxlength="200"></div>
      <div class="field"><label for="recipe-instructions">Instructions</label><textarea id="recipe-instructions" name="instructions" required></textarea></div>
      <div class="field"><label for="recipe-servings">Servings</label><input id="recipe-servings" name="servings" type="number" min="1" step="1" value="2" required></div>
      <p class="error mt12" hidden></p><button class="btn btn-primary mt16" type="submit">Save recipe</button>
    </form>
    <button class="btn btn-soft mt16" data-go="recipes">Back to recipes</button>`;

  const form = $("#recipe-form");
  form.onsubmit = event => {
    event.preventDefault();
    return submitForm(form, async () => {
      const recipe = await apiRequest(householdPath("/recipes"), {
        method: "POST",
        body: {
          name: form.recipeName.value.trim(),
          instructions: form.instructions.value.trim(),
          servings: Number(form.servings.value),
          source_type: "USER"
        }
      });
      if (state.household?.household_id !== householdId || state.settings.token !== token) return;
      state.recipes.push(recipe);
      if (route.name === "add-recipe") go("recipe", { id: recipe.recipe_id });
    });
  };
}

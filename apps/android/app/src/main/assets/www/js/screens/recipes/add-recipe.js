import { rememberCurrentView } from "../../data/state.js";
import { createRecipe } from "../../services/recipes.js";
import { hideTabbar, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField, textAreaField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { go } from "../../ui/navigation.js";
import { paint } from "../../ui/screen.js";

export function renderAddRecipe() {

  hideTabbar();

  const isCurrent = rememberCurrentView("add-recipe");

  paint(`
    ${topbar("Add recipe")}
    <form id="recipe-form" class="card">
      ${inputField("Name", { id: "recipe-name", name: "recipeName", required: true, attributes: 'maxlength="200"' })}
      ${textAreaField("Instructions", { id: "recipe-instructions", name: "instructions", required: true })}
      ${inputField("Servings", { id: "recipe-servings", name: "servings", type: "number", value: 2, required: true, attributes: 'min="1" step="1"' })}
      ${formError()}
      <button class="btn btn-primary mt16" type="submit">Save recipe</button>
    </form>
    <button class="btn btn-soft mt16" data-go="recipes">Back to recipes</button>`);

  const form = $("#recipe-form");
  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const recipe = await createRecipe({
        name: form.recipeName.value.trim(),
        instructions: form.instructions.value.trim(),
        servings: Number(form.servings.value)
      });

      if (isCurrent()) {
        go("recipe", { id: recipe.recipe_id });
      }

    });

  };

}

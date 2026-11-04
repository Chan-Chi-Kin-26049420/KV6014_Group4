import { unitOptions } from "../../data/options.js";
import { rememberCurrentView } from "../../data/state.js";
import { getFoodItems } from "../../services/food.js";
import { createRecipe } from "../../services/recipes.js";
import { hideTabbar, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField, textAreaField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { go } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";

// Ingredients are optional; with them, Meal ideas can match the recipe to food at home
export function renderAddRecipe() {

  hideTabbar();

  const isCurrent = rememberCurrentView("add-recipe");

  loadScreen({ frame: topbar("Add recipe"), label: "Loading your food list…" }, () => getFoodItems(), items => {

    const names = [...new Set(items.map(item => item.name))];
    const units = unitOptions(items.map(item => item.default_unit));

    paint(`
      ${topbar("Add recipe")}
      <form id="recipe-form">
        <section class="card food-form-section">
          ${inputField("Name", { id: "recipe-name", name: "recipeName", required: true, attributes: 'maxlength="200"' })}
          ${textAreaField("Instructions", { id: "recipe-instructions", name: "instructions", required: true })}
          ${inputField("Servings", { id: "recipe-servings", name: "servings", type: "number", value: 2, required: true, attributes: 'min="1" step="1"' })}
        </section>

        <section class="card food-form-section">
          <h2 class="mb8">Ingredients</h2>
          <p class="tiny mb16">Optional. With ingredients, Meal ideas can suggest this recipe when you have the food.</p>
          <div id="ingredient-rows">${ingredientRow(0, names, units)}</div>
          <button class="btn btn-soft" type="button" id="add-ingredient">Add ingredient</button>
        </section>

        ${formError()}
        <button class="btn btn-primary mt16" type="submit">Save recipe</button>
      </form>`);

    bindRecipeForm(names, units, isCurrent);

  });

}

function ingredientRow(index, names, units) {

  return `
    <div class="ingredient-row" data-ingredient="${index}">
      ${inputField("Food", { id: `ingredient-name-${index}`, options: names, attributes: 'maxlength="100" data-part="name"' })}
      <div class="ingredient-amount">
        ${inputField("Quantity", { id: `ingredient-quantity-${index}`, type: "number", attributes: 'min="0.01" step="0.01" data-part="quantity"' })}
        ${inputField("Unit", { id: `ingredient-unit-${index}`, options: units, attributes: 'maxlength="20" data-part="unit"' })}
      </div>
      <button class="btn btn-text" type="button" data-remove-ingredient="${index}">Remove ingredient</button>
    </div>`;

}

// Rows left empty are ignored; a row with a name needs its quantity and unit
function readIngredients(form) {

  const ingredients = [];

  form.querySelectorAll("[data-ingredient]").forEach(row => {

    const value = part => row.querySelector(`[data-part="${part}"]`).value.trim();
    const name = value("name");

    if (!name && !value("quantity") && !value("unit")) {
      return;
    }

    if (!name || !value("quantity") || !value("unit")) {
      throw new Error("Each ingredient needs a food, a quantity and a unit.");
    }

    ingredients.push({ name, quantity: value("quantity"), unit: value("unit") });

  });

  return ingredients;

}

function bindRecipeForm(names, units, isCurrent) {

  const form = $("#recipe-form");
  let nextRow = 1;

  $("#add-ingredient").onclick = () => {
    $("#ingredient-rows").insertAdjacentHTML("beforeend", ingredientRow(nextRow, names, units));
    $(`#ingredient-name-${nextRow}`).focus();
    nextRow += 1;
  };

  form.addEventListener("click", event => {
    const remove = event.target.closest("[data-remove-ingredient]");
    if (remove) {
      remove.closest("[data-ingredient]").remove();
    }
  });

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const recipe = await createRecipe({
        name: form.recipeName.value.trim(),
        instructions: form.instructions.value.trim(),
        servings: Number(form.servings.value),
        ingredients: readIngredients(form)
      });

      if (isCurrent()) {
        go("recipe", { id: recipe.recipe_id }, false);
      }

    });

  };

}

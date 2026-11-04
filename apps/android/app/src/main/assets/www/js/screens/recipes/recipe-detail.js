import { route } from "../../data/state.js";
import { getRecipe } from "../../services/recipes.js";
import { tabbar, topbar } from "../../ui/components.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, qtyLabel } from "../../utils/format.js";

export function renderRecipe() {

  tabbar("meals");

  loadScreen({ frame: topbar("Recipe"), label: "Loading recipe…" }, () => getRecipe(route.params.id), recipe => paint(`
    ${topbar(escapeHtml(recipe.name))}
    <section class="mini-hero">
      <div class="row gap12"><span class="recipe-thumb" aria-hidden="true">🍲</span><h2>${escapeHtml(recipe.name)}</h2></div>
    </section>

    ${recipe.ingredients.length ? `
      <h2 class="mb8">Ingredients</h2>
      <div class="card mb16">
        ${recipe.ingredients.map(ingredient => `<p class="row between gap8 mb8"><span>${escapeHtml(ingredient.name)}</span><strong>${qtyLabel(ingredient.quantity, ingredient.unit)}</strong></p>`).join("")}
      </div>` : ""}

    <h2 class="mb8">Method</h2>
    <div class="card">
      <p class="muted mb16">${recipe.servings} servings</p>
      <p class="recipe-instructions">${escapeHtml(recipe.instructions)}</p>
    </div>

    <button class="btn btn-primary mt16" data-go="plan-meal" data-id="${recipe.recipe_id}">Plan this recipe</button>
    <button class="btn btn-text mt8" data-go="add-meal" data-id="${recipe.recipe_id}">Add a meal with this recipe yourself</button>`));

}

import { route, state } from "../data/state.js";
import { header, tabbar, topbar, mealNavigation } from "../ui/components.js";
import { screenElement } from "../ui/dom.js";
import { go } from "../ui/navigation.js";
import { escapeHtml } from "../utils/format.js";

export function renderRecipes() {
  tabbar("meals");
  screenElement.innerHTML = `${header("Recipes", '<button class="pill" data-go="add-recipe">Add recipe</button>')}
    ${mealNavigation("recipes")}
    <div class="recipe-list">${state.recipes.map(recipe => `<button class="card list-row" data-go="recipe" data-id="${recipe.recipe_id}"><div><strong>${escapeHtml(recipe.name)}</strong><p class="tiny">${recipe.servings} servings</p></div><span class="pill">View ›</span></button>`).join("") || '<p class="card muted">No recipes yet. Add a recipe to use in your meals.</p>'}</div>`;
}

export function renderRecipe() {
  tabbar("meals");
  const recipe = state.recipes.find(item => item.recipe_id === route.params.id);
  if (!recipe) return go("recipes", {}, false);
  screenElement.innerHTML = `${topbar(escapeHtml(recipe.name))}<div class="card"><p class="muted mb16">${recipe.servings} servings</p><p class="recipe-instructions">${escapeHtml(recipe.instructions)}</p></div><button class="btn btn-primary mt16" data-go="add-meal" data-id="${recipe.recipe_id}">Add meal using this recipe</button>`;
}

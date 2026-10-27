import { route, state } from "../data/state.js";
import { header, tabbar, topbar, mealNavigation, emptyState } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { screenElement } from "../ui/dom.js";
import { go } from "../ui/navigation.js";
import { escapeHtml } from "../utils/format.js";

export function renderRecipes() {
  tabbar("meals");
  screenElement.innerHTML = `${header("Recipes", '<button class="pill" data-go="add-recipe">Add recipe</button>')}
    ${mealNavigation("recipes")}
    <div class="recipe-list">${state.recipes.map(recipe => `<button class="recipe-card" data-go="recipe" data-id="${recipe.recipe_id}"><span class="recipe-thumb" aria-hidden="true">🍲</span><div class="grow"><strong class="food-name">${escapeHtml(recipe.name)}</strong><p class="tiny">${recipe.servings} servings</p><p class="food-meta">${escapeHtml(recipe.instructions.slice(0, 70))}${recipe.instructions.length > 70 ? "…" : ""}</p></div><span class="chev" aria-hidden="true">${ICONS.chevron}</span></button>`).join("") || emptyState("No recipes yet", "Save a recipe to use in your household meals.", "Create your first recipe", "add-recipe")}</div>`;
}

export function renderRecipe() {
  tabbar("meals");
  const recipe = state.recipes.find(item => item.recipe_id === route.params.id);
  if (!recipe) return go("recipes", {}, false);
  screenElement.innerHTML = `${topbar(escapeHtml(recipe.name))}<section class="mini-hero"><div class="row gap12"><span class="recipe-thumb" aria-hidden="true">🍲</span><h2>${escapeHtml(recipe.name)}</h2></div></section><div class="card"><p class="muted mb16">${recipe.servings} servings</p><p class="recipe-instructions">${escapeHtml(recipe.instructions)}</p></div><button class="btn btn-primary mt16" data-go="add-meal" data-id="${recipe.recipe_id}">Add meal using this recipe</button>`;
}

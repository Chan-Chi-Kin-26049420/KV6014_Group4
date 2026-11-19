import { getRecipes } from "../../services/recipes.js";
import { ICONS } from "../../ui/assets.js";
import { emptyState, header, mealNavigation, sectionHead, tabbar } from "../../ui/components.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";

const FRAME = `${header("Recipes", `<button class="icon-btn green" data-go="add-recipe" aria-label="Add recipe">${ICONS.plus}</button>`)}${mealNavigation("recipes")}${sectionHead("Your recipes", '<button class="link" data-go="recipe-ideas">Suggest recipes</button>')}`;

export function renderRecipes() {

  tabbar("meals");

  loadScreen({ frame: FRAME, label: "Loading recipes…" }, () => getRecipes(), recipes => paint(`
    ${FRAME}
    <div class="recipe-list">
      ${recipes.map(recipeCard).join("") || emptyState("No recipes yet", "Save a recipe to use in your household meals.", "Create your first recipe", "add-recipe")}
    </div>`));

}

function recipeCard(recipe) {

  const preview = recipe.instructions.length > 70 ? `${recipe.instructions.slice(0, 70)}…` : recipe.instructions;

  return `
    <button class="recipe-card" data-go="recipe" data-id="${recipe.recipe_id}">
      <span class="recipe-thumb" aria-hidden="true">🍲</span>
      <div class="grow">
        <strong class="food-name">${escapeHtml(recipe.name)}</strong>
        <p class="tiny">${recipe.servings} servings</p>
        <p class="food-meta">${escapeHtml(preview)}</p>
      </div>
      <span class="chev" aria-hidden="true">${ICONS.chevron}</span>
    </button>`;

}

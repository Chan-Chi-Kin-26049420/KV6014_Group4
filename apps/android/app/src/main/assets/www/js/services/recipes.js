import { UPDATE_REQUEST_TIMEOUT_MS } from "../config.js";
import { todayISO } from "../utils/format.js";
import { apiRequest, householdPath } from "./api.js";

// Create

export async function saveRecipeIdea(idea) {

  return apiRequest(householdPath("/recipes"), {
    method: "POST",
    body: { name: idea.name, instructions: idea.instructions, servings: idea.servings, ingredients: idea.ingredients_to_save, source_type: "AI" }
  });

}

export async function createRecipe(data) {

  return apiRequest(householdPath("/recipes"), {
    method: "POST", body: { ...data, source_type: "USER" }
  });

}

// Read

export async function getRecipes() {

  return apiRequest(householdPath("/recipes"));

}

export async function getRecipe(recipeId) {

  return apiRequest(householdPath(`/recipes/${recipeId}`));

}

export async function getRecipeMatches() {

  return apiRequest(householdPath("/recipes/matches"));

}

export async function getRecipeIdeas({ mealId = null, goal = "USE_UP_FOOD", request = null, exclude = [] }) {

  return apiRequest(householdPath("/recipes/ideas"), {
    method: "POST",
    body: { meal_id: mealId, goal, request, local_date: todayISO(), exclude },
    timeoutMs: UPDATE_REQUEST_TIMEOUT_MS
  });

}

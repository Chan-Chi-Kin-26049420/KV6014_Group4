import { UPDATE_REQUEST_TIMEOUT_MS } from "../config.js";
import { todayISO } from "../utils/format.js";
import { apiRequest, householdPath } from "./api.js";

// Create

// An AI Helper idea kept as a household recipe, with its ingredients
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

// One recipe with its ingredients
export async function getRecipe(recipeId) {

  return apiRequest(householdPath(`/recipes/${recipeId}`));

}

// The household's recipes the food at home can make, closest first
export async function getRecipeMatches() {

  return apiRequest(householdPath("/recipes/matches"));

}

// AI Helper's ideas from food that is not reserved; ideas already turned down are left out
// Ideas for a planned meal, to use up food (USE_UP_FOOD) or cater for its members' wishes (MEMBER_WISHES),
// or general ones for what the member fancies; without a request, general ideas use up food at home
export async function getRecipeIdeas({ mealId = null, goal = "USE_UP_FOOD", request = null, exclude = [] }) {

  return apiRequest(householdPath("/recipes/ideas"), {
    method: "POST",
    body: { meal_id: mealId, goal, request, local_date: todayISO(), exclude },
    timeoutMs: UPDATE_REQUEST_TIMEOUT_MS
  });

}

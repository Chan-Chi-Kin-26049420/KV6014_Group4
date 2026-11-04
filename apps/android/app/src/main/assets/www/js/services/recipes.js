import { apiRequest, householdPath } from "./api.js";

// Create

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

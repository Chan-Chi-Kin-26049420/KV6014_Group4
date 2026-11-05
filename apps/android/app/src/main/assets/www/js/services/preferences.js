import { apiRequest, householdPath } from "./api.js";

// Read

// My diets, allergies, foods to avoid and note, with the households that can see them
export async function getMyFoodPreferences() {

  return apiRequest("/users/me/food-preferences");

}

// Preferences the members of the current household share with it
export async function getSharedFoodPreferences() {

  return apiRequest(householdPath("/food-preferences"));

}

// Update

export async function updateMyFoodPreferences(preferences) {

  return apiRequest("/users/me/food-preferences", { method: "PUT", body: preferences });

}

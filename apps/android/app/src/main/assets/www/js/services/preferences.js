import { apiRequest, householdPath } from "./api.js";

// Read

export async function getMyFoodPreferences() {

  return apiRequest("/users/me/food-preferences");

}

export async function getSharedFoodPreferences() {

  return apiRequest(householdPath("/food-preferences"));

}

// Update

export async function updateMyFoodPreferences(preferences) {

  return apiRequest("/users/me/food-preferences", { method: "PUT", body: preferences });

}

import { MEAL_TYPES } from "../data/options.js";
import { todayISO } from "../utils/format.js";
import { apiRequest, householdPath } from "./api.js";

// Create

// The local date lets the backend reject meals planned for a past day
export async function createMeal(data) {

  return apiRequest(householdPath("/meals"), { method: "POST", body: { ...data, local_date: todayISO() } });

}

// Plan a meal from a saved recipe or a new idea; the backend reserves the food at home it needs
// A new meal from a saved recipe; its food at home is reserved and anything missing is to buy
export async function planMealFromRecipe({ mealDate, mealType, recipeId }) {

  return apiRequest(householdPath("/meals/from-recipe"), {
    method: "POST",
    body: { meal_date: mealDate, local_date: todayISO(), meal_type: mealType, recipe_id: recipeId }
  });

}

// Cook a saved recipe or an AI idea for a planned meal, catering for any of its members' wishes
export async function chooseMealRecipe(mealId, { recipeId = null, recipe = null, suggestionIds = [] }) {

  return apiRequest(householdPath(`/meals/${mealId}/recipe`), {
    method: "POST",
    body: {
      local_date: todayISO(),
      recipe_id: recipeId,
      recipe: recipe ? { ...recipe, source_type: "AI" } : null,
      suggestion_ids: suggestionIds
    }
  });

}

// Say what you would like to eat
// A wish is for a planned meal, such as beef for tonight's dinner
export async function addMealSuggestion(mealId, description) {

  return apiRequest(householdPath(`/meals/${mealId}/suggestions`), {
    method: "POST",
    body: { description, local_date: todayISO() }
  });

}

// Read

export async function getMeals() {

  return apiRequest(householdPath("/meals"));

}

export async function getMeal(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}`));

}

// What members would like to eat that has not been planned yet

// Every wish for one meal, with whether it was catered for
export async function getMealWishes(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}/suggestions`));

}

export async function getMealAllocations(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}/allocations`));

}

// What changed in the meal and who changed it, newest first
export async function getMealChanges(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}/changes`));

}

export async function getMealAttendance(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}/attendance`));

}

function plannedMeals(meals) {

  return meals.filter(meal => meal.status === "PLANNED");

}

// Planned and not in the past, so wishes and recipes can still change
export function isUpcomingMeal(meal) {

  return meal.status === "PLANNED" && meal.meal_date >= todayISO();

}

export function nextPlannedMeal(meals) {

  return plannedMeals(meals).filter(meal => meal.meal_date >= todayISO()).sort(compareMeals)[0];

}

// Sort by date, then by the order of meals in a day
export function compareMeals(first, second) {

  return first.meal_date.localeCompare(second.meal_date)
    || MEAL_TYPES.indexOf(first.meal_type) - MEAL_TYPES.indexOf(second.meal_type);

}

// Update

// Mark a meal finished with how much of each reserved food was actually used
export async function completeMeal(mealId, used) {

  return apiRequest(householdPath(`/meals/${mealId}/complete`), {
    method: "POST", body: { local_date: todayISO(), used }
  });

}

// Only the fields given change; moving the meal asks members again who is eating
export async function updateMeal(mealId, changes) {

  return apiRequest(householdPath(`/meals/${mealId}`), {
    method: "PATCH", body: { ...changes, local_date: todayISO() }
  });

}

// Frees the meal's reserved food and returns it, with any other meal still using it
export async function cancelMeal(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}/cancel`), { method: "POST" });

}

// Set the reserved amount of each listed food (zero frees it), all at once; returns each food that changed,
// with how much is free before and after and the other meals still using it
export async function updateMealAllocations(mealId, allocations) {

  return apiRequest(householdPath(`/meals/${mealId}/allocations`), { method: "PATCH", body: { allocations } });

}

// A wish the meal cannot cater for this time
export async function declineMealSuggestion(mealId, suggestionId) {

  return apiRequest(householdPath(`/meals/${mealId}/suggestions/${suggestionId}/decline`), { method: "POST" });

}

export async function saveMyAttendance(mealId, attendanceStatus) {

  return apiRequest(householdPath(`/meals/${mealId}/attendance/me`), {
    method: "PUT", body: { attendance_status: attendanceStatus }
  });

}

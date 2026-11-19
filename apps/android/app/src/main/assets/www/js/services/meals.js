import { MEAL_TYPES } from "../data/options.js";
import { todayISO } from "../utils/format.js";
import { apiRequest, householdPath } from "./api.js";

// Create

export async function createMeal(data) {

  return apiRequest(householdPath("/meals"), { method: "POST", body: { ...data, local_date: todayISO() } });

}

export async function planMealFromRecipe({ mealDate, mealType, recipeId }) {

  return apiRequest(householdPath("/meals/from-recipe"), {
    method: "POST",
    body: { meal_date: mealDate, local_date: todayISO(), meal_type: mealType, recipe_id: recipeId }
  });

}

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

export async function getMealWishes(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}/suggestions`));

}

export async function getMealAllocations(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}/allocations`));

}

export async function getMealChanges(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}/changes`));

}

export async function getMealAttendance(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}/attendance`));

}

function plannedMeals(meals) {

  return meals.filter(meal => meal.status === "PLANNED");

}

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

export async function completeMeal(mealId, used) {

  return apiRequest(householdPath(`/meals/${mealId}/complete`), {
    method: "POST", body: { local_date: todayISO(), used }
  });

}

export async function updateMeal(mealId, changes) {

  return apiRequest(householdPath(`/meals/${mealId}`), {
    method: "PATCH", body: { ...changes, local_date: todayISO() }
  });

}

export async function cancelMeal(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}/cancel`), { method: "POST" });

}

export async function updateMealAllocations(mealId, allocations) {

  return apiRequest(householdPath(`/meals/${mealId}/allocations`), { method: "PATCH", body: { allocations } });

}

export async function declineMealSuggestion(mealId, suggestionId) {

  return apiRequest(householdPath(`/meals/${mealId}/suggestions/${suggestionId}/decline`), { method: "POST" });

}

export async function saveMyAttendance(mealId, attendanceStatus) {

  return apiRequest(householdPath(`/meals/${mealId}/attendance/me`), {
    method: "PUT", body: { attendance_status: attendanceStatus }
  });

}

import { MEAL_TYPES } from "../data/options.js";
import { todayISO } from "../utils/format.js";
import { apiRequest, householdPath } from "./api.js";

// Create

// The local date lets the backend reject meals planned for a past day
export async function createMeal(data) {

  return apiRequest(householdPath("/meals"), { method: "POST", body: { ...data, local_date: todayISO() } });

}

export async function allocateFood(mealId, storageId, quantity) {

  return apiRequest(householdPath(`/meals/${mealId}/allocations`), {
    method: "POST", body: { storage_id: storageId, allocated_quantity: quantity }
  });

}

// Read

export async function getMeals() {

  return apiRequest(householdPath("/meals"));

}

export async function getMeal(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}`));

}

export async function getMealAllocations(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}/allocations`));

}

export async function getMealAttendance(mealId) {

  return apiRequest(householdPath(`/meals/${mealId}/attendance`));

}

function plannedMeals(meals) {

  return meals.filter(meal => meal.status === "PLANNED");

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

export async function saveMyAttendance(mealId, attendanceStatus) {

  return apiRequest(householdPath(`/meals/${mealId}/attendance/me`), {
    method: "PUT", body: { attendance_status: attendanceStatus }
  });

}

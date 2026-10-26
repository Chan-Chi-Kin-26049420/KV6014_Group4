import { state } from "../data/state.js";
import { refreshFood } from "./food.js";
import { apiRequest, householdPath } from "./api.js";

export async function createMeal(data) {

  const householdId = state.household.household_id;
  const meal = await apiRequest(householdPath("/meals"), { method: "POST", body: data });
  
  if (state.household?.household_id === householdId) state.meals.push(meal);
  return meal;

}

export async function allocateFood(mealId, storageId, quantity) {
  
  const householdId = state.household.household_id;
  const base = householdPath();
  const allocation = await apiRequest(`${base}/meals/${mealId}/allocations`, {
    method: "POST", body: { storage_id: storageId, allocated_quantity: quantity }
  });

  await refreshFood(householdId, `${base}/food`);
  return allocation;
  
}

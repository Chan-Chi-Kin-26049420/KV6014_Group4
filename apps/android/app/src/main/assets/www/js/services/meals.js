import { state } from "../data/state.js";
import { refreshFood } from "./food.js";
import { apiRequest, householdPath } from "./api.js";

// ===== 餐點資料 =====
// 建立餐點：meal_date + meal_type + description，可選 recipe_id 和 remarks。
export async function createMeal(data) {
  const householdId = state.household.household_id;
  const meal = await apiRequest(householdPath("/meals"), { method: "POST", body: data });
  if (state.household?.household_id === householdId) state.meals.push(meal);
  return meal;
}

// 為某一餐預留食材：不會立刻扣庫存，只是把數量"鎖定"給這一餐。
// 預留後重新整理庫存，因為"可用量/未計劃"會發生變化。
export async function allocateFood(mealId, storageId, quantity) {
  const householdId = state.household.household_id;
  const base = householdPath();
  const allocation = await apiRequest(`${base}/meals/${mealId}/allocations`, {
    method: "POST", body: { storage_id: storageId, allocated_quantity: quantity }
  });
  await refreshFood(householdId, `${base}/food`);
  return allocation;
}

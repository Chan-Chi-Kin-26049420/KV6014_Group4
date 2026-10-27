import { state } from "../data/state.js";
import { apiRequest, householdPath } from "./api.js";

// ===== 食物資料 =====
// 後端把"食物種類"（food_items）和"某一次購買/存放"（food_storage）分開：
//   item    = 菠菜、雞蛋這種字典項，同一個名字只建一次；
//   storage = 一袋 500g 菠菜，有自己的數量、位置、是否開封、是否剩菜。
// 介面主要操作 storage，顯示名字時再透過 fooditem_id 找回 item。

export function itemById(id) { return state.items.find(item => item.fooditem_id === id); }
export function storageById(id) { return state.storage.find(storage => storage.storage_id === id); }
export function nameOf(storage) { return itemById(storage.fooditem_id)?.name || "Food"; }
export function categoryOf(storage) { return itemById(storage.fooditem_id)?.category || "Other"; }
export function availableStorage() { return state.storage.filter(storage => storage.status === "AVAILABLE"); }

// 「還沒被任何餐點預留」的食材。
// 後端的 unplanned 只保證「仍有剩餘量」，已預留的紀錄也會回傳，
// 所以這裡再排除 allocated_quantity > 0 的紀錄，讓首頁與購物頁的文案正確。
export function unreservedStorage() {
  return state.unplanned.filter(storage => !Number(storage.allocated_quantity || 0));
}

// 標記為剩菜：只改 is_leftover 標誌，不扣數量。
export async function markLeftover(storage, isLeftover = true) {
  return updateStorage(storage, { is_leftover: isLeftover });
}

// 新增庫存的完整流程：
// 1. 如果這個名字已經存在，複用原來的 food_item（避免重複字典項）；
// 2. 否則先建立 food_item；
// 3. 再建立一條 storage 記錄（數量、單位、位置、狀態）；
// 4. 最後重新拉取庫存，保證列表和"未計劃"列表都是最新的。
export async function createStorage(data) {
  const householdId = state.household.household_id;
  const base = householdPath("/food");
  let item = state.items.find(candidate => candidate.name.toLowerCase() === data.name.toLowerCase());
  if (!item) {
    item = await apiRequest(`${base}/items`, { method: "POST", body: {
      name: data.name, category: data.category, default_unit: data.unit
    } });
    if (state.household?.household_id === householdId) state.items.push(item);
  }
  const storage = await apiRequest(`${base}/storage`, { method: "POST", body: {
    fooditem_id: item.fooditem_id, current_quantity: data.quantity, unit: data.unit,
    is_opened: data.is_opened, food_state: data.food_state, is_leftover: data.is_leftover,
    storage_location: data.location || null
  } });
  await refreshFood(householdId, base);
  return storage;
}

// 修改庫存欄位（數量、位置、生熟、開封、剩菜）。
// 先只把"真正發生變化"的欄位傳給後端（由呼叫方計算 changes），減少無意義寫入。
export async function updateStorage(storage, changes) {
  const base = householdPath("/food");
  const updated = await apiRequest(`${base}/storage/${storage.storage_id}`, {
    method: "PATCH", body: changes
  });
  Object.assign(storage, updated);
  await refreshFood(storage.household_id, base);
  if (state.household?.household_id === storage.household_id && !storageById(storage.storage_id)) state.storage.push(updated);
  return updated;
}

// 吃掉或丟棄一部分食物：action 只能是 consume / discard。
// 後端會返回更新後的 storage（數量減少，必要時狀態變成 CONSUMED / DISCARDED）。
export async function reduceStorage(storage, quantity, action) {
  if (!["consume", "discard"].includes(action)) throw new Error("Unknown stock action.");
  const base = householdPath("/food");
  const updated = await apiRequest(`${base}/storage/${storage.storage_id}/${action}`, {
    method: "POST", body: { quantity }
  });
  Object.assign(storage, updated);
  await refreshFood(storage.household_id, base);
  if (state.household?.household_id === storage.household_id && !storageById(storage.storage_id)) state.storage.push(updated);
  return updated;
}

// 寫入操作後統一重新整理兩份列表：
//   storage   —— 全部庫存（包含已用完/已丟棄，用於歷史記錄）；
//   unplanned —— 還沒被任何餐點預留的庫存（用於首頁和購物檢查）。
export async function refreshFood(householdId, base) {
  const [storage, unplanned] = await Promise.all([
    apiRequest(`${base}/storage`), apiRequest(`${base}/storage/unplanned`)
  ]);
  if (state.household?.household_id === householdId) Object.assign(state, { storage, unplanned });
}

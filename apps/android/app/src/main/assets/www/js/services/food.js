import { state } from "../data/state.js";
import { apiRequest, householdPath } from "./api.js";

export function itemById(id) { 
  return state.items.find(item => item.fooditem_id === id); 
}

export function nameOf(storage) { 
  return itemById(storage.fooditem_id)?.name || "Food"; 
}

export function storageById(id) { 
  return state.storage.find(storage => storage.storage_id === id); 
}

export function availableStorage() { 
  return state.storage.filter(storage => storage.status === "AVAILABLE"); 
}

export async function createStorage(data) {

  const householdId = state.household.household_id;
  const base = householdPath("/food");

  let item = state.items.find(candidate => candidate.name.toLowerCase() === data.name.toLowerCase());

  if (!item) {

    item = await apiRequest(`${base}/items`,
       { method: "POST", 
         body: {
          name: data.name, 
          category: data.category, 
          default_unit: data.unit
         } 
       });

    if (state.household?.household_id === householdId) state.items.push(item);

  }

  const storage = await apiRequest(`${base}/storage`, 
    { method: "POST", 
      body: {
        fooditem_id: 
        item.fooditem_id, 
        current_quantity: data.quantity, 
        unit: data.unit,
        is_opened: data.is_opened, 
        food_state: data.food_state, 
        is_leftover: data.is_leftover,
        storage_location: data.location || null
      } 
    });

  await refreshFood(householdId, base);

  return storage;

}

export async function updateStorage(storage, changes) {

  const base = householdPath("/food");

  const updated = await apiRequest(`${base}/storage/${storage.storage_id}`, 
    { method: "PATCH",
      body: changes
    });

  Object.assign(storage, updated);

  await refreshFood(storage.household_id, base);

  if (state.household?.household_id === storage.household_id && !storageById(storage.storage_id)) state.storage.push(updated);

  return updated;

}

export async function reduceStorage(storage, quantity, action) {

  if (!["consume", "discard"].includes(action)) throw new Error("Unknown stock action.");

  const base = householdPath("/food");

  const updated = await apiRequest(`${base}/storage/${storage.storage_id}/${action}`, 
    { method: "POST", 
      body: { quantity }
    });

  Object.assign(storage, updated);

  await refreshFood(storage.household_id, base);

  if (state.household?.household_id === storage.household_id && !storageById(storage.storage_id)) state.storage.push(updated);

  return updated;

}

export async function refreshFood(householdId, base) {
  
  const [storage, unplanned] = await Promise.all([
    apiRequest(`${base}/storage`), 
    apiRequest(`${base}/storage/unplanned`)
  ]);

  if (state.household?.household_id === householdId) Object.assign(state, { storage, unplanned });

}

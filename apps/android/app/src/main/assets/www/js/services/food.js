import { todayISO } from "../utils/format.js";
import { apiRequest, householdPath } from "./api.js";

// Create

export async function createStorage(data) {

  const base = householdPath("/food");

  // The backend returns the existing item when the household already has this name
  const item = await apiRequest(`${base}/items`, {
    method: "POST",
    body: { name: data.name, category: data.category || null, default_unit: data.unit }
  });

  return apiRequest(`${base}/storage`, {
    method: "POST",
    body: {
      fooditem_id: item.fooditem_id,
      current_quantity: data.quantity,
      unit: data.unit,
      is_opened: data.is_opened,
      food_state: data.food_state,
      is_leftover: data.is_leftover,
      storage_location: data.location || null
    }
  });

}

export async function convertFood(data) {

  return apiRequest(householdPath("/food/conversions"), { method: "POST", body: data });

}

// Read

export async function getFoodItems() {

  return apiRequest(householdPath("/food/items"));

}

export async function getFoodStock({ unplanned = false } = {}) {

  const [available, unplannedStock] = await Promise.all([
    apiRequest(householdPath("/food/storage")),
    unplanned ? apiRequest(householdPath("/food/storage/unplanned")) : []
  ]);

  return { available, unplanned: unplannedStock };

}

export async function getFoodNeeds() {

  return apiRequest(`${householdPath("/food/needs")}?local_date=${todayISO()}`);

}

export async function getStorage(storageId) {

  return apiRequest(householdPath(`/food/storage/${storageId}`));

}

export async function getStorageAvailability(storageId) {

  return apiRequest(householdPath(`/food/storage/${storageId}/availability`));

}

export async function getStorageConversions(storageId) {

  return apiRequest(householdPath(`/food/storage/${storageId}/conversions`));

}

export async function getStorageReservations(storageId) {

  return apiRequest(householdPath(`/food/storage/${storageId}/reservations`));

}

export async function getUsedUpFood() {

  return apiRequest(householdPath("/food/used-up"));

}

export async function getStorageHistory(storageId) {

  return apiRequest(householdPath(`/food/storage/${storageId}/history`));

}

export function findItemByName(items, name) {

  const key = name.trim().toLowerCase();
  return items.find(item => item.name.toLowerCase() === key);

}

const LONG_STORED_DAYS = 7;

export function useFirstStorage(stock) {

  const longStored = Date.now() - LONG_STORED_DAYS * 24 * 60 * 60 * 1000;
  const rank = storage => storage.is_leftover ? 0 : storage.is_opened ? 1 : 2;

  return stock
    .filter(storage => storage.is_leftover || storage.is_opened || new Date(storage.created_at).getTime() <= longStored)
    .sort((first, second) => rank(first) - rank(second) || new Date(first.created_at) - new Date(second.created_at));

}


export function isShort(storage) {

  return Number(storage.allocated_quantity) > Number(storage.current_quantity);

}

export function freeQuantity(storage) {

  return Math.max(Number(storage.current_quantity) - Number(storage.allocated_quantity), 0);

}

// Update

export async function updateStorage(storageId, changes) {

  return apiRequest(householdPath(`/food/storage/${storageId}`), { method: "PATCH", body: changes });

}

const REDUCTION_PATHS = { CONSUMED: "consume", DISCARDED: "discard" };

export async function reduceStorage(storageId, quantity, eventType) {

  const action = REDUCTION_PATHS[eventType];

  if (!action) {
    throw new Error("Unknown stock action.");
  }

  return apiRequest(householdPath(`/food/storage/${storageId}/${action}`), { method: "POST", body: { quantity } });

}

// Delete

export async function undoConversion(storageId) {

  return apiRequest(householdPath(`/food/storage/${storageId}/conversions`), { method: "DELETE" });

}

import { UPDATE_REQUEST_TIMEOUT_MS } from "../config.js";
import { todayISO } from "../utils/format.js";
import { apiRequest, householdPath } from "./api.js";

const plansPath = (resource = "") => householdPath(`/shopping/plans${resource}`);

// Create

export async function createShoppingPlan({ name, shopDate }) {

  return apiRequest(plansPath(), {
    method: "POST",
    body: { name, shop_date: shopDate || null }
  });

}

export async function addShoppingItem(planId, { name, quantity, unit }) {

  return apiRequest(plansPath(`/${planId}/items`), {
    method: "POST",
    body: { name, quantity, unit }
  });

}

export async function addMealNeedsToPlan(planId) {

  return apiRequest(plansPath(`/${planId}/needs`), {
    method: "POST",
    body: { local_date: todayISO() }
  });

}

export async function recordShoppingTrip(planId, { items, extras }) {

  return apiRequest(plansPath(`/${planId}/purchases`), {
    method: "POST",
    body: { items, extras }
  });

}

// Read

export async function getShoppingPlans() {

  return apiRequest(plansPath());

}

export async function getShoppingPlan(planId) {

  return apiRequest(`${plansPath(`/${planId}`)}?local_date=${todayISO()}`);

}

export async function scanShoppingReceipt(planId, text) {

  return apiRequest(plansPath(`/${planId}/receipt`), {
    method: "POST",
    body: { text },
    timeoutMs: UPDATE_REQUEST_TIMEOUT_MS
  });

}

// Update

export async function updateShoppingPlan(planId, changes) {

  return apiRequest(plansPath(`/${planId}`), {
    method: "PATCH",
    body: changes
  });

}

export async function updateShoppingItem(planId, itemId, { quantity, unit }) {

  return apiRequest(plansPath(`/${planId}/items/${itemId}`), {
    method: "PATCH",
    body: { quantity, unit }
  });

}

// Delete

export async function deleteShoppingPlan(planId) {

  return apiRequest(plansPath(`/${planId}`), { method: "DELETE" });

}

export async function deleteShoppingItem(planId, itemId) {

  return apiRequest(plansPath(`/${planId}/items/${itemId}`), { method: "DELETE" });

}

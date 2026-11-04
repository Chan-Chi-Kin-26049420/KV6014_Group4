import { UPDATE_REQUEST_TIMEOUT_MS } from "../config.js";
import { state } from "../data/state.js";
import { apiRequest, householdPath } from "./api.js";
import { todayISO } from "../utils/format.js";

export async function interpretUpdate(text, clarifications = [], localDate = todayISO()) {

  return apiRequest(householdPath("/updates/interpret"), {
    method: "POST",
    body: { text, local_date: localDate, clarifications },
    timeoutMs: UPDATE_REQUEST_TIMEOUT_MS
  });

}

export async function reviewUpdateChanges(changes, localDate) {

  return apiRequest(householdPath("/updates/review"), {
    method: "POST", body: { changes, local_date: localDate }
  });

}

export async function confirmUpdateChanges(changes, snapshots) {

  return apiRequest(householdPath("/updates/confirm"), {
    method: "POST", body: { changes, snapshots }
  });

}

export async function refreshUpdatedHousehold() {

  const householdId = state.household.household_id;
  const token = state.settings.token;
  const base = householdPath();
  const [items, storage, unplanned, meals] = await Promise.all([
    apiRequest(`${base}/food/items`),
    apiRequest(`${base}/food/storage`),
    apiRequest(`${base}/food/storage/unplanned`),
    apiRequest(`${base}/meals`)
  ]);

  if (state.household?.household_id === householdId && state.settings.token === token) {
    Object.assign(state, { items, storage, unplanned, meals });
  }

}

import { UPDATE_REQUEST_TIMEOUT_MS } from "../config.js";
import { todayISO } from "../utils/format.js";
import { apiRequest, householdPath } from "./api.js";

// Ask AI Helper to turn written text into changes for review; nothing is saved
export async function interpretUpdate(text, clarifications = [], localDate = todayISO()) {

  return apiRequest(householdPath("/updates/interpret"), {
    method: "POST",
    body: { text, local_date: localDate, clarifications },
    timeoutMs: UPDATE_REQUEST_TIMEOUT_MS
  });

}

// Turn a receipt's text, read on the phone, into food for the member to check; nothing is saved
export async function scanReceipt(text) {

  return apiRequest(householdPath("/updates/receipt"), {
    method: "POST",
    body: { text },
    timeoutMs: UPDATE_REQUEST_TIMEOUT_MS
  });

}

// Recheck edited changes against the latest records; nothing is saved
export async function reviewUpdateChanges(changes, localDate) {

  return apiRequest(householdPath("/updates/review"), {
    method: "POST", body: { changes, local_date: localDate }
  });

}

// Save all reviewed changes together
export async function confirmUpdateChanges(changes, snapshots, localDate) {

  return apiRequest(householdPath("/updates/confirm"), {
    method: "POST", body: { changes, snapshots, local_date: localDate }
  });

}

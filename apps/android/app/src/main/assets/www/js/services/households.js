import { state } from "../data/state.js";
import { apiRequest, householdPath } from "./api.js";

// Create

export async function createHousehold(displayName) {

  return apiRequest("/households", { method: "POST", body: { display_name: displayName } });

}

export async function createInvitation(email, expiresInDays) {

  return apiRequest(householdPath("/invitations"), {
    method: "POST", body: { email, expires_in_days: expiresInDays }
  });

}

export async function acceptInvitation(invitationId) {

  return apiRequest(`/users/me/invitations/${encodeURIComponent(invitationId)}/accept`, { method: "POST" });

}

export async function declineInvitation(invitationId) {

  return apiRequest(`/users/me/invitations/${encodeURIComponent(invitationId)}/decline`, { method: "POST" });

}

// Read

export async function getHouseholds() {

  return apiRequest("/households");

}

export async function getInvitations() {

  return apiRequest("/users/me/invitations");

}

export async function getMembers() {

  return apiRequest(householdPath("/members"));

}

export async function getSentInvitations() {

  return apiRequest(householdPath("/invitations"));

}

export async function selectPreferredHousehold() {

  const households = await getHouseholds();
  const preferredId = readPreferredHousehold();
  const household = households.find(item => item.household_id === preferredId)
    || (households.length === 1 ? households[0] : null);

  if (household) {
    selectHousehold(household);
  }

  return Boolean(household);

}

export function selectHousehold(household) {

  state.household = household;
  savePreferredHousehold(household.household_id);

}

// Update

export async function renameHousehold(displayName) {

  const householdId = state.household.household_id;
  const token = state.token;

  const updated = await apiRequest(householdPath(), {
    method: "PATCH",
    body: { display_name: displayName }
  });

  if (state.token === token && state.household?.household_id === householdId) {
    Object.assign(state.household, updated);
  }

  return updated;

}

function readPreferredHousehold() {

  try {
    return localStorage.getItem(`foodplan.household.${state.user.user_id}`);
  } catch {
    return null;
  }

}

function savePreferredHousehold(householdId) {

  try {
    localStorage.setItem(`foodplan.household.${state.user.user_id}`, householdId);
  } catch {
  }

}

// Delete

export async function leaveHousehold() {

  return apiRequest(householdPath("/leave"), { method: "POST" });

}

export async function removeMember(userId) {

  return apiRequest(householdPath(`/members/${encodeURIComponent(userId)}`), { method: "DELETE" });

}
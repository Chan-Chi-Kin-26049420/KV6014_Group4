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

// Everyone in the current household; any member can see this
export async function getMembers() {

  return apiRequest(householdPath("/members"));

}

// Invitations this household has sent; only the owner can see them
export async function getSentInvitations() {

  return apiRequest(householdPath("/invitations"));

}

// Open a remembered household, or the only household available to this account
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

// Screens load their own data, so opening a household only records which one is open
export function selectHousehold(household) {

  state.household = household;
  savePreferredHousehold(household.household_id);

}

// Delete

export async function leaveHousehold() {

  return apiRequest(householdPath("/leave"), { method: "POST" });

}

export async function removeMember(userId) {

  return apiRequest(householdPath(`/members/${encodeURIComponent(userId)}`), { method: "DELETE" });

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

// Remember the household per account; storage may be unavailable, so failures are ignored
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
    // Saving a convenience preference must not prevent opening the household
  }

}

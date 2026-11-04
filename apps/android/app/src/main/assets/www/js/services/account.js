import { clearSession, setToken, state, ui } from "../data/state.js";
import { apiRequest, householdPath } from "./api.js";

export async function login(email, password) {

  clearSession();

  const session = await apiRequest("/auth/login", {
    method: "POST", authenticated: false,
    body: new URLSearchParams({ username: email, password })
  });

  setToken(session.access_token);
  await loadAccount();

}

export async function registerAccount(displayName, email, password) {
  
  await apiRequest("/auth/register", {
    method: "POST", authenticated: false,
    body: { display_name: displayName, email, password }
  });

  await login(email, password);

}

export async function loadAccount() {
  state.user = await apiRequest("/users/me");
  await loadHouseholds();
}

export async function loadHouseholds() {
  state.households = await apiRequest("/households");
  state.invitations = await apiRequest("/users/me/invitations");
}

// Open a remembered household, or the only household available to this account.
export async function selectPreferredHousehold() {

  let preferredId = null;
  try {
    preferredId = localStorage.getItem(`foodplan.household.${state.user.user_id}`);
  } catch {
    // Household access still works when browser storage is unavailable.
  }
  const preferredHousehold = state.households.find(household => household.household_id === preferredId)
    || (state.households.length === 1 ? state.households[0] : null);

  return preferredHousehold ? selectHousehold(preferredHousehold.household_id) : false;

}

// Track the latest household request to avoid race conditions
let latestHouseholdRequestId = 0;

export async function selectHousehold(householdId) {

  const household = state.households.find(item => item.household_id === householdId);
  if (!household) throw new Error("This household is not available to your account.");
  
  const requestId = ++latestHouseholdRequestId;
  const token = state.settings.token;

  state.selectedHouseholdId = householdId;

  // Apply results only for the latest request for the selected household and session
  const isCurrentRequest = () =>
    householdId === state.selectedHouseholdId &&
    requestId === latestHouseholdRequestId &&
    token === state.settings.token;

  state.household = null;
  
  for (const key of ["items", "storage", "unplanned", "recipes", "meals"]) state[key] = [];
  
  ui.search = "";
  ui.inventoryFilter = "All";
  ui.addFoodDefaults = null;
  ui.updateDraft = null;
  ui.loading = true;

  try {

    const base = `/households/${encodeURIComponent(householdId)}`;
    const [items, storage, unplanned, recipes, meals] = await Promise.all([
      apiRequest(`${base}/food/items`), 
      apiRequest(`${base}/food/storage`), 
      apiRequest(`${base}/food/storage/unplanned`),
      apiRequest(`${base}/recipes`), 
      apiRequest(`${base}/meals`)
    ]);

    if (!isCurrentRequest()) return false;

    // TO DO: To be checked since this is not sync across all devices
    // Update the state
    Object.assign(state, { household, items, storage, unplanned, recipes, meals });
    try {
      localStorage.setItem(`foodplan.household.${state.user.user_id}`, householdId);
    } catch {
      // Saving a convenience preference must not prevent opening the household.
    }
    return true;

  } finally {
    if (isCurrentRequest()) ui.loading = false;
  }

}

export async function logout() {
  await apiRequest("/auth/logout", { method: "POST" });
  latestHouseholdRequestId += 1;
  clearSession();
}

export async function renameHousehold(displayName) {

  const householdId = state.household.household_id;
  const token = state.settings.token;

  const updated = await apiRequest(householdPath(), {
    method: "PATCH",
    body: { display_name: displayName }
  });

  if (token === state.settings.token) {
    const household = state.households.find(item => item.household_id === householdId);
    if (household) Object.assign(household, updated);
    if (state.household?.household_id === householdId) Object.assign(state.household, updated);
  }

  return updated;
  
}

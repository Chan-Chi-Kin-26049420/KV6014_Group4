import { clearSession, setToken, state, ui } from "../data/state.js";
import { apiRequest } from "./api.js";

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

let householdLoad = 0;

export async function selectHousehold(householdId) {
  const household = state.households.find(item => item.household_id === householdId);
  if (!household) throw new Error("This household is not available to your account.");
  const generation = ++householdLoad;
  const token = state.settings.token;
  state.household = null;
  for (const key of ["items", "storage", "unplanned", "recipes", "meals"]) state[key] = [];
  ui.search = "";
  ui.pantryFilter = "All";
  ui.loading = true;
  try {
    const base = `/households/${encodeURIComponent(householdId)}`;
    const [items, storage, unplanned, recipes, meals] = await Promise.all([
      apiRequest(`${base}/food/items`), apiRequest(`${base}/food/storage`), apiRequest(`${base}/food/storage/unplanned`),
      apiRequest(`${base}/recipes`), apiRequest(`${base}/meals`)
    ]);
    if (generation !== householdLoad || token !== state.settings.token) return false;
    Object.assign(state, { household, items, storage, unplanned, recipes, meals });
    return true;
  } finally {
    if (generation === householdLoad) ui.loading = false;
  }
}

export async function logout() {
  await apiRequest("/auth/logout", { method: "POST" });
  householdLoad += 1;
  clearSession();
}

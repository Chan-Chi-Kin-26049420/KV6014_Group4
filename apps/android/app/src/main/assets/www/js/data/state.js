import { API_BASE_URL } from "../config.js";

export let state = emptyState();
export let route = { name: "login", params: {} };
export const ui = {
  mealFilter: "Breakfast", inventoryFilter: "All", search: "", addTab: "name",
  selectedMealType: "LUNCH", loading: false, snackOpen: false, busy: false,
  addFoodDefaults: null, updateDraft: null
};

function emptyState() {
  return {
    user: null, household: null, selectedHouseholdId: null, households: [], invitations: [],
    items: [], storage: [], unplanned: [], recipes: [], meals: [],
    settings: { apiBase: API_BASE_URL, token: sessionStorage.getItem("foodplan.token") || "" }
  };
}

export function clearSession() {
  sessionStorage.removeItem("foodplan.token");
  state = emptyState();
  ui.loading = false;
  ui.search = "";
  ui.inventoryFilter = "All";
  ui.addFoodDefaults = null;
  ui.updateDraft = null;
}

export function setToken(token) {
  state.settings.token = token;
  sessionStorage.setItem("foodplan.token", token);
}

export function setRoute(nextRoute) {
  route = nextRoute;
}

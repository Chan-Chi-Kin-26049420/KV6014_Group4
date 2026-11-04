const TOKEN_KEY = "foodplan.token";

export let state = emptyState();
export let route = { name: "login", params: {} };

// Block a second action while one is still running
export const ui = { busy: false };

function emptyState() {
  return {
    token: sessionStorage.getItem(TOKEN_KEY) || "",
    user: null,
    household: null
  };
}

export function clearSession() {
  sessionStorage.removeItem(TOKEN_KEY);
  state = emptyState();
}

export function setToken(token) {
  state.token = token;
  sessionStorage.setItem(TOKEN_KEY, token);
}

export function setRoute(nextRoute) {
  route = nextRoute;
}

// Remember the current login, household and screen; the returned function checks the user is still there
export function rememberCurrentView(routeName, recordId) {

  const token = state.token;
  const householdId = state.household?.household_id;

  return () => state.token === token
    && state.household?.household_id === householdId
    && (!routeName || route.name === routeName)
    && (recordId === undefined || route.params.id === recordId);

}

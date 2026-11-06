import { API_BASE_URL } from "../config.js";
import { clearSession, setToken } from "../data/state.js";
import { loadAccount } from "./account.js";
import { apiRequest } from "./api.js";

export async function isGitHubSignInAvailable() {

  if (!window.FoodPlanSignIn) {
    return false;
  }

  try {
    const providers = await apiRequest("/auth/providers", { authenticated: false });
    return providers.github === true;
  } catch {
    return false;
  }

}

export function startGitHubSignIn() {

  const opened = window.FoodPlanSignIn.open(`${API_BASE_URL.replace(/\/$/, "")}/auth/github/start`);

  if (!opened) {
    throw new Error("The browser could not be opened to sign in with GitHub.");
  }

}

export async function finishGitHubSignIn(code) {

  clearSession();

  const session = await apiRequest("/auth/github/session", {
    method: "POST", authenticated: false,
    body: { code }
  });

  setToken(session.access_token);
  await loadAccount();

}

export function takePendingGitHubSignIn() {

  const pending = window.FoodPlanSignIn?.takePending();
  return pending ? JSON.parse(pending) : null;

}

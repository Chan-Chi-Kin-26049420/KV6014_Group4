import { clearSession, setToken, state } from "../data/state.js";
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

}

export async function updateAccount(changes) {

  state.user = await apiRequest("/users/me", { method: "PATCH", body: changes });
  return state.user;

}

export async function logout() {

  await apiRequest("/auth/logout", { method: "POST" });
  clearSession();

}

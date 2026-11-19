import { API_BASE_URL, REQUEST_TIMEOUT_MS } from "../config.js";
import { state } from "../data/state.js";

export async function apiRequest(path, { method = "GET", body, authenticated = true, timeoutMs = REQUEST_TIMEOUT_MS } = {}) {

  const headers = new Headers();
  const token = state.token;

  if (authenticated && token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  if (body && !(body instanceof URLSearchParams)) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(body);
  }

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);

  try {

    const response = await fetch(`${API_BASE_URL.replace(/\/$/, "")}${path}`, {
      method, headers, body, signal: controller.signal, credentials: "omit"
    });

    const text = response.status === 204 ? "" : await response.text();
    let data = null;
    let parsed = false;

    if (text) {
      try {
        data = JSON.parse(text);
        parsed = true;
      } catch {
        parsed = false;
      }
    }

    if (!response.ok) {

      if (response.status === 401 && authenticated && state.token === token) {
        window.dispatchEvent(new Event("foodplan:session-expired"));
      }

      const error = new Error(errorMessage(data?.detail));
      error.status = response.status;
      throw error;

    }

    if (!parsed && response.status !== 204) {
      throw new Error("The server returned an unexpected response. Please try again.");
    }

    return data;

  } catch (error) {

    if (error.name === "AbortError") {
      throw new Error("The request timed out. Please try again.");
    }
    if (error instanceof TypeError) {
      throw new Error("Cannot reach FoodPlan. Check your connection and try again.");
    }

    throw error;

  } finally {
    clearTimeout(timeout);
  }

}

export function householdPath(resource = "") {

  if (!state.household) {
    throw new Error("Choose a household first.");
  }
  return `/households/${encodeURIComponent(state.household.household_id)}${resource}`;

}

function errorMessage(detail) {

  if (Array.isArray(detail)) {
    return detail.map(item => `${item.loc?.slice(1).join(" ") || "Input"}: ${item.msg}`).join(". ");
  }

  if (detail === "LOGIN_BAD_CREDENTIALS") {
    return "Check your email and password.";
  }

  return typeof detail === "string" ? detail : "The request could not be completed.";

}

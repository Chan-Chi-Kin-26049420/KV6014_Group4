import { state } from "../data/state.js";

export async function apiRequest(path, { method = "GET", body, authenticated = true, timeoutMs = 15000 } = {}) {
  
  const headers = new Headers();
  const token = state.settings.token;

  if (authenticated && token) headers.set("Authorization", `Bearer ${token}`);

  if (body && !(body instanceof URLSearchParams)) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(body);
  }

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);

  try {

    const response = await fetch(`${state.settings.apiBase.replace(/\/$/, "")}${path}`, {
      method, headers, body, signal: controller.signal, credentials: "omit"
    });

    // 204 No Content responses do not have a body
    const data = response.status === 204 ? null : await response.json();

    if (!response.ok) {

      // Backend returns 401 Unauthorized when the token is invalid or expired
      if (response.status === 401 && authenticated && state.settings.token === token) {
        window.dispatchEvent(new Event("foodplan:session-expired"));
      }

      const detail = data?.detail;
      const message = Array.isArray(detail)
        ? detail.map(item => `${item.loc?.slice(1).join(" ") || "Input"}: ${item.msg}`).join(". ")
        : detail === "LOGIN_BAD_CREDENTIALS" ? "Check your email and password."
        : typeof detail === "string" ? detail : "The request could not be completed.";

      const error = new Error(message);
      error.status = response.status;
      throw error;

    }

    return data;

  } catch (error) {

    if (error.name === "AbortError") throw new Error("The request timed out. Please try again.");
    if (error instanceof TypeError) throw new Error("Cannot reach FoodPlan. Check your connection and try again.");
    
    throw error;
    
  } finally {
    clearTimeout(timeout);
  }
}

export function householdPath(resource = "") {
  if (!state.household) throw new Error("Choose a household first.");
  return `/households/${encodeURIComponent(state.household.household_id)}${resource}`;
}

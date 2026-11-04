import { route, setRoute, state } from "../data/state.js";
import { selectPreferredHousehold } from "../services/account.js";
import { loadingPlaceholder, toast } from "./components.js";
import { screenElement } from "./dom.js";
import { render } from "./router.js";

/** Continue after authentication without making returning users repeat household setup. */
export async function goToAccountHome() {

  // Keep the account visible while its preferred household data is loaded.
  const token = state.settings.token;
  screenElement.innerHTML = loadingPlaceholder("Opening FoodPlan…");
  try {
    const openedHousehold = await selectPreferredHousehold();
    if (state.settings.token === token) {
      go(openedHousehold ? "home" : "households", {}, false);
    }
  } catch (error) {
    // Let a signed-in user retry or choose another household if loading fails.
    if (state.settings.token === token) {
      go("households", {}, false);
      toast(error.message);
    }
  }

}

export function go(name, params = {}, push = true) {

  setRoute({ name, params });

  const hash = `#/${name}${params.id ? "/" + params.id : ""}${params.date ? "?date=" + params.date : ""}`;

  if (push) {
    window.history.pushState({ ...route }, "", hash);
  } else {
    window.history.replaceState({ ...route }, "", hash);
  }

  render();

  screenElement.scrollTop = 0;

}

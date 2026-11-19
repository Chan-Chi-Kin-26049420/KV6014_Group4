import { route, setRoute, state } from "../data/state.js";
import { selectPreferredHousehold } from "../services/households.js";
import { loadingPlaceholder, toast } from "./components.js";
import { screenElement } from "./dom.js";
import { render } from "./router.js";

export async function goToAccountHome(initialRoute = null) {

  const token = state.token;
  screenElement.innerHTML = loadingPlaceholder("Opening FoodPlan…");

  try {
    const openedHousehold = await selectPreferredHousehold();
    if (state.token === token) {
      if (initialRoute?.name && initialRoute.name !== "login") {
        go(initialRoute.name, initialRoute.params, false);
      } else {
        go(openedHousehold ? "home" : "households", {}, false);
      }
    }
  } catch (error) {

    if (state.token === token) {
      go("households", {}, false);
      toast(error.message);
    }

  }

}

export function go(name, params = {}, push = true) {

  setRoute({ name, params });

  const depth = (history.state?.depth ?? 0) + (push ? 1 : 0);

  if (push) {
    window.history.pushState({ ...route, depth }, "", routeHash(route));
  } else {
    window.history.replaceState({ ...route, depth }, "", routeHash(route));
  }

  render();

  screenElement.scrollTop = 0;

}

export function goBack(fallback = state.household ? "home" : "households") {

  if ((history.state?.depth ?? 0) > 0) {
    history.back();
  } else {
    go(fallback, {}, false);
  }

}

export function routeHash({ name, params = {} }) {

  const id = params.id ? `/${encodeURIComponent(params.id)}` : "";
  const query = new URLSearchParams();

  for (const [key, value] of Object.entries(params)) {
    if (key !== "id" && value !== undefined && value !== null && value !== "") {
      query.set(key, String(value));
    }
  }

  const search = query.toString();

  return `#/${encodeURIComponent(name)}${id}${search ? `?${search}` : ""}`;

}

export function routeFromHash(hash = window.location.hash) {

  const [path, search = ""] = hash.replace(/^#\/?/, "").split("?");
  const [name, id] = path.split("/").filter(Boolean);

  if (!name) {
    return null;
  }

  const params = Object.fromEntries(new URLSearchParams(search));

  if (id) {
    params.id = decodeAddressPart(id);
  }

  return { name: decodeAddressPart(name), params };

}

function decodeAddressPart(value) {

  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }

}

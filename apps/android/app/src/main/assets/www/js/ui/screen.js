import { rememberCurrentView, route, state } from "../data/state.js";
import { escapeHtml } from "../utils/format.js";
import { householdSwitcher, loadingPlaceholder } from "./components.js";
import { screenElement } from "./dom.js";
import { go } from "./navigation.js";

// Track the latest screen load so a slow response cannot replace a newer screen
let latestLoad = 0;

// The household switcher sits only on the main tab screens; detail and form screens have a back button
const TAB_SCREENS = ["home", "inventory", "meals", "recipes", "shopping", "profile"];

export function paint(html, { switcher = true } = {}) {

  const showSwitcher = switcher && state.household && TAB_SCREENS.includes(route.name);
  screenElement.innerHTML = `${showSwitcher ? householdSwitcher() : ""}${html}`;

}

// Show the frame while fresh data loads from the backend, then draw the screen if the user is still on it
export async function loadScreen({ frame = "", label = "Loading…", switcher = true }, load, show) {

  const loadId = ++latestLoad;
  const isCurrentScreen = rememberCurrentView(route.name, route.params.id);
  const isCurrent = () => loadId === latestLoad && isCurrentScreen();

  paint(`${frame}${loadingPlaceholder(label)}`, { switcher });

  let data;

  try {
    data = await load();
  } catch (error) {

    if (isCurrent()) {
      paint(`
        ${frame}
        <section class="card">
          <p class="error" role="alert">${escapeHtml(error.message)}</p>
          <button class="btn btn-soft mt16" data-act="reload">Try again</button>
        </section>`, { switcher });
    }

    return;

  }

  if (isCurrent()) {
    show(data, isCurrent);
  }

}

// Load the current screen again from the backend, unless the user has moved on
export function reloadScreen(isCurrent = () => true) {

  if (isCurrent()) {
    go(route.name, route.params, false);
  }

}

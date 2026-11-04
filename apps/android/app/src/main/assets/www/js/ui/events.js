import { route, ui } from "../data/state.js";
import { logout } from "../services/account.js";
import { toast } from "./components.js";
import { go, goBack } from "./navigation.js";
import { reloadScreen } from "./screen.js";

export async function onClick(event) {

  if (ui.busy) {
    return;
  }

  // Find the closest element with a data-go attribute to determine navigation
  const navigation = event.target.closest("[data-go]");

  try {

    if (navigation) {

      // Switching tabs does not build up history, except leaving Home, so back always returns to Home
      const isTab = navigation.classList.contains("tab");
      const push = !isTab || route.name === "home";

      go(navigation.dataset.go, { id: navigation.dataset.id, date: navigation.dataset.date, view: navigation.dataset.view, text: navigation.dataset.text }, push);

      return;

    }

    // Find the closest element with a data-act attribute to determine action
    const action = event.target.closest("[data-act]");

    if (action?.dataset.act === "logout") {

      ui.busy = true;

      try {
        await logout();
      } finally {
        ui.busy = false;
      }

      go("login", {}, false);

    } else if (action?.dataset.act === "back") {

      goBack();

    } else if (action?.dataset.act === "reload") {

      reloadScreen();

    }

  } catch (error) {
    toast(error.message);
  }

}

import { state, ui } from "../data/state.js";
import { logout } from "../services/account.js";
import { toast } from "./components.js";
import { go } from "./navigation.js";
import { reloadScreen } from "./screen.js";

export async function onClick(event) {

  if (ui.busy) {
    return;
  }

  // Find the closest element with a data-go attribute to determine navigation
  const navigation = event.target.closest("[data-go]");

  try {

    if (navigation) {

      go(navigation.dataset.go, { id: navigation.dataset.id, date: navigation.dataset.date });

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

      if (history.state && history.length > 1) {
        history.back();
      } else {
        go(state.household ? "home" : "households", {}, false);
      }

    } else if (action?.dataset.act === "reload") {

      reloadScreen();

    }

  } catch (error) {
    toast(error.message);
  }

}

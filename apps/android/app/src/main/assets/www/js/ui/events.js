import { route, ui } from "../data/state.js";
import { logout } from "../services/account.js";
import { toast } from "./components.js";
import { go, goBack } from "./navigation.js";
import { reloadScreen } from "./screen.js";

export async function onClick(event) {

  const navigation = event.target.closest("[data-go]");

  try {

    if (navigation) {

      const isTab = navigation.classList.contains("tab");
      const push = !isTab || route.name === "home";

      const { id, date, start, view, text } = navigation.dataset;
      go(navigation.dataset.go, { id, date, start, view, text }, push);

      return;

    }

    const action = event.target.closest("[data-act]");

    if (action?.dataset.act === "back") {
      goBack();
      return;
    }

    if (ui.busy) {
      return;
    }

    if (action?.dataset.act === "logout") {

      ui.busy = true;

      try {
        await logout();
      } finally {
        ui.busy = false;
      }

      go("login", {}, false);

    } else if (action?.dataset.act === "reload") {

      reloadScreen();

    }

  } catch (error) {
    toast(error.message);
  }

}

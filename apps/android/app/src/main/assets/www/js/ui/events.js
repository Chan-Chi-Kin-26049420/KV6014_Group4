import { state, ui } from "../data/state.js";
import { logout, loadHouseholds } from "../services/account.js";
import { toast } from "./components.js";
import { go } from "./navigation.js";

export async function onClick(event) {

  if (ui.busy) return;

  // Find the closest element with a data-go attribute to determine navigation
  const navigation = event.target.closest("[data-go]");

  try {

    if (navigation) {

      if (navigation.dataset.go === "households") {
        ui.busy = true;
        try { 
          await loadHouseholds(); 
        } finally { ui.busy = false; }
      }

      go(navigation.dataset.go, { id: navigation.dataset.id, date: navigation.dataset.date });
      
      return;

    }

    // Find the closest element with a data-act attribute to determine action
    const action = event.target.closest("[data-act]");

    if (action?.dataset.act === "logout") {

      ui.busy = true;
      try { 
        await logout(); 
        go("login", {}, false); 
      } finally { ui.busy = false; }

    } else if (action?.dataset.act === "back") {

      if (history.state && history.length > 1) history.back();
      else go(state.household ? "plan" : "households", {}, false);
      
    }

  } catch (error) { toast(error.message); }

}

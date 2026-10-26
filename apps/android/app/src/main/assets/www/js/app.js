import { clearSession, route, setRoute, state } from "./data/state.js";
import { loadAccount } from "./services/account.js";
import { toast } from "./ui/components.js";
import { $ } from "./ui/dom.js";
import { onClick } from "./ui/events.js";
import { go } from "./ui/navigation.js";
import { render } from "./ui/router.js";

// Register click event listener for navigation and actions
$("#phone").addEventListener("click", onClick);

// Handle back button and session expiration
window.addEventListener("popstate", event => {
  setRoute(event.state || { name: "plan", params: {} });
  render();
});

window.addEventListener("foodplan:session-expired", () => {
  clearSession();
  go("login", {}, false);
  toast("Your session has ended. Please log in again.");
});

// Load the initial route and render the app
history.replaceState(route, "", "#/login");
render();

if (state.settings.token) {
  loadAccount().then(() => go("households", {}, false))
    .catch(error => {
      clearSession();
      render();
      toast(error.message);
  });
}

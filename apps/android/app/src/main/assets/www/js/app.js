import { clearSession, route, setRoute, state } from "./data/state.js";
import { loadAccount } from "./services/account.js";
import { toast } from "./ui/components.js";
import { $ } from "./ui/dom.js";
import { onClick } from "./ui/events.js";
import { go } from "./ui/navigation.js";
import { render } from "./ui/router.js";

$("#phone").addEventListener("click", onClick);
window.addEventListener("popstate", event => {
  setRoute(event.state || { name: "plan", params: {} });
  render();
});
window.addEventListener("foodplan:session-expired", () => {
  clearSession();
  go("login", {}, false);
  toast("Your session has ended. Please log in again.");
});
history.replaceState(route, "", "#/login");
render();

if (state.settings.token) {
  loadAccount().then(() => go("households", {}, false)).catch(error => {
    clearSession();
    render();
    toast(error.message);
  });
}

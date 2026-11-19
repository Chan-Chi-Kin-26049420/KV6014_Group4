import { clearSession, route, setRoute, state } from "./data/state.js";
import { listenForGitHubSignIn, resumeGitHubSignIn } from "./screens/account/github-sign-in.js";
import { loadAccount } from "./services/account.js";
import { toast } from "./ui/components.js";
import { $, screenElement } from "./ui/dom.js";
import { initDropdowns } from "./ui/dropdowns.js";
import { onClick } from "./ui/events.js";
import { go, goToAccountHome, routeFromHash, routeHash } from "./ui/navigation.js";
import { render } from "./ui/router.js";

// Register click event listener for navigation and actions
$("#phone").addEventListener("click", onClick);
initDropdowns($("#phone"));

// Handle back button and session expiration
window.addEventListener("popstate", event => {
  const nextRoute = event.state || { name: "home", params: {} };
  setRoute({ name: nextRoute.name, params: nextRoute.params || {} });
  render();
  screenElement.scrollTop = 0;
});

window.addEventListener("foodplan:session-expired", () => {
  clearSession();
  go("login", {}, false);
  toast("Your session has ended. Please log in again.");
});

listenForGitHubSignIn();

const initialRoute = state.token ? routeFromHash() : null;

if (initialRoute && initialRoute.name !== "login") {
  setRoute(initialRoute);
}

history.replaceState({ ...route, depth: 0 }, "", routeHash(route));
render();

if (!resumeGitHubSignIn() && state.token) {
  loadAccount().then(() => goToAccountHome(initialRoute))
    .catch(error => {
      clearSession();
      render();
      toast(error.message);
  });
}

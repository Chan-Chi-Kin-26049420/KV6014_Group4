import { clearSession, route, setRoute, state } from "./data/state.js";
import { listenForGitHubSignIn, resumeGitHubSignIn } from "./screens/account/github-sign-in.js";
import { loadAccount } from "./services/account.js";
import { toast } from "./ui/components.js";
import { $ } from "./ui/dom.js";
import { initDropdowns } from "./ui/dropdowns.js";
import { onClick } from "./ui/events.js";
import { go, goToAccountHome } from "./ui/navigation.js";
import { render } from "./ui/router.js";

// Register click event listener for navigation and actions
$("#phone").addEventListener("click", onClick);
initDropdowns($("#phone"));

// Handle back button and session expiration
window.addEventListener("popstate", event => {
  setRoute(event.state || { name: "home", params: {} });
  render();
});

window.addEventListener("foodplan:session-expired", () => {
  clearSession();
  go("login", {}, false);
  toast("Your session has ended. Please log in again.");
});

listenForGitHubSignIn();

// Load the initial route and render the app
history.replaceState(route, "", "#/login");
render();

if (!resumeGitHubSignIn() && state.token) {
  loadAccount().then(goToAccountHome)
    .catch(error => {
      clearSession();
      render();
      toast(error.message);
  });
}

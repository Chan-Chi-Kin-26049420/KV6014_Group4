import { clearSession } from "../../data/state.js";
import { finishGitHubSignIn, isGitHubSignInAvailable, startGitHubSignIn, takePendingGitHubSignIn } from "../../services/github.js";
import { toast } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { go, goToAccountHome } from "../../ui/navigation.js";

export function gitHubSignInSection() {

  return `
    <div id="github-sign-in" hidden>
      <p class="or-line"><span>or</span></p>
      <button class="btn btn-outline" type="button" id="github-button">Continue with GitHub</button>
      ${formError("mt8", "github-error")}
    </div>`;

}

// Shown only in the Android app when GitHub is set up
export async function showGitHubSignIn() {

  if (!await isGitHubSignInAvailable()) {
    return;
  }

  const section = $("#github-sign-in");

  if (!section) {
    return;
  }

  section.hidden = false;

  const button = $("#github-button");
  button.onclick = () => submitForm(button, async () => {
    startGitHubSignIn();
    button.textContent = "Finish signing in in your browser…";
  }, $("#github-error"));

}

// The browser comes back with a one-time code or an error
export function listenForGitHubSignIn() {

  window.addEventListener("foodplan-sign-in", event => {
    takePendingGitHubSignIn();
    completeGitHubSignIn(event.detail);
  });

}

// A sign-in that came back while the app was starting
export function resumeGitHubSignIn() {

  const pending = takePendingGitHubSignIn();

  if (pending) {
    completeGitHubSignIn(pending);
  }

  return Boolean(pending);

}

function completeGitHubSignIn({ code, error }) {

  if (!code) {
    toast(error || "Signing in with GitHub did not finish.");
    return;
  }

  finishGitHubSignIn(code).then(goToAccountHome)
    .catch(failure => {
      clearSession();
      go("login", {}, false);
      toast(failure.message);
    });

}

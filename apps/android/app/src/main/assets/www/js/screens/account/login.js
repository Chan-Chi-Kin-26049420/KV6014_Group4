import { login, registerAccount } from "../../services/account.js";
import { hideTabbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { goToAccountHome } from "../../ui/navigation.js";
import { paint } from "../../ui/screen.js";
import { gitHubSignInSection, showGitHubSignIn } from "./github-sign-in.js";

export function renderLogin(register = false) {

  hideTabbar();

  paint(`
    <div class="login-page">
    <section class="account-intro">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true"><img src="images/foodplan-leaf.png" alt="" width="48" height="48"></span>
        <h1>FoodPlan</h1>
      </div>
      <p class="muted">Share your kitchen and meal plans with the people you live with.</p>
    </section>

    <section class="card">
      <h2 class="mb16">${register ? "Create your account" : "Welcome back"}</h2>
      <form id="login-form">
        ${register ? inputField("Your name", { id: "display-name", name: "displayName", required: true, attributes: 'autocomplete="name" maxlength="100"' }) : ""}
        ${inputField("Email", { id: "email", name: "email", type: "email", required: true, attributes: 'autocomplete="username"' })}
        ${inputField("Password", {
          id: "password", name: "password", type: "password", required: true,
          attributes: register ? 'autocomplete="new-password" minlength="8" maxlength="128"' : 'autocomplete="current-password"'
        })}
        ${formError("mb16")}
        <button class="btn btn-primary" type="submit">${register ? "Create account" : "Log in"}</button>
      </form>
      ${gitHubSignInSection()}
      <button class="link mt16" id="toggle-registration">${register ? "Already have an account? Log in" : "New to FoodPlan? Create an account"}</button>
    </section>
    </div>`, { switcher: false });

  $("#toggle-registration").onclick = () => renderLogin(!register);
  showGitHubSignIn();

  const form = $("#login-form");
  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      if (register) {
        await registerAccount(form.displayName.value.trim(), form.email.value, form.password.value);
      } else {
        await login(form.email.value, form.password.value);
      }

      await goToAccountHome();

    });

  };

}

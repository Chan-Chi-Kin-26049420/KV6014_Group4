import { rememberCurrentView, state } from "../../data/state.js";
import { updateAccount } from "../../services/account.js";
import { hideTabbar, sectionHead, toast, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { goBack } from "../../ui/navigation.js";
import { paint } from "../../ui/screen.js";

export function renderEditAccount() {

  hideTabbar();

  const user = state.user;

  paint(`
    ${topbar("Your account")}
    <form id="account-form">
      <section class="card mb16">
        ${inputField("Your name", { id: "account-name", name: "displayName", value: user.display_name, required: true, attributes: 'autocomplete="name" maxlength="100"' })}
        ${inputField("Email", { id: "account-email", name: "email", type: "email", value: user.email, required: true, attributes: 'autocomplete="email"' })}
      </section>

      ${sectionHead("Change password")}
      <section class="card mb16">
        ${inputField("New password (optional)", { id: "new-password", name: "newPassword", type: "password", attributes: 'autocomplete="new-password" minlength="8" maxlength="128"' })}
        <p class="tiny">Changing it signs you out on your other devices.</p>
      </section>

      <section class="card mb16" id="current-password-card" hidden>
        ${inputField("Current password", { id: "current-password", name: "currentPassword", type: "password", attributes: 'autocomplete="current-password" maxlength="128"' })}
        <p class="tiny">Needed to change your email or password.</p>
      </section>

      ${formError("mb12")}
      <button class="btn btn-primary" type="submit">Save changes</button>
    </form>`);

  bindEditAccount(user);

}

function bindEditAccount(user) {

  const form = $("#account-form");
  const isCurrent = rememberCurrentView();
  const { displayName, email, newPassword, currentPassword } = form.elements;

  // The current password is asked for only when it is needed
  const needsPassword = () => email.value.trim().toLowerCase() !== user.email || newPassword.value !== "";
  form.oninput = () => {
    const needed = needsPassword();
    $("#current-password-card").hidden = !needed;
    currentPassword.required = needed;
  };

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      // Send only what changed
      const changes = {};

      if (displayName.value.trim() !== user.display_name) {
        changes.display_name = displayName.value.trim();
      }
      if (email.value.trim().toLowerCase() !== user.email) {
        changes.email = email.value.trim();
      }
      if (newPassword.value) {
        changes.new_password = newPassword.value;
      }
      if (needsPassword()) {
        changes.current_password = currentPassword.value;
      }

      if (!Object.keys(changes).length) {
        toast("No changes to save.");
        return;
      }

      await updateAccount(changes);

      if (isCurrent()) {
        toast(changes.new_password ? "Saved. Your other devices are signed out." : "Changes saved.");
        goBack("profile");
      }

    });

  };

}

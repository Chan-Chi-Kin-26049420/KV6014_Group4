import { state } from "../../data/state.js";
import { createInvitation } from "../../services/households.js";
import { tabbar, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";

export function renderInvite() {

  tabbar("profile");

  // Make the household and owner-only permission clear before showing the form
  if (state.household.role !== "OWNER") {
    paint(`
      ${topbar("Invite a member")}
      <section class="card">
        <p class="muted">Only the household owner can invite members.</p>
        <button class="btn btn-soft mt16" data-go="manage-household">Back to household</button>
      </section>`);
    return;
  }

  paint(`
    ${topbar("Invite a member")}
    <p class="muted mb16">Share <strong>${escapeHtml(state.household.display_name)}</strong> with someone you live with.</p>

    <form class="card" id="invite-form">
      <p class="muted mb16">They need a FoodPlan account. Their invitation will appear in the app under Households.</p>
      ${inputField("Registered email", { id: "invite-email", name: "email", type: "email", required: true })}
      ${inputField("Valid for (days)", { id: "invite-days", name: "days", type: "number", value: 7, required: true, attributes: 'min="1" max="30"' })}
      ${formError("mb16")}
      <button class="btn btn-primary" type="submit">Create invitation</button>
    </form>

    <button class="btn btn-outline mt16" data-go="manage-household">Back to household</button>`);

  const form = $("#invite-form");
  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const email = form.email.value.trim();
      await createInvitation(email, Number(form.days.value));

      form.innerHTML = `
        <div role="status">
          <h2>Invitation created</h2>
          <p class="muted mt8">${escapeHtml(email)} can accept it from Households in FoodPlan. Let them know to open the app.</p>
        </div>
        <button class="btn btn-soft mt16" type="button" data-go="invite">Invite another member</button>`;

    });

  };

}

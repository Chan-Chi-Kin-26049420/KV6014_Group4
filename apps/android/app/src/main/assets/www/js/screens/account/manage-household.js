import { rememberCurrentView, state } from "../../data/state.js";
import { renameHousehold } from "../../services/households.js";
import { tabbar, toast, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { go } from "../../ui/navigation.js";
import { paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";

export function renderManageHousehold() {

  tabbar("profile");

  const household = state.household;
  const isOwner = household.role === "OWNER";
  const isCurrent = rememberCurrentView("manage-household");

  paint(`
    ${topbar("Manage household")}
    <section class="card mb16">
      <h2>${escapeHtml(household.display_name)}</h2>
      <p class="muted mt8">${isOwner ? "You manage this household." : "You are a member of this household."}</p>
      ${isOwner ? '<button class="btn btn-primary mt16" data-go="invite">Invite a member</button>' : '<p class="tiny mt12">Ask the owner to invite anyone else who shares your home.</p>'}
    </section>

    ${isOwner ? `
      <details class="card household-details mb16">
        <summary>Rename household</summary>
        <form id="rename-household" class="mt16">
          ${inputField("Household name", { id: "household-name", name: "displayName", value: household.display_name, required: true, attributes: 'maxlength="100"' })}
          ${formError()}
          <button class="btn btn-primary mt16" type="submit">Save name</button>
        </form>
      </details>` : ""}

    <button class="btn btn-soft mb16" data-go="households">Households & invitations</button>
    <button class="btn btn-outline" data-go="profile">Back to profile</button>`);

  const form = $("#rename-household");
  if (form) {
    form.onsubmit = event => {

      event.preventDefault();

      submitForm(form, async () => {
        await renameHousehold(form.displayName.value.trim());
        if (!isCurrent()) {
          return;
        }
        go("manage-household", {}, false);
        toast("Household name updated.");
      });

    };
  }

}

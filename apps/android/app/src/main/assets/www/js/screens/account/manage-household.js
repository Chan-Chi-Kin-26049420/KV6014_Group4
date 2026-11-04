import { rememberCurrentView, state } from "../../data/state.js";
import { renameHousehold } from "../../services/households.js";
import { tabbar, toast, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { go } from "../../ui/navigation.js";
import { paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";
import { linkRow } from "./profile.js";

// The current household: its name, and the way to its members and invitations
export function renderManageHousehold() {

  tabbar("profile");

  const household = state.household;
  const isOwner = household.role === "OWNER";
  const isCurrent = rememberCurrentView("manage-household");

  paint(`
    ${topbar(escapeHtml(household.display_name))}
    <p class="muted mb16">${isOwner ? "You own this household." : "You are a member of this household."}</p>

    <div class="list-card">
      ${linkRow("members", isOwner ? "Members and invitations" : "Members")}
    </div>

    ${isOwner ? `
      <details class="list-card household-details">
        <summary>Rename household</summary>
        <form id="rename-household">
          ${inputField("Household name", { id: "household-name", name: "displayName", value: household.display_name, required: true, attributes: 'maxlength="100"' })}
          ${formError()}
          <button class="btn btn-primary mt16" type="submit">Save name</button>
        </form>
      </details>` : ""}`);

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

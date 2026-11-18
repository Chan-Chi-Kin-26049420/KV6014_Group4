import { rememberCurrentView, state } from "../../data/state.js";
import { leaveHousehold, renameHousehold } from "../../services/households.js";
import { linkRow, sectionHead, tabbar, toast, topbar } from "../../ui/components.js";
import { bindConfirmCard, confirmCard } from "../../ui/confirm.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { go } from "../../ui/navigation.js";
import { paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";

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
      </details>` : ""}

    ${sectionHead("Leave household")}
    ${confirmCard("leave-household", {
      text: isOwner
        ? "If other members remain, the oldest becomes the owner. If you are the last member, the household and its records are removed."
        : "You will stop seeing this household's food and meal plans.",
      action: "Leave household",
      question: `<strong>Leave ${escapeHtml(household.display_name)}?</strong>`,
      keep: "Stay",
      confirm: "Yes, leave"
    })}`);

  bindConfirmCard("leave-household", async () => {

    await leaveHousehold();

    if (state.household?.household_id === household.household_id) {
      state.household = null;
    }

    if (isCurrent()) {
      go("households", {}, false);
      toast("You left the household.");
    }

  });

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

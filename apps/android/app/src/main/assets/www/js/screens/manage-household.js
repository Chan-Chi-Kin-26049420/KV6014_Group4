import { route, state } from "../data/state.js";
import { renameHousehold } from "../services/account.js";
import { topbar, tabbar, toast } from "../ui/components.js";
import { $, screenElement } from "../ui/dom.js";
import { submitForm } from "../ui/forms.js";
import { go } from "../ui/navigation.js";
import { escapeHtml } from "../utils/format.js";

export function renderManageHousehold() {
  tabbar("profile");
  const household = state.household;
  const token = state.settings.token;
  const isOwner = household.role === "OWNER";

  screenElement.innerHTML = `${topbar("Manage household")}
    <section class="card mb16"><h2>${escapeHtml(household.display_name)}</h2><p class="muted mt8">${isOwner ? "You manage this household." : "You are a member of this household."}</p>
      ${isOwner ? '<button class="btn btn-primary mt16" data-go="invite">Invite a member</button>' : '<p class="tiny mt12">Ask the owner to invite anyone else who shares your home.</p>'}</section>
    ${isOwner ? `<details class="card household-details mb16"><summary>Rename household</summary><form id="rename-household" class="mt16">
      <div class="field"><label for="household-name">Household name</label><input id="household-name" name="displayName" maxlength="100" required value="${escapeHtml(household.display_name)}"></div>
      <p class="error mt12" hidden></p><button class="btn btn-primary mt16" type="submit">Save name</button>
    </form></details>` : ""}
    <button class="btn btn-soft mb16" data-go="households">Households & invitations</button>
    <button class="btn btn-outline" data-go="profile">Back to profile</button>`;

  const form = $("#rename-household");
  if (form) form.onsubmit = event => {
    event.preventDefault();
    return submitForm(form, async () => {
      await renameHousehold(form.displayName.value.trim());
      if (state.household?.household_id === household.household_id && state.settings.token === token && route.name === "manage-household") {
        go("manage-household", {}, false);
        toast("Household name updated.");
      }
    });
  };
}

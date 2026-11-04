import { state } from "../../data/state.js";
import { acceptInvitation, createHousehold, getHouseholds, getInvitations, selectHousehold } from "../../services/households.js";
import { header, hideTabbar, tabbar, topbar } from "../../ui/components.js";
import { $, screenElement } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { go } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";

export function renderHouseholds() {

  // Keep household management inside the app once a household is open
  if (state.household) {
    tabbar("profile");
  } else {
    hideTabbar();
  }

  loadScreen({ frame: state.household ? topbar("Households") : header("Households"), label: "Loading households…", switcher: false }, async () => {

    const [households, invitations] = await Promise.all([getHouseholds(), getInvitations()]);
    return { households, invitations };

  }, showHouseholds);

}

function showHouseholds({ households, invitations }) {

  const hasHouseholds = households.length > 0;

  paint(`
    ${state.household ? topbar("Households") : header(hasHouseholds ? "Choose a household" : "Set up your household")}
    <p class="muted mb16">${hasHouseholds ? "Open a household to see its food and meal plans." : "Create a shared home for your food and meals, or join someone who has invited you."}</p>
    ${formError("mb16", "household-error")}

    ${hasHouseholds ? householdList(households) : ""}
    ${invitationList(invitations)}

    <details class="card household-details" ${hasHouseholds || invitations.length ? "" : "open"}>
      <summary>Create a household</summary>
      <form id="create-household" class="mt16">
        ${inputField("Household name", { id: "household-name", name: "displayName", required: true, attributes: 'maxlength="100" placeholder="e.g. Our home"' })}
        <button class="btn btn-primary" type="submit">Create household</button>
      </form>
    </details>

    ${state.household ? '<button class="btn btn-outline mt16" data-go="home">Back to home</button>' : '<button class="btn btn-outline mt16" data-act="logout">Log out</button>'}`, { switcher: false });

  bindHouseholds(households);

}

function householdList(households) {

  return `
    <section class="card mb16" aria-label="Available households">
      ${households.map(household => `
        <button class="household-choice" data-household="${escapeHtml(household.household_id)}">
          <span class="grow"><strong>${escapeHtml(household.display_name)}</strong><span class="muted">${household.role === "OWNER" ? "Owner" : "Member"}</span></span>
          ${state.household?.household_id === household.household_id ? '<span class="tag ok">Current</span>' : '<span aria-hidden="true">›</span>'}
        </button>`).join("")}
    </section>`;

}

function invitationList(invitations) {

  return `
    <section class="card mb16 household-invitations">
      <h2 class="mb12">Invitations${invitations.length ? ` (${invitations.length})` : ""}</h2>
      ${invitations.map(invitation => `
        <div class="invitation-row">
          <strong>${escapeHtml(invitation.household_name)}</strong>
          <button class="btn btn-soft" data-invitation="${escapeHtml(invitation.invitation_id)}">Accept invitation</button>
        </div>`).join("") || '<p class="muted">No invitations yet.</p>'}
      <p class="tiny mt12">To join a household, ask its owner to invite <strong>${escapeHtml(state.user.email)}</strong>.</p>
      <button class="link mt12" data-act="reload">Refresh invitations</button>
    </section>`;

}

function bindHouseholds(households) {

  // Every action on this screen reports failures in the same message at the top
  const error = $("#household-error");

  screenElement.querySelectorAll("[data-household]").forEach(button => {
    button.onclick = () => {
      openHousehold(households.find(household => household.household_id === button.dataset.household));
    };
  });

  screenElement.querySelectorAll("[data-invitation]").forEach(button => {
    button.onclick = () => submitForm(button, async () => {
      const household = await acceptInvitation(button.dataset.invitation);
      await openNewHousehold(household.household_id);
    }, error);
  });

  const form = $("#create-household");
  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {
      const household = await createHousehold(form.displayName.value.trim());
      await openNewHousehold(household.household_id);
    }, error);

  };

}

function openHousehold(household) {

  selectHousehold(household);
  go("home", {}, false);

}

// Read the membership back so the household includes this account's role
async function openNewHousehold(householdId) {

  const households = await getHouseholds();
  const household = households.find(item => item.household_id === householdId);

  if (!household) {
    throw new Error("This household is not available to your account.");
  }

  openHousehold(household);

}

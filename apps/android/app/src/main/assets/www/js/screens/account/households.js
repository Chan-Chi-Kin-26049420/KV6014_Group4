import { rememberCurrentView, state } from "../../data/state.js";
import { acceptInvitation, createHousehold, declineInvitation, getHouseholds, getInvitations, selectHousehold } from "../../services/households.js";
import { ICONS } from "../../ui/assets.js";
import { header, hideTabbar, sectionHead, tabbar, topbar } from "../../ui/components.js";
import { $, screenElement } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { go } from "../../ui/navigation.js";
import { loadScreen, paint, reloadScreen } from "../../ui/screen.js";
import { escapeHtml, initials } from "../../utils/format.js";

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

    <details class="list-card household-details mt16" ${hasHouseholds || invitations.length ? "" : "open"}>
      <summary>Start a new household</summary>
      <form id="create-household" class="mt16">
        ${inputField("Household name", { id: "household-name", name: "displayName", required: true, attributes: 'maxlength="100" placeholder="e.g. Our home"' })}
        <button class="btn btn-primary" type="submit">Create household</button>
      </form>
    </details>

    ${state.household ? "" : '<button class="btn btn-outline mt16" data-act="logout">Log out</button>'}`, { switcher: false });

  bindHouseholds(households);

}

function householdList(households) {

  return `
    ${sectionHead("Your households")}
    <section class="list-card" aria-label="Your households">
      ${households.map(household => `
        <button class="household-choice" data-household="${escapeHtml(household.household_id)}">
          <span class="household-badge" aria-hidden="true">${escapeHtml(initials(household.display_name))}</span>
          <span class="grow"><strong>${escapeHtml(household.display_name)}</strong><span class="tiny">${household.role === "OWNER" ? "Owner" : "Member"}</span></span>
          ${state.household?.household_id === household.household_id ? '<span class="tag ok">Open now</span>' : `<span class="chev">${ICONS.chevron}</span>`}
        </button>`).join("")}
    </section>`;

}

function invitationList(invitations) {

  return `
    ${sectionHead("Invitations", '<button class="link" data-act="reload">Refresh</button>')}
    <section class="list-card household-invitations">
      ${invitations.map(invitation => `
        <div class="invitation-row">
          <span class="household-badge" aria-hidden="true">${escapeHtml(initials(invitation.household_name))}</span>
          <strong class="grow">${escapeHtml(invitation.household_name)}</strong>
          <button class="btn btn-text" data-decline-invitation="${escapeHtml(invitation.invitation_id)}">Decline</button>
          <button class="btn btn-soft" data-invitation="${escapeHtml(invitation.invitation_id)}">Join</button>
        </div>`).join("") || '<p class="muted">No invitations right now.</p>'}
      <p class="tiny mt12">To join a household, ask its owner to invite <strong>${escapeHtml(state.user.email)}</strong>.</p>
    </section>`;

}

function bindHouseholds(households) {

  // Every action on this screen reports failures in the same message at the top
  const error = $("#household-error");
  const isCurrent = rememberCurrentView();

  screenElement.querySelectorAll("[data-household]").forEach(button => {
    button.onclick = () => {
      openHousehold(households.find(household => household.household_id === button.dataset.household));
    };
  });

  screenElement.querySelectorAll("[data-invitation]").forEach(button => {
    button.onclick = () => submitForm(button, async () => {
      const household = await acceptInvitation(button.dataset.invitation);
      await openNewHousehold(household.household_id, isCurrent);
    }, error);
  });

  screenElement.querySelectorAll("[data-decline-invitation]").forEach(button => {
    button.onclick = () => submitForm(button, async () => {
      await declineInvitation(button.dataset.declineInvitation);
      reloadScreen(isCurrent);
    }, error);
  });

  const form = $("#create-household");
  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {
      const household = await createHousehold(form.displayName.value.trim());
      await openNewHousehold(household.household_id, isCurrent);
    }, error);

  };

}

function openHousehold(household) {

  selectHousehold(household);
  go("home", {}, false);

}

// Read the membership back so the household includes this account's role
async function openNewHousehold(householdId, isCurrent) {

  const households = await getHouseholds();
  const household = households.find(item => item.household_id === householdId);

  if (!household) {
    throw new Error("This household is not available to your account.");
  }

  if (isCurrent()) {
    openHousehold(household);
  }

}

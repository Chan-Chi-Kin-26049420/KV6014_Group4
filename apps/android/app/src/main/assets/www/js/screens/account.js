import { state, ui } from "../data/state.js";
import { apiRequest, householdPath } from "../services/api.js";
import { loadHouseholds, login, registerAccount, selectHousehold } from "../services/account.js";
import { $, screenElement, tabbarElement } from "../ui/dom.js";
import { loadingPlaceholder } from "../ui/components.js";
import { go } from "../ui/navigation.js";
import { escapeHtml } from "../utils/format.js";

export function renderLogin(register = false) {

  tabbarElement.hidden = true;

  screenElement.classList.add("no-tabs");

  screenElement.innerHTML = `
    <section class="account-intro"><span class="brand-mark">🍃</span>
      <h1>FoodPlan</h1><p class="muted mt8">One household. Less food waste.</p></section>
    <section class="card"><h2 class="mb16">${register ? "Create your account" : "Welcome back"}</h2>
      <form id="login-form">
        ${register ? '<div class="field"><label for="display-name">Your name</label><input id="display-name" name="displayName" autocomplete="name" required maxlength="100"></div>' : ""}
        <div class="field"><label for="email">Email</label><input id="email" name="email" type="email" autocomplete="username" required></div>
        <div class="field"><label for="password">Password</label><input id="password" name="password" type="password" autocomplete="${register ? "new-password" : "current-password"}" ${register ? 'minlength="8" maxlength="128"' : ""} required></div>
        <p class="error mb16" role="alert" id="account-error" hidden></p>
        <button class="btn btn-primary" type="submit">${register ? "Create account" : "Log in"}</button>
      </form>
      <button class="link mt16" id="toggle-registration">${register ? "Already have an account? Log in" : "New to FoodPlan? Create an account"}</button>
    </section>`;
    
  $("#toggle-registration").onclick = () => renderLogin(!register);

  $("#login-form").onsubmit = async event => {
    event.preventDefault();
    const form = event.currentTarget;
    await submitForm(form, async () => {

      if (register) await registerAccount(
        form.displayName.value.trim(), 
        form.email.value, 
        form.password.value
      );
      else await login(
        form.email.value, 
        form.password.value
      );

      go("households", {}, false);

    });
  };
}

export function renderHouseholds() {
  tabbarElement.hidden = true;
  screenElement.classList.add("no-tabs");
  screenElement.innerHTML = `
    <h1 class="mb8">Your households</h1><p class="muted mb16">Choose who you are planning with.</p>
    <div id="household-loading"></div>
    <div class="card mb16">
      ${state.households.map(household => `<button class="household-choice" data-household="${escapeHtml(household.household_id)}"><span><strong>${escapeHtml(household.display_name)}</strong><span class="muted">${household.role === "OWNER" ? "Owner" : "Member"}</span></span><span>›</span></button>`).join("") || '<p class="muted">Create a household or accept an invitation to get started.</p>'}
    </div>
    <h2 class="mb8">Join a household</h2>
    <div class="card mb16"><p class="muted mb12">Ask the household owner to invite your registered email: <strong>${escapeHtml(state.user.email)}</strong>.</p>
      ${(state.invitations || []).map(invitation => `<div class="invitation-row"><span>${escapeHtml(invitation.household_name)}</span><button class="pill" data-invitation="${invitation.invitation_id}">Accept invitation</button></div>`).join("") || '<p class="tiny">No pending invitations.</p>'}
      <button class="link mt12" id="refresh-households">Refresh invitations</button>
    </div>
    <form id="create-household" class="card"><h2 class="mb16">Create a household</h2><div class="field"><label for="household-name">Household name</label><input id="household-name" name="displayName" maxlength="100" required placeholder="e.g. Our home"></div><button class="btn btn-primary" type="submit">Create household</button></form>
    <p class="error mt16" role="alert" id="account-error" hidden></p>
    <button class="btn btn-outline mt16" data-act="logout">Log out</button>`;
  screenElement.querySelectorAll("[data-household]").forEach(button => {
    button.onclick = async () => submitForm(button, async () => {
      await openHousehold(button.dataset.household);
    });
  });
  screenElement.querySelectorAll("[data-invitation]").forEach(button => {
    button.onclick = async () => submitForm(button, async () => {
      const household = await apiRequest(`/users/me/invitations/${button.dataset.invitation}/accept`, { method: "POST" });
      await loadHouseholds();
      await openHousehold(household.household_id);
    });
  });
  const refresh = $("#refresh-households");
  if (refresh) refresh.onclick = () => submitForm(refresh, async () => { await loadHouseholds(); renderHouseholds(); });
  const form = $("#create-household");
  if (form) form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      const household = await apiRequest("/households", { method: "POST", body: { display_name: form.displayName.value.trim() } });
      await loadHouseholds();
      await openHousehold(household.household_id);
    });
  };
}

async function openHousehold(householdId) {
  const loading = $("#household-loading");
  if (loading) loading.innerHTML = loadingPlaceholder("Loading household food and meals…");
  try {
    if (await selectHousehold(householdId)) go("home", {}, false);
  } finally {
    if (loading) loading.replaceChildren();
  }
}

export function renderInvite() {
  tabbarElement.hidden = true;
  screenElement.classList.add("no-tabs");
  screenElement.innerHTML = `<h1 class="mb16">Invite a member</h1>
    <form class="card" id="invite-form"><p class="muted mb16">They can accept the invitation from Your households.</p>
      <div class="field"><label for="invite-email">Registered email</label><input id="invite-email" name="email" type="email" required></div>
      <div class="field"><label for="invite-days">Valid for (days)</label><input id="invite-days" name="days" type="number" min="1" max="30" value="7" required></div>
      <p class="error mb16" role="alert" id="account-error" hidden></p><button class="btn btn-primary" type="submit">Create invitation</button></form>
      <button class="btn btn-soft mt16" data-go="manage-household">Back to manage household</button>`;
  const form = $("#invite-form");
  form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      await apiRequest(householdPath("/invitations"), { method: "POST", body: { email: form.email.value, expires_in_days: Number(form.days.value) } });
      form.innerHTML = '<h2>Invitation created</h2><p class="muted mt8">The member can now accept it in their account.</p>';
    });
  };
}

async function submitForm(element, operation) {
  if (ui.busy) return;
  ui.busy = true;
  const buttons = element.matches("button") ? [element] : [...element.querySelectorAll("button")];
  buttons.forEach(button => button.disabled = true);
  const error = $("#account-error");
  if (error) error.hidden = true;
  try { await operation(); }
  catch (failure) {
    const current = $("#account-error");
    if (current) { current.textContent = failure.message; current.hidden = false; }
  } finally {
    ui.busy = false;
    buttons.forEach(button => button.disabled = false);
  }
}

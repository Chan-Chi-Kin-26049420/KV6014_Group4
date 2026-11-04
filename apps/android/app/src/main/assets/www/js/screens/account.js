import { state, ui } from "../data/state.js";
import { apiRequest, householdPath } from "../services/api.js";
import { loadHouseholds, login, registerAccount, selectHousehold } from "../services/account.js";
import { $, screenElement, tabbarElement } from "../ui/dom.js";
import { header, loadingPlaceholder, tabbar, topbar } from "../ui/components.js";
import { go, goToAccountHome } from "../ui/navigation.js";
import { escapeHtml } from "../utils/format.js";

export function renderLogin(register = false) {

  tabbarElement.hidden = true;

  screenElement.classList.add("no-tabs");

  screenElement.innerHTML = `
    <section class="account-intro"><span class="brand-mark" aria-hidden="true"><img src="images/foodplan-leaf.png" alt="" width="58" height="58"></span>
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

      await goToAccountHome();

    });
  };
}

export function renderHouseholds() {

  // Keep household management inside the app once a household is open.
  const hasHouseholds = state.households.length > 0;
  const invitations = state.invitations || [];
  if (state.household) {
    tabbar("profile");
  } else {
    tabbarElement.hidden = true;
    screenElement.classList.add("no-tabs");
  }

  screenElement.innerHTML = `
    ${state.household ? topbar("Households") : header(hasHouseholds ? "Choose a household" : "Set up your household")}
    <p class="muted mb16">${hasHouseholds ? "Open a household to see its food and meal plans." : "Create a shared home for your food and meals, or join someone who has invited you."}</p>
    <p class="error mb16" role="alert" id="account-error" hidden></p>
    <div id="household-loading"></div>
    ${hasHouseholds ? `<section class="card mb16" aria-label="Available households">
      ${state.households.map(household => `<button class="household-choice" data-household="${escapeHtml(household.household_id)}"><span class="grow"><strong>${escapeHtml(household.display_name)}</strong><span class="muted">${household.role === "OWNER" ? "Owner" : "Member"}</span></span>${state.household?.household_id === household.household_id ? '<span class="tag ok">Current</span>' : '<span aria-hidden="true">›</span>'}</button>`).join("")}
    </section>` : ""}
    <section class="card mb16 household-invitations"><h2 class="mb12">Invitations${invitations.length ? ` (${invitations.length})` : ""}</h2>
      ${invitations.map(invitation => `<div class="invitation-row"><strong>${escapeHtml(invitation.household_name)}</strong><button class="btn btn-soft" data-invitation="${escapeHtml(invitation.invitation_id)}">Accept invitation</button></div>`).join("") || '<p class="muted">No invitations yet.</p>'}
      <p class="tiny mt12">To join a household, ask its owner to invite <strong>${escapeHtml(state.user.email)}</strong>.</p>
      <button class="link mt12" id="refresh-households">Refresh invitations</button>
    </section>
    <details class="card household-details" ${hasHouseholds || invitations.length ? "" : "open"}>
      <summary>Create a household</summary>
      <form id="create-household" class="mt16"><div class="field"><label for="household-name">Household name</label><input id="household-name" name="displayName" maxlength="100" required placeholder="e.g. Our home"></div><button class="btn btn-primary" type="submit">Create household</button></form>
    </details>
    ${state.household ? '<button class="btn btn-outline mt16" data-go="home">Back to home</button>' : '<button class="btn btn-outline mt16" data-act="logout">Log out</button>'}`;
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

  // Make the household and owner-only permission clear before showing the form.
  tabbar("profile");
  if (state.household.role !== "OWNER") {
    screenElement.innerHTML = `${topbar("Invite a member")}<section class="card"><p class="muted">Only the household owner can invite members.</p><button class="btn btn-soft mt16" data-go="manage-household">Back to household</button></section>`;
    return;
  }
  screenElement.innerHTML = `${topbar("Invite a member")}
    <p class="muted mb16">Share <strong>${escapeHtml(state.household.display_name)}</strong> with someone you live with.</p>
    <form class="card" id="invite-form"><p class="muted mb16">They need a FoodPlan account. Their invitation will appear in the app under Households.</p>
      <div class="field"><label for="invite-email">Registered email</label><input id="invite-email" name="email" type="email" required></div>
      <div class="field"><label for="invite-days">Valid for (days)</label><input id="invite-days" name="days" type="number" min="1" max="30" value="7" required></div>
      <p class="error mb16" role="alert" id="account-error" hidden></p><button class="btn btn-primary" type="submit">Create invitation</button></form>
      <button class="btn btn-outline mt16" data-go="manage-household">Back to household</button>`;
  const form = $("#invite-form");
  form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      const email = form.email.value.trim();
      await apiRequest(householdPath("/invitations"), { method: "POST", body: { email, expires_in_days: Number(form.days.value) } });
      form.innerHTML = `<div role="status"><h2>Invitation created</h2><p class="muted mt8">${escapeHtml(email)} can accept it from Households in FoodPlan. Let them know to open the app.</p></div><button class="btn btn-soft mt16" type="button" data-go="invite">Invite another member</button>`;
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

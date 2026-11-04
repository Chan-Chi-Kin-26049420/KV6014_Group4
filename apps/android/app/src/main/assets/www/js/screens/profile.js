import { state } from "../data/state.js";
import { availableStorage } from "../services/food.js";
import { header, tabbar } from "../ui/components.js";
import { screenElement } from "../ui/dom.js";
import { escapeHtml, initials } from "../utils/format.js";

export function renderProfile() {
  tabbar("profile");
  const stock = availableStorage();
  const planned = state.meals.filter(meal => meal.status === "PLANNED");
  screenElement.innerHTML = `${header("Profile")}
    <section class="profile-card mb16"><span class="avatar">${escapeHtml(initials(state.user.display_name))}</span><div class="grow"><strong>${escapeHtml(state.user.display_name)}</strong><p class="muted mt8">${escapeHtml(state.user.email)}</p><span class="tag ok mt8">${state.household.role === "OWNER" ? "Household owner" : "Household member"}</span></div></section>
    <div class="stat-grid three"><div class="stat-tile"><span>Food in stock</span><strong>${stock.length}</strong></div><div class="stat-tile"><span>Meals planned</span><strong>${planned.length}</strong></div><div class="stat-tile"><span>Opened / leftover</span><strong>${stock.filter(item => item.is_opened || item.is_leftover).length}</strong></div></div>
    <div class="section-head"><h2>Your household</h2><span class="pill">${state.household.role === "OWNER" ? "Owner" : "Member"}</span></div>
    <div class="card mb16"><h2>${escapeHtml(state.household.display_name)}</h2>
      ${state.household.role === "OWNER" ? '<button class="btn btn-primary mt16" data-go="invite">Invite a member</button>' : ""}
      <button class="profile-link" data-go="manage-household"><span>Manage household</span><span>›</span></button>
      <button class="profile-link" data-go="households"><span>Households & invitations</span>${state.invitations.length ? `<span class="tag blue">${state.invitations.length} new</span>` : '<span>›</span>'}</button></div>
    <div class="tip mb16"><strong>One shared record</strong>Keep food, meal plans and attendance up to date with your household.</div>
    <button class="btn btn-outline" data-act="logout">Log out</button>`;
}

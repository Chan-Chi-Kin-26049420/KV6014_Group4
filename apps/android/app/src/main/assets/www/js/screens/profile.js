import { state } from "../data/state.js";
import { availableStorage } from "../services/food.js";
import { header, tabbar } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { screenElement } from "../ui/dom.js";
import { escapeHtml } from "../utils/format.js";

export function renderProfile() {
  tabbar("profile");
  const stock = availableStorage();
  const planned = state.meals.filter(meal => meal.status === "PLANNED");
  screenElement.innerHTML = `${header("Profile")}
    <section class="banner compact">${ICONS.leaf}<h3>One family, one shared plan</h3><p class="banner-note">${escapeHtml(state.household.display_name)}</p><div class="stats"><div><strong>${stock.length}</strong><span>food records in stock</span></div><div><strong>${planned.length}</strong><span>meals planned</span></div></div></section>
    <div class="section-head"><h2>Your account</h2></div>
    <div class="card account-card"><span class="avatar">${escapeHtml(state.user.display_name.charAt(0))}</span><div><strong>${escapeHtml(state.user.display_name)}</strong><p class="muted mt8">${escapeHtml(state.user.email)}</p></div></div>
    <div class="section-head"><h2>Your household</h2><span class="pill">${state.household.role === "OWNER" ? "Owner" : "Member"}</span></div>
    <div class="card mb16"><h2>${escapeHtml(state.household.display_name)}</h2>
      <button class="profile-link" data-go="manage-household"><span>Manage household</span><span>›</span></button>
      <button class="profile-link" data-go="households"><span>Switch or join a household</span><span>›</span></button></div>
    <button class="btn btn-outline" data-act="logout">Log out</button>`;
}

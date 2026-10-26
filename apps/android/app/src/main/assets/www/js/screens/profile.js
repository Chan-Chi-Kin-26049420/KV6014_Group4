import { state } from "../data/state.js";
import { header, tabbar } from "../ui/components.js";
import { screenElement } from "../ui/dom.js";
import { escapeHtml } from "../utils/format.js";

export function renderFamily() {
  tabbar("family");
  screenElement.innerHTML = `${header("Profile")}
    <section class="banner compact"><h3>${escapeHtml(state.user.display_name)}</h3><p class="banner-note">${escapeHtml(state.user.email)}</p></section>
    <div class="section-head"><h2>Your household</h2></div>
    <div class="card mb16"><h2>${escapeHtml(state.household.display_name)}</h2><p class="muted mt8">${state.household.role === "OWNER" ? "Owner" : "Member"}</p>
      <button class="btn btn-soft mt16" data-go="households">Switch or join a household</button>
      ${state.household.role === "OWNER" ? '<button class="btn btn-primary mt12" data-go="invite">Invite a member</button>' : ""}</div>
    <button class="btn btn-outline" data-act="logout">Log out</button>`;
}

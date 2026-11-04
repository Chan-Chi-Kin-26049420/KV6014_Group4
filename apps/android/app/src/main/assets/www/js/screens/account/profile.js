import { state } from "../../data/state.js";
import { getFoodStock, openedStorage } from "../../services/food.js";
import { getInvitations } from "../../services/households.js";
import { getMeals, plannedMeals } from "../../services/meals.js";
import { header, tabbar } from "../../ui/components.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, initials } from "../../utils/format.js";

export function renderProfile() {

  tabbar("profile");

  const frame = header("Profile");

  loadScreen({ frame, label: "Loading your profile…" }, async () => {

    const [stock, meals, invitations] = await Promise.all([getFoodStock(), getMeals(), getInvitations()]);
    return { stock, meals, invitations };

  }, data => showProfile(frame, data));

}

function showProfile(frame, { stock, meals, invitations }) {

  const { household, user } = state;
  const isOwner = household.role === "OWNER";

  paint(`
    ${frame}
    <section class="profile-card mb16">
      <span class="avatar">${escapeHtml(initials(user.display_name))}</span>
      <div class="grow">
        <strong>${escapeHtml(user.display_name)}</strong>
        <p class="muted mt8">${escapeHtml(user.email)}</p>
        <span class="tag ok mt8">${isOwner ? "Household owner" : "Household member"}</span>
      </div>
    </section>

    <div class="stat-grid three">
      <div class="stat-tile"><span>Food in stock</span><strong>${stock.available.length}</strong></div>
      <div class="stat-tile"><span>Meals planned</span><strong>${plannedMeals(meals).length}</strong></div>
      <div class="stat-tile"><span>Opened / leftover</span><strong>${openedStorage(stock.available).length}</strong></div>
    </div>

    <div class="section-head"><h2>Your household</h2><span class="pill">${isOwner ? "Owner" : "Member"}</span></div>
    <div class="card mb16">
      <h2>${escapeHtml(household.display_name)}</h2>
      ${isOwner ? '<button class="btn btn-primary mt16" data-go="invite">Invite a member</button>' : ""}
      <button class="profile-link" data-go="manage-household"><span>Manage household</span><span>›</span></button>
      <button class="profile-link" data-go="households"><span>Households & invitations</span>${invitations.length ? `<span class="tag blue">${invitations.length} new</span>` : "<span>›</span>"}</button>
    </div>

    <div class="tip mb16"><strong>One shared record</strong>Keep food, meal plans and attendance up to date with your household.</div>
    <button class="btn btn-outline" data-act="logout">Log out</button>`);

}

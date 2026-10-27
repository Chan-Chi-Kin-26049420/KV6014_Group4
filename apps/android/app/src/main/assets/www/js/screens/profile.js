import { state } from "../data/state.js";
import { availableStorage } from "../services/food.js";
import { header, tabbar, householdSwitcher, sectionHead } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { screenEl } from "../ui/dom.js";
import { escapeHtml, initials, plural } from "../utils/format.js";

// ===== Family 家庭頁 =====
// 展示目前使用者、家庭統計和家庭操作入口。
// 邀請按鈕只對 OWNER 顯示；成員也能看到家庭資訊，但不能邀請別人。

export function renderFamily() {
  tabbar("family");
  const stock = availableStorage();
  const opened = stock.filter(item => item.is_opened || item.is_leftover);
  const planned = state.meals.filter(meal => meal.status === "PLANNED");

  screenEl.innerHTML = `${householdSwitcher()}
    ${header("Family", "", "Your household")}
    <section class="profile-card mb16">
      <span class="avatar">${escapeHtml(initials(state.user.display_name))}</span>
      <span class="grow">
        <span class="food-name">${escapeHtml(state.user.display_name)}</span>
        <span class="food-meta">${escapeHtml(state.user.email)}</span>
        <span class="row gap6 mt8"><span class="tag ok">${state.household.role === "OWNER" ? "Household owner" : "Household member"}</span></span>
      </span>
    </section>

    <div class="stat-grid three mb16">
      <div class="stat-tile"><span>Food tracked</span><strong>${stock.length}</strong><p class="tiny">${plural(stock.length, "item")} in the kitchen</p></div>
      <div class="stat-tile"><span>Meals planned</span><strong>${planned.length}</strong><p class="tiny">coming up</p></div>
      <div class="stat-tile"><span>Use next</span><strong>${opened.length}</strong><p class="tiny">opened or leftover</p></div>
    </div>

    ${sectionHead("Household", "", "")}
    <section class="card mb16">
      <div class="row between gap12">
        <div class="grow"><h2>${escapeHtml(state.household.display_name)}</h2><p class="muted mt4">Share one food record and meal plan with everyone at home.</p></div>
        <span class="avatar soft">${escapeHtml(initials(state.household.display_name))}</span>
      </div>
      <div class="divider"></div>
      <button class="btn btn-soft" data-go="households">Switch or join a household</button>
      ${state.household.role === "OWNER" ? '<button class="btn btn-primary mt8" data-go="invite">Invite a member</button>' : ""}
    </section>

    ${sectionHead("How it works", "", "")}
    <div class="tip mb16"><strong>${ICONS.leafSmall} One shared record</strong>Everyone can update food, attendance and meal plans. Changes appear for the whole household, so the plan stays accurate.</div>

    <button class="btn btn-outline" data-act="logout">Log out</button>
    <p class="tiny center mt16">FoodPlan · Less waste, better meals.</p>`;

  // 沒有庫存時額外顯示一條"開始使用"的提示。
  if (!stock.length) {
    screenEl.querySelector(".stat-grid").insertAdjacentHTML("afterend", `<div class="tip mb16"><strong>${ICONS.leafSmall} Get started</strong>Add your first food to see the household record come to life.</div>`);
  }
}

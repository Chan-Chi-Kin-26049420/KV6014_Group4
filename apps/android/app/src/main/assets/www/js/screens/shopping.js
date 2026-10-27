import { state } from "../data/state.js";
import { availableStorage, unreservedStorage, nameOf, categoryOf } from "../services/food.js";
import { header, tabbar, householdSwitcher, sectionHead, foodRow } from "../ui/components.js";
import { ICONS, emoji } from "../ui/assets.js";
import { screenEl } from "../ui/dom.js";
import { escapeHtml, qtyLabel } from "../utils/format.js";

// ===== 購物前檢查 =====
// 目前後端沒有購物清單介面，所以這一頁的定位是"先看家裡有什麼"：
//   1. 已有庫存（避免重複買）；
//   2. 還沒有被任何餐點預留的食材（最容易被忘記）；
//   3. 購物清單區域標記為 Soon，只展示設計佔位。

export function renderShopping() {
  tabbar("shopping");
  const stock = availableStorage();
  // 只列出還沒被任何餐點預留的食材，文案「no meal reservation」才正確。
  const unplanned = unreservedStorage();
  const planned = state.meals.filter(meal => meal.status === "PLANNED");

  screenEl.innerHTML = `${householdSwitcher()}
    ${header("Shopping check", "", "Before you buy")}
    <section class="hero">
      ${ICONS.leaf}
      <div class="hero-kicker">${ICONS.shopping}<span>Shop your kitchen first</span></div>
      <h2>See what you have before you add more.</h2>
      <p>Check quantities and planned meals first. It is the easiest way to avoid duplicate purchases.</p>
      <div class="hero-stats three">
        <div class="hero-stat"><strong>${stock.length}</strong><span>at home</span></div>
        <div class="hero-stat"><strong>${unplanned.length}</strong><span>need a plan</span></div>
        <div class="hero-stat"><strong>${planned.length}</strong><span>meals planned</span></div>
      </div>
    </section>

    ${sectionHead("Already at home", "Inventory", "pantry")}
    <div class="card card-list">${stock.slice(0, 8).map(foodRow).join("") || '<p class="muted" style="padding:14px 0">No food recorded yet. Add what you have first.</p>'}</div>

    ${sectionHead("Needs a plan before shopping", "Meal plan", "meals")}
    <div class="card card-list">${unplanned.slice(0, 5).map(item => `
      <button class="shopping-item food-link" data-go="food" data-id="${item.storage_id}">
        <div class="thumb" style="background:var(--green-soft)"><span class="thumb-emoji">${emoji(nameOf(item))}</span></div>
        <span class="shopping-item-body"><span class="food-name">${escapeHtml(nameOf(item))}</span><span class="food-meta">${escapeHtml(categoryOf(item))} · no meal reservation</span></span>
        <span class="amount-pill">${qtyLabel(item.remaining_quantity, item.unit)}</span>
      </button>`).join("") || '<p class="muted" style="padding:14px 0">Every food record has a plan. Nice work.</p>'}</div>

    ${sectionHead("Your shopping list")}
    <section class="card">
      <div class="row between gap10">
        <div><h2>Nothing to buy yet</h2><p class="muted mt4">Shopping lists are not available in this prototype. Use this page as a stock check before you shop.</p></div>
        <span class="tag">Soon</span>
      </div>
      <div class="divider"></div>
      <div class="row gap10"><span class="quick-btn grow" style="box-shadow:none;padding:0;min-height:0"><span class="ico">${ICONS.check}</span><span>Check quantities at home</span></span></div>
      <div class="row gap10 mt10"><span class="quick-btn grow" style="box-shadow:none;padding:0;min-height:0"><span class="ico">${ICONS.calendar}</span><span>Check planned meals</span></span></div>
      <div class="row gap10 mt10"><span class="quick-btn grow" style="box-shadow:none;padding:0;min-height:0"><span class="ico">${ICONS.leafSmall}</span><span>Only buy what is missing</span></span></div>
    </section>

    <button class="btn btn-primary mt16" data-go="pantry">Review all inventory</button>`;

  // 沒有庫存時，在 hero 下方補一個"從現有食物開始"的空狀態。
  if (!stock.length) {
    screenEl.querySelector(".hero").insertAdjacentHTML("afterend", `<section class="empty mb16" style="margin-top:-6px">
      <h3>Start with what you have</h3><p class="muted mt4">Add a few food records and this page will warn you before you buy duplicates.</p>
      <button class="btn btn-primary mt16" data-go="add-food">Add food</button>
    </section>`);
  }
}

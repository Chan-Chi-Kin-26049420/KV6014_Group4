import { route, state, ui } from "../data/state.js";
import {
  availableStorage, nameOf, storageById, updateStorage, reduceStorage, markLeftover, categoryOf
} from "../services/food.js";
import { apiRequest, householdPath } from "../services/api.js";
import {
  header, topbar, tabbar, foodCard, householdSwitcher,
  toast, statusTag, emptyState, skeletonGrid, infoTile
} from "../ui/components.js";
import { ICONS, emoji, photoImg, photoStyle } from "../ui/assets.js";
import { $, screenEl } from "../ui/dom.js";
import { go } from "../ui/navigation.js";
import { submitForm } from "../ui/forms.js";
import { escapeHtml, qtyLabel, addedLabel, dateTimeLabel } from "../utils/format.js";
import { CATEGORIES } from "../config.js";

// ===== Inventory 庫存列表與食物詳情 =====
// renderPantry：搜尋 + 分類篩選 + 兩列網格。
// renderFood：單個 storage 的詳情、可用量、歷史、狀態修改。
// 注意：
//   - 列表只顯示 status === "AVAILABLE" 的記錄；
//   - 詳情頁的非同步請求返回時，會先檢查"使用者是不是還停在這一頁"，避免把舊資料寫進新頁面。

export function renderPantry() {
  tabbar("pantry");
  const query = ui.search.trim().toLowerCase();
  const all = availableStorage();
  // 分類匹配不區分大小寫；搜尋同時匹配食物名稱。
  const stock = all.filter(item => {
    const inCategory = ui.pantryFilter === "All" || categoryOf(item).toLowerCase() === ui.pantryFilter.toLowerCase();
    return inCategory && nameOf(item).toLowerCase().includes(query);
  });

  screenEl.innerHTML = `${householdSwitcher()}
    ${header("Fresh at home", `<button class="icon-btn green" data-go="add-food" aria-label="Add food">${ICONS.plus}</button>`, "Inventory")}
    <p class="kicker">${all.length ? `${all.length} ${all.length === 1 ? "food record" : "food records"} in your kitchen` : "Keep track of every ingredient"}</p>
    <div class="search">${ICONS.search}<input id="search" aria-label="Search inventory" value="${escapeHtml(ui.search)}" placeholder="Search food"></div>
    <div class="chips" role="tablist" aria-label="Food categories">${CATEGORIES.map(category =>
      `<button class="chip ${ui.pantryFilter === category ? "active" : ""}" data-filter="${escapeHtml(category)}" role="tab" aria-selected="${ui.pantryFilter === category}">${escapeHtml(category)}</button>`
    ).join("")}</div>
    ${ui.loading ? skeletonGrid(4) : all.length === 0 ? emptyState({
      title: "Nothing here yet",
      text: "Add your first food and give it a plan before it is forgotten.",
      actionLabel: "Add food",
      actionGo: "add-food",
      fridge: true
    }) : stock.length === 0 ? emptyState({
      title: "No matches",
      text: "Try another search or category.",
      actionLabel: "Add food",
      actionGo: "add-food"
    }) : `<div class="food-grid">${stock.map(foodCard).join("")}</div>`}`;

  // 搜尋使用"輸入即重渲染"：更新 ui.search 後立刻重新畫這一頁。
  // 為了不讓輸入框失焦，重渲染後手動 focus 並把游標放回末尾。
  $("#search").oninput = event => {
    ui.search = event.target.value;
    renderPantry();
    const search = $("#search");
    search.focus();
    search.setSelectionRange(ui.search.length, ui.search.length);
  };
  screenEl.querySelectorAll("[data-filter]").forEach(button => {
    button.onclick = () => {
      ui.pantryFilter = button.dataset.filter;
      renderPantry();
      screenEl.scrollTop = 0;
    };
  });
}

export function renderFood() {
  tabbar("pantry");
  // 詳情頁依賴 route.params.id；資料被刪除或重新整理後找不到就退回列表。
  const storage = storageById(route.params.id);
  if (!storage) return go("pantry", {}, false);

  const name = nameOf(storage);
  const householdId = state.household.household_id;
  // 只有"仍可用"的記錄能編輯；已吃完/已丟棄只能看歷史。
  const editable = storage.status === "AVAILABLE";
  const relatedRecipes = state.recipes.slice(0, 2);
  const amount = Number(storage.current_quantity);

  screenEl.innerHTML = `${topbar(escapeHtml(name))}
    <section class="food-hero">
      <div class="visual" style="${photoStyle(name)}">
        ${photoImg(name)}
        <span class="big-emoji" aria-hidden="true">${emoji(name)}</span>
        <span class="hero-tag">${statusTag(storage)}</span>
      </div>
      <div class="hero-copy">
        <h2>${escapeHtml(name)}</h2>
        <div class="qty-block"><div><span class="amount">${escapeHtml(Number(storage.current_quantity).toLocaleString("en-GB", { maximumFractionDigits: 2 }))}</span> <span class="unit">${escapeHtml(storage.unit)}</span></div>
          <span class="tag ${storage.is_opened ? "soon" : "ok"}">${storage.is_opened ? "Opened" : "Unopened"}</span></div>
        <div class="hero-meta">${ICONS.clock}<span>${addedLabel(storage.created_at)}</span><span class="dot-sep"></span><span>${escapeHtml(storage.storage_location || "No location")}</span></div>
      </div>
    </section>

    <div class="info-grid mb16">
      ${infoTile("Location", escapeHtml(storage.storage_location || "Not set"))}
      ${infoTile("State", storage.food_state === "COOKED" ? "Cooked" : "Raw")}
      ${infoTile("Reserved", qtyLabel(storage.allocated_quantity, storage.unit))}
      ${infoTile("Leftover", storage.is_leftover ? "Yes" : "No")}
    </div>

    <div class="card mb16" id="availability"><p class="muted">Checking availability…</p></div>

    ${editable ? `<form class="card mb16" id="destination-form">
      <h2>Mark food destination</h2>
      <p class="muted mt4 mb12">What happened to this food? Keep the household record accurate.</p>
      <div class="action-grid" id="destination-actions" role="radiogroup" aria-label="Food destination">
        <button class="action-btn active" type="button" data-destination="consumed" role="radio" aria-checked="true"><span class="ico">🍽️</span>Consumed</button>
        <button class="action-btn" type="button" data-destination="discarded" role="radio" aria-checked="false"><span class="ico">🗑️</span>Discarded</button>
        <button class="action-btn" type="button" data-destination="leftover" role="radio" aria-checked="false"><span class="ico">🥡</span>Leftover</button>
      </div>
      <div class="field mt12" id="quantity-field">
        <label for="destination-quantity">Quantity used</label>
        <input id="destination-quantity" name="quantity" type="number" min="0.01" step="0.01" max="${escapeHtml(amount)}" value="${escapeHtml(amount)}" required>
        <p class="hint">Only the quantity you enter will be removed from your stock.</p>
      </div>
      <p class="error" role="alert" hidden></p>
      <button class="btn btn-primary mt8" type="submit">Save destination</button>
    </form>` : '<p class="muted mb16">This food record is closed. Its history is still available below.</p>'}

    ${editable ? `<details class="card mb16 details-card">
      <summary>Update food details ${ICONS.chevron}</summary>
      <form id="edit-stock" class="mt16">
        <div class="field"><label for="current-quantity">Current quantity (${escapeHtml(storage.unit)})</label><input id="current-quantity" name="quantity" type="number" min="0" step="0.01" required value="${escapeHtml(storage.current_quantity)}"></div>
        <div class="field"><label for="location">Storage location</label><input id="location" name="location" maxlength="100" value="${escapeHtml(storage.storage_location || "")}" placeholder="e.g. Refrigerator"></div>
        <div class="field"><label for="food-state">Food state</label><select id="food-state" name="foodState"><option value="RAW" ${storage.food_state === "RAW" ? "selected" : ""}>Raw</option><option value="COOKED" ${storage.food_state === "COOKED" ? "selected" : ""}>Cooked</option></select></div>
        <label class="check-row"><input name="opened" type="checkbox" ${storage.is_opened ? "checked" : ""}> Opened</label>
        <label class="check-row"><input name="leftover" type="checkbox" ${storage.is_leftover ? "checked" : ""}> Leftover</label>
        <p class="error" role="alert" hidden></p>
        <button class="btn btn-soft mt12" type="submit">Save details</button>
      </form>
    </details>` : ""}

    <div class="section-head"><h2>Use it next</h2></div>
    <div class="tip mb16"><strong>${ICONS.leafSmall} Make it count</strong>${relatedRecipes.length
      ? `Try ${escapeHtml(relatedRecipes.map(recipe => recipe.name).join(" or "))}, or add it to a planned meal before it is forgotten.`
      : "Add this food to a planned meal so it has a future use."}</div>
    ${relatedRecipes.map(recipe => `<button class="meal-card mb8" data-go="recipe" data-id="${recipe.recipe_id}">
      <span class="meal-emoji">🍲</span><span class="meal-card-body"><span class="food-name">${escapeHtml(recipe.name)}</span><span class="food-meta">${recipe.servings} servings · household recipe</span></span><span class="chev">${ICONS.chevron}</span>
    </button>`).join("")}
    <button class="btn btn-outline mb16" data-go="meals">Plan a meal with this food</button>

    <div class="section-head"><h2>History</h2></div>
    <div class="card" id="food-history"><p class="muted">Loading history…</p></div>`;

  // current() 是一個"我還在這一頁嗎"的檢查：
  // 非同步請求（可用量、歷史）可能在使用者切走後才返回，
  // 只有家庭、路由、storage id 都沒變時才允許寫 DOM。
  const current = () => state.household?.household_id === householdId
    && route.name === "food" && route.params.id === storage.storage_id;
  const base = householdPath(`/food/storage/${storage.storage_id}`);

  // 可用量介面返回 remaining_quantity = 目前數量 - 已被餐點預留的數量。
  // 負數表示"預留得比庫存多"，介面顯示 Shortage。
  apiRequest(`${base}/availability`).then(data => {
    if (!current()) return;
    const remaining = Number(data.remaining_quantity);
    $("#availability").innerHTML = `<div class="row between"><div><h2>Availability</h2><p class="muted mt4">${remaining < 0 ? "More is reserved than you have." : "Ready for your next meal."}</p></div><span class="tag ${remaining <= 0 ? "warn" : "ok"}">${remaining < 0 ? "Short" : "In stock"}</span></div>
      <div class="row between mt12"><span class="muted">Reserved</span><strong>${qtyLabel(data.allocated_quantity, data.unit)}</strong></div>
      <div class="row between mt8"><span class="muted">${remaining < 0 ? "Shortage" : "Unreserved"}</span><strong>${qtyLabel(Math.abs(remaining), data.unit)}</strong></div>`;
  }).catch(error => { if (current()) $("#availability").textContent = error.message; });

  // 歷史記錄是後端的審計日誌：每次新增/修改/消耗/丟棄都會留下一條。
  // 時間用 dateTimeLabel 固定英文格式。
  apiRequest(`${base}/history`).then(history => {
    if (!current()) return;
    $("#food-history").innerHTML = history.length ? `<div class="timeline">${history.map(item =>
      `<div class="timeline-item"><strong>${escapeHtml(item.event_type.toLowerCase())}</strong><p class="tiny">${escapeHtml(item.change_type)}: ${escapeHtml(item.change_value ?? "Cleared")}</p><p class="tiny">${escapeHtml(dateTimeLabel(item.occurred_at))}</p></div>`
    ).join("")}</div>` : '<p class="muted">No history recorded.</p>';
  }).catch(error => { if (current()) $("#food-history").textContent = error.message; });

  // "Mark food destination" 的三個選項：
  //   consumed  → 呼叫 /consume，扣掉輸入的數量；
  //   discarded → 呼叫 /discard，扣掉輸入的數量；
  //   leftover  → 只把 is_leftover 設為 true，不扣數量，所以隱藏數量輸入框。
  const destination = $("#destination-form");
  if (destination) {
    let action = "consumed";
    const quantityField = $("#quantity-field");
    const quantity = $("#destination-quantity");
    screenEl.querySelectorAll("[data-destination]").forEach(button => {
      button.onclick = () => {
        action = button.dataset.destination;
        screenEl.querySelectorAll("[data-destination]").forEach(item => {
          const active = item === button;
          item.classList.toggle("active", active);
          item.setAttribute("aria-checked", String(active));
        });
        const needsQuantity = action !== "leftover";
        quantityField.hidden = !needsQuantity;
        quantity.required = needsQuantity;
      };
    });
    destination.onsubmit = event => {
      event.preventDefault();
      submitForm(destination, async () => {
        if (action === "leftover") {
          await markLeftover(storage, true);
          toast("Marked as leftover.");
        } else {
          await reduceStorage(storage, quantity.value, action);
          toast(action === "discarded" ? "Food discarded." : "Food consumed.");
        }
        if (current()) go("food", { id: storage.storage_id }, false);
      });
    };
  }

  // 編輯表單只提交"真正變化"的欄位：
  // 逐項和原值比較，全部一樣就提示 "No changes to save."，避免空 PATCH。
  const edit = $("#edit-stock");
  if (edit) edit.onsubmit = event => {
    event.preventDefault();
    submitForm(edit, async () => {
      const changes = {};
      if (Number(edit.quantity.value) !== Number(storage.current_quantity)) changes.current_quantity = edit.quantity.value;
      const location = edit.location.value.trim() || null;
      if (location !== storage.storage_location) changes.storage_location = location;
      if (edit.foodState.value !== storage.food_state) changes.food_state = edit.foodState.value;
      if (edit.opened.checked !== storage.is_opened) changes.is_opened = edit.opened.checked;
      if (edit.leftover.checked !== storage.is_leftover) changes.is_leftover = edit.leftover.checked;
      if (!Object.keys(changes).length) { toast("No changes to save."); return; }
      await updateStorage(storage, changes);
      if (current()) go("food", { id: storage.storage_id }, false);
    });
  };
}

import { route, state, ui } from "../data/state.js";
import { availableStorage, itemById, nameOf, storageById, updateStorage, reduceStorage } from "../services/food.js";
import { apiRequest, householdPath } from "../services/api.js";
import { header, topbar, tabbar, foodImage, householdSwitcher, toast, emptyState, loadingPlaceholder, statusTag } from "../ui/components.js";
import { ICONS, emoji, photoImg, photoStyle } from "../ui/assets.js";
import { $, screenElement } from "../ui/dom.js";
import { go } from "../ui/navigation.js";
import { submitForm } from "../ui/forms.js";
import { addedLabel, dateTimeLabel, escapeHtml, qtyLabel, mealLabel } from "../utils/format.js";

export function renderInventory() {
  tabbar("inventory");
  const query = ui.search.trim().toLowerCase();
  const allStock = availableStorage();
  const categories = ["All", ...new Set(allStock.map(storage => itemById(storage.fooditem_id)?.category).filter(Boolean))];
  if (!categories.includes(ui.inventoryFilter)) ui.inventoryFilter = "All";
  const stock = allStock.filter(storage => nameOf(storage).toLowerCase().includes(query)
    && (ui.inventoryFilter === "All" || itemById(storage.fooditem_id)?.category === ui.inventoryFilter));
  screenElement.innerHTML = `${header("Inventory", `<button class="icon-btn green" data-go="add-food" aria-label="Add food">${ICONS.plus}</button>`)}
    <p class="kicker">Know what you have, plan what you eat.</p>
    <div class="search mb16">${ICONS.search}<input id="search" aria-label="Search inventory" value="${escapeHtml(ui.search)}" placeholder="Search your food"></div>
    <div class="chips mb16">${categories.map(category => `<button class="chip ${ui.inventoryFilter === category ? "active" : ""}" data-category="${escapeHtml(category)}" aria-pressed="${ui.inventoryFilter === category}">${escapeHtml(category)}</button>`).join("")}</div>
    ${allStock.length ? `<div class="section-head"><h2>Your food</h2><span class="tiny">${stock.length} records</span></div>
      <div class="food-grid">${stock.map(storage => `<button class="food-card food-tile" data-go="food" data-id="${storage.storage_id}">
        ${foodImage(nameOf(storage))}<span class="food-card-body"><span class="food-name">${escapeHtml(nameOf(storage))}</span><span class="food-meta">${qtyLabel(storage.current_quantity, storage.unit)}</span><span class="row between gap8 food-card-foot">${statusTag(storage)}<span class="tiny">${escapeHtml(storage.storage_location || "No location")}</span></span></span>
      </button>`).join("")}</div>
      ${stock.length ? "" : `${emptyState("No matching food", "Try another search or category, or add a new food record.", "Add a food record", "add-food")}<button class="link mt12" id="clear-search">Clear search and filters</button>`}` : `<div class="empty"><div class="fridge">${ICONS.fridge}</div><h2>Start with your first pantry item</h2><p class="muted mt8 mb20">Keep track of what you have and reduce waste.</p><button class="btn btn-primary" data-go="add-food">＋ Add your first pantry item</button></div>`}`;
  const clearSearch = $("#clear-search");
  if (clearSearch) clearSearch.onclick = () => {
    ui.search = "";
    ui.inventoryFilter = "All";
    go("inventory", {}, false);
  };
  $("#search").oninput = event => {
    ui.search = event.target.value;
    renderInventory();
    screenElement.insertAdjacentHTML("afterbegin", householdSwitcher());
    const search = $("#search");
    search.focus();
    search.setSelectionRange(ui.search.length, ui.search.length);
  };
  screenElement.querySelectorAll("[data-category]").forEach(button => {
    button.onclick = () => {
      ui.inventoryFilter = button.dataset.category;
      go("inventory", {}, false);
    };
  });
}

export function renderFood() {
  tabbar("inventory");
  const storage = storageById(route.params.id);
  if (!storage) return go("inventory", {}, false);
  const householdId = state.household.household_id;
  const editable = storage.status === "AVAILABLE";
  screenElement.innerHTML = `${topbar(escapeHtml(nameOf(storage)))}
    <section class="food-hero"><div class="visual" style="${photoStyle(nameOf(storage))}">${photoImg(nameOf(storage))}<span class="big-emoji" aria-hidden="true">${emoji(nameOf(storage))}</span><span class="hero-tag">${statusTag(storage)}</span></div>
      <div class="hero-copy"><h2>${escapeHtml(nameOf(storage))}</h2><div class="qty-block"><strong class="amount">${qtyLabel(storage.current_quantity, storage.unit)}</strong><span class="pill">${mealLabel(storage.food_state)}</span></div><div class="hero-meta">${ICONS.clock}<span>${escapeHtml(addedLabel(storage.created_at))}</span><span>${escapeHtml(storage.storage_location || "No location")}</span></div><p class="tiny mt8">${mealLabel(storage.status)}</p></div>
    </section>
    <div class="card mt16 mb16" id="availability">${loadingPlaceholder("Loading availability…")}</div>
    ${editable && !storage.is_leftover ? '<form id="mark-leftover" class="card mb16"><p class="muted">Keep the remaining quantity and mark this food as leftover.</p><p class="error mt12" role="alert" hidden></p><button class="btn btn-soft mt12" type="submit">Mark as leftover</button></form>' : ""}
    ${editable ? `<form id="edit-stock" class="card mb16"><h2 class="mb16">Update food</h2>
      <div class="field"><label for="current-quantity">Current quantity (${escapeHtml(storage.unit)})</label><input id="current-quantity" name="quantity" type="number" min="0" step="0.01" required value="${escapeHtml(storage.current_quantity)}"></div>
      <div class="field"><label for="location">Storage location</label><input id="location" name="location" maxlength="100" value="${escapeHtml(storage.storage_location || "")}" placeholder="Leave empty to clear"></div>
      <div class="field"><label for="food-state">Food state</label><select id="food-state" name="foodState"><option value="RAW" ${storage.food_state === "RAW" ? "selected" : ""}>Raw</option><option value="COOKED" ${storage.food_state === "COOKED" ? "selected" : ""}>Cooked</option></select></div>
      <label class="check-row"><input name="opened" type="checkbox" ${storage.is_opened ? "checked" : ""}> Opened</label>
      <label class="check-row"><input name="leftover" type="checkbox" ${storage.is_leftover ? "checked" : ""}> Leftover</label>
      <p class="error mt12" role="alert" hidden></p><button class="btn btn-primary mt16" type="submit">Save changes</button></form>
      <form id="reduce-stock" class="card mb16"><h2 class="mb16">Record food used</h2>
        <div class="field"><label for="reduction">Quantity (${escapeHtml(storage.unit)})</label><input id="reduction" name="quantity" type="number" min="0.01" step="0.01" max="${escapeHtml(storage.current_quantity)}" required></div>
        <div class="field"><label for="stock-action">Action</label><select id="stock-action" name="action"><option value="consume">Consumed</option><option value="discard">Discarded</option></select></div>
        <p class="muted">Enter the amount used. Remaining food stays available.</p>
        <p class="error mt12" role="alert" hidden></p><button class="btn btn-outline mt16" type="submit">Record quantity</button>
      </form>` : '<p class="muted mt16 mb16">This food record is closed. Its history remains available.</p>'}
    <h2 class="mb8">History</h2><div class="card timeline" id="food-history">${loadingPlaceholder("Loading history…")}</div>`;
  const current = () => state.household?.household_id === householdId && route.name === "food" && route.params.id === storage.storage_id;
  const base = householdPath(`/food/storage/${storage.storage_id}`);
  apiRequest(`${base}/availability`).then(data => {
    if (!current()) return;
    const shortage = Number(data.remaining_quantity) < 0;
    $("#availability").innerHTML = `<div class="row between"><span>Reserved</span><strong>${qtyLabel(data.allocated_quantity, data.unit)}</strong></div><div class="row between mt8"><span>${shortage ? "Shortage" : "Unreserved"}</span><strong>${qtyLabel(shortage ? -Number(data.remaining_quantity) : data.remaining_quantity, data.unit)}</strong></div>`;
  }).catch(error => { if (current()) $("#availability").textContent = error.message; });
  apiRequest(`${base}/history`).then(history => {
    if (!current()) return;
    $("#food-history").innerHTML = history.map(item => `<div class="timeline-item"><div><strong>${escapeHtml(item.event_type)}</strong><p class="tiny">${escapeHtml(item.change_type)}: ${escapeHtml(item.change_value ?? "Cleared")}</p><p class="tiny">${escapeHtml(dateTimeLabel(item.occurred_at))}</p></div></div>`).join("") || '<p class="muted">No history recorded.</p>';
  }).catch(error => { if (current()) $("#food-history").textContent = error.message; });
  const leftover = $("#mark-leftover");
  if (leftover) leftover.onsubmit = event => {
    event.preventDefault();
    submitForm(leftover, async () => {
      await updateStorage(storage, { is_leftover: true });
      if (current()) {
        toast("Marked as leftover.");
        go("food", { id: storage.storage_id }, false);
      }
    });
  };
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
  const reduction = $("#reduce-stock");
  if (reduction) reduction.onsubmit = event => {
    event.preventDefault();
    submitForm(reduction, async () => {
      await reduceStorage(storage, reduction.quantity.value, reduction.action.value);
      if (current()) go("food", { id: storage.storage_id }, false);
    });
  };
}

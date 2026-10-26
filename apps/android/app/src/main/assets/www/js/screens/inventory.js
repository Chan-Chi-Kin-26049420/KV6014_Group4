import { route, state, ui } from "../data/state.js";
import { availableStorage, nameOf, storageById, updateStorage, reduceStorage } from "../services/food.js";
import { apiRequest, householdPath } from "../services/api.js";
import { header, topbar, tabbar, foodRow, householdSwitcher, toast } from "../ui/components.js";
import { ICONS } from "../ui/assets.js";
import { $, screenEl } from "../ui/dom.js";
import { go } from "../ui/navigation.js";
import { submitForm } from "../ui/forms.js";
import { escapeHtml, qtyLabel } from "../utils/format.js";

export function renderPantry() {
  tabbar("pantry");
  const query = ui.search.trim().toLowerCase();
  const stock = availableStorage().filter(item => nameOf(item).toLowerCase().includes(query));
  screenEl.innerHTML = `${header("Inventory", `<button class="icon-btn green" data-go="add-food" aria-label="Add food">${ICONS.plus}</button>`)}
    <div class="search mb16">${ICONS.search}<input id="search" aria-label="Search inventory" value="${escapeHtml(ui.search)}" placeholder="Search food"></div>
    <div class="card">${stock.map(foodRow).join("") || '<p class="muted">No matching food. Add a food record to get started.</p>'}</div>`;
  $("#search").oninput = event => {
    ui.search = event.target.value;
    renderPantry();
    screenEl.insertAdjacentHTML("afterbegin", householdSwitcher());
    const search = $("#search");
    search.focus();
    search.setSelectionRange(ui.search.length, ui.search.length);
  };
}

export function renderFood() {
  tabbar("pantry");
  const storage = storageById(route.params.id);
  if (!storage) return go("pantry", {}, false);
  const householdId = state.household.household_id;
  const editable = storage.status === "AVAILABLE";
  screenEl.innerHTML = `${topbar(escapeHtml(nameOf(storage)))}
    <section class="banner compact"><h3>${qtyLabel(storage.current_quantity, storage.unit)}</h3><p class="banner-note">${escapeHtml(storage.status)} · ${escapeHtml(storage.food_state)}</p></section>
    <div class="card mt16 mb16" id="availability"><p class="muted">Loading availability…</p></div>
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
    <h2 class="mb8">History</h2><div class="card" id="food-history"><p class="muted">Loading history…</p></div>`;
  const current = () => state.household?.household_id === householdId && route.name === "food" && route.params.id === storage.storage_id;
  const base = householdPath(`/food/storage/${storage.storage_id}`);
  apiRequest(`${base}/availability`).then(data => {
    if (!current()) return;
    const shortage = Number(data.remaining_quantity) < 0;
    $("#availability").innerHTML = `<div class="row between"><span>Reserved</span><strong>${qtyLabel(data.allocated_quantity, data.unit)}</strong></div><div class="row between mt8"><span>${shortage ? "Shortage" : "Unreserved"}</span><strong>${qtyLabel(shortage ? -Number(data.remaining_quantity) : data.remaining_quantity, data.unit)}</strong></div>`;
  }).catch(error => { if (current()) $("#availability").textContent = error.message; });
  apiRequest(`${base}/history`).then(history => {
    if (!current()) return;
    $("#food-history").innerHTML = history.map(item => `<div class="activity"><div><strong>${escapeHtml(item.event_type)}</strong><p class="tiny">${escapeHtml(item.change_type)}: ${escapeHtml(item.change_value ?? "Cleared")}</p><p class="tiny">${escapeHtml(new Date(item.occurred_at).toLocaleString())}</p></div></div>`).join("") || '<p class="muted">No history recorded.</p>';
  }).catch(error => { if (current()) $("#food-history").textContent = error.message; });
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

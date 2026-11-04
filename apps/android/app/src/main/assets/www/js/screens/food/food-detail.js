import { STOCK_ACTIONS } from "../../data/options.js";
import { route } from "../../data/state.js";
import { getStorage, getStorageAvailability, getStorageHistory, reduceStorage, updateStorage } from "../../services/food.js";
import { ICONS, emoji, photoImg, photoStyle } from "../../ui/assets.js";
import { statusTag, tabbar, toast, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField, selectField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { loadScreen, paint, reloadScreen } from "../../ui/screen.js";
import { addedLabel, dateTimeLabel, enumLabel, escapeHtml, qtyLabel } from "../../utils/format.js";
import { readStorageFields, storageFields } from "./storage-fields.js";

export function renderFood() {

  tabbar("inventory");

  const storageId = route.params.id;

  loadScreen({ frame: topbar("Food"), label: "Loading food…" }, async () => {

    const storage = await getStorage(storageId);

    // Only available stock has reservations to show
    const [availability, history] = await Promise.all([
      storage.status === "AVAILABLE" ? getStorageAvailability(storageId) : null,
      getStorageHistory(storageId)
    ]);

    return { storage, availability, history };

  }, showFood);

}

function showFood({ storage, availability, history }, isCurrent) {

  const editable = storage.status === "AVAILABLE";

  paint(`
    ${topbar(escapeHtml(storage.name))}
    ${foodHero(storage)}
    ${availability ? availabilityCard(availability) : ""}
    ${editable ? editForms(storage) : '<p class="muted mt16 mb16">This food record is closed. Its history remains available.</p>'}
    <h2 class="mb8">History</h2>
    <div class="card timeline">${historyItems(history)}</div>`);

  if (editable) {
    bindEditForms(storage, isCurrent);
  }

}

function foodHero(storage) {

  return `
    <section class="food-hero">
      <div class="visual" style="${photoStyle(storage.name)}">${photoImg(storage.name)}<span class="big-emoji" aria-hidden="true">${emoji(storage.name)}</span><span class="hero-tag">${statusTag(storage)}</span></div>
      <div class="hero-copy">
        <h2>${escapeHtml(storage.name)}</h2>
        <div class="qty-block"><strong class="amount">${qtyLabel(storage.current_quantity, storage.unit)}</strong><span class="pill">${enumLabel(storage.food_state)}</span></div>
        <div class="hero-meta">${ICONS.clock}<span>${escapeHtml(addedLabel(storage.created_at))}</span><span>${escapeHtml(storage.storage_location || "No location")}</span></div>
        <p class="tiny mt8">${enumLabel(storage.status)}</p>
      </div>
    </section>`;

}

// Negative remaining quantity means meals reserve more than is in stock
function availabilityCard(availability) {

  const shortage = Number(availability.remaining_quantity) < 0;
  const remaining = shortage ? -Number(availability.remaining_quantity) : availability.remaining_quantity;

  return `
    <div class="card mt16 mb16" id="availability">
      <div class="row between"><span>Reserved</span><strong>${qtyLabel(availability.allocated_quantity, availability.unit)}</strong></div>
      <div class="row between mt8"><span>${shortage ? "Shortage" : "Unreserved"}</span><strong>${qtyLabel(remaining, availability.unit)}</strong></div>
    </div>`;

}

function historyItems(history) {

  return history.map(item => `
    <div class="timeline-item">
      <div>
        <strong>${escapeHtml(item.event_type)}</strong>
        <p class="tiny">${escapeHtml(item.change_type)}: ${escapeHtml(item.change_value ?? "Cleared")}</p>
        <p class="tiny">${escapeHtml(dateTimeLabel(item.occurred_at))}</p>
      </div>
    </div>`).join("") || '<p class="muted">No history recorded.</p>';

}

function editForms(storage) {

  const unit = storage.unit;

  return `
    ${storage.is_leftover ? "" : `
      <form id="mark-leftover" class="card mb16">
        <p class="muted">Keep the remaining quantity and mark this food as leftover.</p>
        ${formError()}
        <button class="btn btn-soft mt12" type="submit">Mark as leftover</button>
      </form>`}

    <form id="edit-stock" class="card mb16">
      <h2 class="mb16">Update food</h2>
      ${inputField(`Current quantity (${unit})`, { id: "current-quantity", name: "quantity", type: "number", value: storage.current_quantity, required: true, attributes: 'min="0" step="0.01"' })}
      ${storageFields(storage, { locations: [storage.storage_location], locationPlaceholder: "Leave empty to clear" })}
      ${formError()}
      <button class="btn btn-primary mt16" type="submit">Save changes</button>
    </form>

    <form id="reduce-stock" class="card mb16">
      <h2 class="mb16">Record food used</h2>
      ${inputField(`Quantity (${unit})`, { id: "reduction", name: "quantity", type: "number", required: true, attributes: `min="0.01" step="0.01" max="${escapeHtml(storage.current_quantity)}"` })}
      ${selectField("Action", { id: "stock-action", name: "action", options: STOCK_ACTIONS })}
      <p class="muted">Enter the amount used. Remaining food stays available.</p>
      ${formError()}
      <button class="btn btn-outline mt16" type="submit">Record quantity</button>
    </form>`;

}

function bindEditForms(storage, isCurrent) {


  const leftover = $("#mark-leftover");

  if (leftover) {
    leftover.onsubmit = event => {

      event.preventDefault();

      submitForm(leftover, async () => {
        await updateStorage(storage.storage_id, { is_leftover: true });
        if (isCurrent()) {
          toast("Marked as leftover.");
        }
        reloadScreen(isCurrent);
      });

    };
  }

  const edit = $("#edit-stock");
  edit.onsubmit = event => {

    event.preventDefault();

    submitForm(edit, async () => {

      // Send only the fields the user changed
      const changes = {};

      if (Number(edit.quantity.value) !== Number(storage.current_quantity)) {
        changes.current_quantity = edit.quantity.value;
      }

      for (const [key, value] of Object.entries(readStorageFields(edit))) {
        if (value !== storage[key]) {
          changes[key] = value;
        }
      }

      if (!Object.keys(changes).length) {
        toast("No changes to save.");
        return;
      }

      await updateStorage(storage.storage_id, changes);
      reloadScreen(isCurrent);

    });

  };

  const reduction = $("#reduce-stock");
  reduction.onsubmit = event => {

    event.preventDefault();

    submitForm(reduction, async () => {
      await reduceStorage(storage.storage_id, reduction.quantity.value, reduction.action.value);
      reloadScreen(isCurrent);
    });

  };

}

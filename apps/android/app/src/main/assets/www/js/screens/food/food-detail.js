import { route } from "../../data/state.js";
import { getStorage, getStorageAvailability, getStorageHistory } from "../../services/food.js";
import { emoji, tintStyle } from "../../ui/assets.js";
import { statusTags, tabbar, topbar } from "../../ui/components.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { addedLabel, dateTimeLabel, enumLabel, escapeHtml, qtyLabel } from "../../utils/format.js";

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

function showFood({ storage, availability, history }) {

  const editable = storage.status === "AVAILABLE";

  paint(`
    ${topbar(escapeHtml(storage.name))}
    ${foodHero(storage)}
    ${availability ? availabilityCard(availability) : ""}
    ${editable ? `
      <div class="food-actions">
        <button class="btn btn-primary" data-go="use-food" data-id="${storage.storage_id}">Record used</button>
        <button class="btn btn-soft" data-go="edit-food" data-id="${storage.storage_id}">Edit</button>
      </div>` : '<p class="muted mt16 mb16">This food is used up or discarded. Its history stays below.</p>'}
    <h2 class="mb8">History</h2>
    <div class="card timeline">${historyItems(history)}</div>`);


}

function foodHero(storage) {

  return `
    <section class="food-hero">
      <div class="visual" style="${tintStyle(storage.name)}"><span class="big-emoji" aria-hidden="true">${emoji(storage.name)}</span><span class="hero-tag">${statusTags(storage)}</span></div>
      <div class="hero-copy">
        <h2>${escapeHtml(storage.name)}</h2>
        <div class="qty-block"><strong class="amount">${qtyLabel(storage.current_quantity, storage.unit)}</strong><span class="pill">${enumLabel(storage.food_state)}</span></div>
        <dl class="facts">
          <div><dt>Added</dt><dd>${escapeHtml(addedLabel(storage.created_at).replace(/^Added /, ""))}</dd></div>
          <div><dt>Location</dt><dd>${escapeHtml(storage.storage_location || "Not set")}</dd></div>
          <div><dt>Status</dt><dd>${storage.status === "AVAILABLE" ? "Available" : storage.status === "CONSUMED" ? "Used up" : "Discarded"}</dd></div>
        </dl>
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

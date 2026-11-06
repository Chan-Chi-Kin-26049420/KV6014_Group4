import { STOCK_ACTIONS } from "../../data/options.js";
import { route } from "../../data/state.js";
import { getStorage, getStorageAvailability, reduceStorage } from "../../services/food.js";
import { hideTabbar, toast, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError, inputField, selectField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, qtyLabel } from "../../utils/format.js";
import { leaveFood } from "./short-food.js";

// Record food used or thrown away, showing what will be left
export function renderUseFood() {

  hideTabbar();

  const storageId = route.params.id;

  loadScreen({ frame: topbar("Record used"), label: "Loading food…" }, async () => {

    const [storage, availability] = await Promise.all([getStorage(storageId), getStorageAvailability(storageId)]);
    return { storage, availability };

  }, ({ storage, availability }, isCurrent) => {

    paint(`
      ${topbar(`Use ${escapeHtml(storage.name)}`)}
      <form id="reduce-stock" class="card">
        <div class="stock-line"><span>At home now</span><strong>${qtyLabel(storage.current_quantity, storage.unit)}</strong></div>
        ${inputField(`Amount (${storage.unit})`, { id: "reduction", name: "quantity", type: "number", required: true, attributes: `min="0.01" step="0.01" max="${escapeHtml(storage.current_quantity)}"` })}
        ${selectField("What happened", { id: "stock-action", name: "action", value: "CONSUMED", options: STOCK_ACTIONS })}
        <p class="stock-after" id="stock-after" aria-live="polite"></p>
        ${formError()}
        <button class="btn btn-primary mt16" type="submit">Save</button>
      </form>`);

    bindUseFood(storage, availability, isCurrent);

  });

}

// Show what is left, and warn when planned meals will be short
function stockAfter(storage, availability, amount) {

  const left = Number(storage.current_quantity) - amount;
  const reserved = Number(availability.allocated_quantity);

  if (left < 0) {
    return { text: `Only ${qtyLabel(storage.current_quantity, storage.unit)} is at home.`, short: true };
  }

  if (left < reserved) {
    return { text: `Leaves ${qtyLabel(left, storage.unit)}. Meals need ${qtyLabel(reserved, storage.unit)}, so ${qtyLabel(reserved - left, storage.unit)} will need buying.`, short: true };
  }

  return { text: `Leaves ${qtyLabel(left, storage.unit)}.`, short: false };

}

function bindUseFood(storage, availability, isCurrent) {

  const form = $("#reduce-stock");
  const after = $("#stock-after");

  form.quantity.oninput = () => {
    const amount = Number(form.quantity.value) || 0;
    const result = stockAfter(storage, availability, amount);
    after.textContent = amount ? result.text : "";
    after.classList.toggle("short", result.short);
  };

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const saved = await reduceStorage(storage.storage_id, form.quantity.value, form.action.value);

      if (isCurrent()) {
        toast("Saved.");
        leaveFood(saved);
      }

    });

  };

}

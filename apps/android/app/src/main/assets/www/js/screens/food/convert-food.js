import { route } from "../../data/state.js";
import { convertFood, freeQuantity, getFoodItems, getFoodStock } from "../../services/food.js";
import { unitOptions } from "../../data/options.js";
import { foodImage, hideTabbar, mutedCard, sectionHead, toast, topbar } from "../../ui/components.js";
import { $, screenElement } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { go } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, plural, qtyLabel } from "../../utils/format.js";
import { bindStorageFields, readStorageFields, storageFields } from "./storage-fields.js";

export function renderConvertFood() {

  hideTabbar();

  const startId = route.params.id;

  loadScreen({ frame: topbar("Make something"), label: "Loading your food…" }, async () => {

    const [stock, items] = await Promise.all([getFoodStock(), getFoodItems()]);
    const free = stock.available.filter(storage => freeQuantity(storage) > 0)
      .sort((first, second) => (second.storage_id === startId) - (first.storage_id === startId) || first.name.localeCompare(second.name));

    return { free, items };

  }, ({ free, items }, isCurrent) => {

    paint(`
      ${topbar("Make something")}
      <p class="muted mb16">Say how much of each food went in. Only food that is not reserved for a meal can be used.</p>
      ${free.length ? `
        <form id="convert-form">
          ${sectionHead("Food used")}
          <div class="portion-list mb16">${free.map(storage => sourceRow(storage, storage.storage_id === startId)).join("")}</div>

          ${sectionHead("What you made")}
          <section class="card mb16">
            ${inputField("Name", { id: "made-name", name: "madeName", required: true, options: [...new Set(items.map(item => item.name))], attributes: 'maxlength="100" placeholder="e.g. Chicken curry"' })}
            <div class="field-row">
              ${inputField("Quantity", { id: "made-quantity", name: "quantity", type: "number", required: true, attributes: 'min="0.01" step="0.01"' })}
              ${inputField("Unit", { id: "made-unit", name: "unit", required: true, options: unitOptions(["portion", ...items.map(item => item.default_unit)]), attributes: 'maxlength="20" placeholder="e.g. portion"' })}
            </div>
            ${storageFields({ food_state: "COOKED", storage_location: "Refrigerator" }, { locations: free.map(storage => storage.storage_location) })}
          </section>

          ${formError("mb12")}
          <button class="btn btn-primary" type="submit">Add to my kitchen</button>
        </form>` : mutedCard("There is no free food at home to make something from.")}`);

    if (free.length) {
      bindConvertForm(isCurrent);
    }

  });

}

function sourceRow(storage, chosen) {

  const id = storage.storage_id;
  const free = freeQuantity(storage);

  return `
    <div class="portion">
      <div class="portion-food">
        ${foodImage(storage.name)}
        <div class="portion-head"><strong>${escapeHtml(storage.name)}</strong><span>${escapeHtml(qtyLabel(free, storage.unit))} free</span></div>
      </div>
      <label class="sr-only" for="use-${id}">Amount of ${escapeHtml(storage.name)} used</label>
      <input id="use-${id}" class="portion-input" type="number" min="0" step="0.01" value="${chosen ? escapeHtml(String(free)) : ""}" placeholder="Not used (${escapeHtml(storage.unit)})" data-source="${id}" data-free="${free}" data-unit="${escapeHtml(storage.unit)}" data-name="${escapeHtml(storage.name)}">
    </div>`;

}

function bindConvertForm(isCurrent) {

  const form = $("#convert-form");
  bindStorageFields(form);

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const inputs = Array.from(screenElement.querySelectorAll("[data-source]"))
        .filter(input => Number(input.value) > 0);

      if (!inputs.length) {
        throw new Error("Enter how much of at least one food went in.");
      }

      const tooMuch = inputs.find(input => Number(input.value) > Number(input.dataset.free));

      if (tooMuch) {
        throw new Error(`Only ${tooMuch.dataset.free} ${tooMuch.dataset.unit} ${tooMuch.dataset.name} is free; the rest is reserved for meals.`);
      }

      const sources = inputs.map(input => ({ storage_id: input.dataset.source, quantity: input.value }));

      const name = form.madeName.value.trim();
      const details = readStorageFields(form);
      const made = await convertFood({
        sources,
        name,
        quantity: form.quantity.value,
        unit: form.unit.value.trim(),
        ...details
      });

      if (isCurrent()) {
        toast(`${name} added, made from ${plural(sources.length, "food")}.`);
        go("food", { id: made.storage.storage_id }, false);
      }

    });

  };

}

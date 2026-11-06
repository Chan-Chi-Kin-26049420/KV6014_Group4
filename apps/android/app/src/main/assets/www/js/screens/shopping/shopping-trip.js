import { route } from "../../data/state.js";
import { getShoppingPlan, recordShoppingTrip, scanShoppingReceipt } from "../../services/shopping.js";
import { isTextRecognitionAvailable, readPhotoText } from "../../services/text-recognition.js";
import { ICONS } from "../../ui/assets.js";
import { foodImage, hideTabbar, sectionHead, toast, topbar } from "../../ui/components.js";
import { $, screenElement } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { go } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, plural, qtyLabel } from "../../utils/format.js";
import { photoDataUrl } from "../../utils/images.js";
import { receiptText } from "../../utils/receipt-text.js";

// Record a shopping trip: how much of each planned item was bought, and anything else bought
export function renderShoppingTrip() {

  hideTabbar();

  loadScreen({ frame: topbar("What did you buy?"), label: "Loading plan…" }, () => getShoppingPlan(route.params.id), (plan, isCurrent) => {

    if (plan.status !== "OPEN") {
      go("shopping-plan", { id: plan.plan_id }, false);
      return;
    }

    // Planned amounts are filled in; the member changes what was different
    const trip = {
      plan,
      items: plan.items.map(item => ({ item, quantity: String(Number(item.planned_quantity)), unit: item.unit, fromReceipt: false })),
      extras: [],
      receipt: ""
    };

    showTrip(trip, isCurrent);

  });

}

function showTrip(trip, isCurrent) {

  paint(`
    ${topbar("What did you buy?")}
    <p class="muted mb16">${escapeHtml(trip.plan.name)}: change any amount that was different, and set 0 for anything you did not buy.</p>

    ${isTextRecognitionAvailable() ? `
      <section class="card receipt-card mb16">
        <button class="btn btn-soft" type="button" id="receipt-button">${ICONS.camera} Read the receipt</button>
        <input type="file" id="receipt-photo" accept="image/*" hidden>
        <p class="tiny mt8">The photo stays on your phone. Only the item lines are sent to AI Helper to match them to your plan.</p>
        ${trip.receipt ? `<p class="receipt-status mt8" role="status">${escapeHtml(trip.receipt)}</p>` : ""}
        ${formError("mt8", "receipt-error")}
      </section>` : ""}

    <form id="trip-form">
      ${sectionHead("On the plan")}
      <div class="food-list mb16">${trip.items.map(plannedRow).join("")}</div>

      ${sectionHead("Also bought")}
      <div class="food-list mb8" id="extras">${trip.extras.map(extraRow).join("") || '<p class="muted shopping-empty">Anything you bought that was not on the plan.</p>'}</div>
      <button class="btn btn-text mb16" type="button" id="add-extra">${ICONS.plus} Add something else</button>

      ${formError()}
      <button class="btn btn-primary mt8" type="submit">Add to my kitchen</button>
    </form>`);

  bindTrip(trip, isCurrent);

}

function plannedRow({ item, quantity, unit, fromReceipt }, index) {

  return `
    <div class="food-row trip-row ${Number(quantity) === 0 ? "not-bought" : ""}" data-index="${index}">
      ${foodImage(item.name)}
      <div class="food-row-body">
        <span class="food-name">${escapeHtml(item.name)}</span>
        <span class="tiny">Planned ${qtyLabel(item.planned_quantity, item.unit)}${fromReceipt ? ", read from the receipt" : ""}</span>
        <div class="field-row mt8">
          ${amountInput(`bought-${index}`, "Bought", quantity, 0)}
          ${unitInput(`bought-unit-${index}`, unit)}
        </div>
        <button class="link mt4" type="button" data-not-bought>Did not buy</button>
      </div>
    </div>`;

}

function extraRow({ name, quantity, unit }, index) {

  return `
    <div class="trip-extra" data-extra="${index}">
      <div class="field">
        <label for="extra-name-${index}">Food name</label>
        <input id="extra-name-${index}" data-field="name" value="${escapeHtml(name)}" maxlength="100" required>
      </div>
      <div class="field-row">
        ${amountInput(`extra-quantity-${index}`, "Quantity", quantity, 0.01)}
        ${unitInput(`extra-unit-${index}`, unit)}
      </div>
      <button class="link danger" type="button" data-remove-extra>Remove</button>
    </div>`;

}

function amountInput(id, label, value, min) {

  return `
    <div class="field">
      <label for="${id}">${label}</label>
      <input id="${id}" data-field="quantity" type="number" value="${escapeHtml(value)}" min="${min}" step="0.01" required>
    </div>`;

}

function unitInput(id, value) {

  return `
    <div class="field">
      <label for="${id}">Unit</label>
      <input id="${id}" data-field="unit" value="${escapeHtml(value)}" maxlength="20" required>
    </div>`;

}

// Typed values are kept before the screen is drawn again
function readTrip(trip) {

  screenElement.querySelectorAll(".trip-row").forEach(row => {
    const entry = trip.items[Number(row.dataset.index)];
    entry.quantity = row.querySelector('[data-field="quantity"]').value;
    entry.unit = row.querySelector('[data-field="unit"]').value;
  });

  screenElement.querySelectorAll(".trip-extra").forEach(row => {
    const extra = trip.extras[Number(row.dataset.extra)];
    extra.name = row.querySelector('[data-field="name"]').value;
    extra.quantity = row.querySelector('[data-field="quantity"]').value;
    extra.unit = row.querySelector('[data-field="unit"]').value;
  });

}

function bindTrip(trip, isCurrent) {

  const form = $("#trip-form");

  screenElement.querySelectorAll("[data-not-bought]").forEach(button => {
    button.onclick = () => {
      const row = button.closest(".trip-row");
      row.querySelector('[data-field="quantity"]').value = "0";
      row.classList.add("not-bought");
    };
  });

  screenElement.querySelectorAll('.trip-row [data-field="quantity"]').forEach(input => {
    input.oninput = () => input.closest(".trip-row").classList.toggle("not-bought", Number(input.value) === 0);
  });

  $("#add-extra").onclick = () => {
    readTrip(trip);
    trip.extras.push({ name: "", quantity: "", unit: "" });
    showTrip(trip, isCurrent);
    screenElement.querySelector(`#extra-name-${trip.extras.length - 1}`)?.focus();
  };

  screenElement.querySelectorAll("[data-remove-extra]").forEach(button => {
    button.onclick = () => {
      readTrip(trip);
      trip.extras.splice(Number(button.closest(".trip-extra").dataset.extra), 1);
      showTrip(trip, isCurrent);
    };
  });

  bindReceipt(trip, isCurrent);

  form.onsubmit = event => {

    event.preventDefault();
    readTrip(trip);

    submitForm(form, async () => {

      const result = await recordShoppingTrip(trip.plan.plan_id, {
        items: trip.items.map(entry => ({ shopping_item_id: entry.item.shopping_item_id, quantity: entry.quantity, unit: entry.unit.trim() })),
        extras: trip.extras.map(extra => ({ name: extra.name.trim(), quantity: extra.quantity, unit: extra.unit.trim() }))
      });

      if (isCurrent()) {
        toast(result.added_count ? `Added ${plural(result.added_count, "food")} to your kitchen.` : "Trip recorded. Nothing was added to your kitchen.");
        go("shopping-plan", { id: trip.plan.plan_id }, false);
      }

    });

  };

}

function bindReceipt(trip, isCurrent) {

  const button = $("#receipt-button");
  const input = $("#receipt-photo");

  // Reading receipts needs the Android app
  if (!button) {
    return;
  }

  button.onclick = () => input.click();

  input.onchange = () => {

    const file = input.files?.[0];
    input.value = "";

    if (!file) {
      return;
    }

    readTrip(trip);

    submitForm(button, async () => {

      button.textContent = "Reading the receipt…";

      // The phone reads the photo; only the item lines are sent
      const text = receiptText(await readPhotoText(await photoDataUrl(file)));

      if (!text) {
        throw new Error("No items could be read from this photo. Take it in good light with the whole receipt flat and in view, or enter what you bought.");
      }

      const { matches, extras } = await scanShoppingReceipt(trip.plan.plan_id, text);

      if (isCurrent()) {
        fillFromReceipt(trip, matches, extras);
        showTrip(trip, isCurrent);
      }

    }, $("#receipt-error")).finally(() => {
      if (button.isConnected) {
        button.innerHTML = `${ICONS.camera} Read the receipt`;
      }
    });

  };

}

// Planned items not on the receipt are set to 0, so the member checks them before saving
function fillFromReceipt(trip, matches, extras) {

  const found = new Map(matches.map(match => [match.shopping_item_id, match]));

  for (const entry of trip.items) {
    const match = found.get(entry.item.shopping_item_id);
    entry.quantity = match ? String(Number(match.quantity)) : "0";
    entry.unit = match ? match.unit : entry.unit;
    entry.fromReceipt = Boolean(match);
  }

  const listed = new Set(trip.extras.map(extra => extra.name.trim().toLowerCase()));

  for (const extra of extras) {
    if (!listed.has(extra.name.toLowerCase())) {
      trip.extras.push({ name: extra.name, quantity: String(Number(extra.quantity)), unit: extra.unit });
      listed.add(extra.name.toLowerCase());
    }
  }

  const missing = trip.items.length - found.size;

  trip.receipt = `Found ${plural(found.size, "planned item")} and ${plural(extras.length, "other food")} on the receipt.`
    + (missing ? ` ${plural(missing, "item")} not on it ${missing === 1 ? "is" : "are"} set to 0; change ${missing === 1 ? "it" : "them"} if you did buy ${missing === 1 ? "it" : "them"}.` : "")
    + " Check the amounts, then add them to your kitchen.";

}

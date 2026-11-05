import { route } from "../../data/state.js";
import { getFoodStock } from "../../services/food.js";
import { getMeal, getMealAllocations, updateMealAllocations } from "../../services/meals.js";
import { foodImage, hideTabbar, mutedCard, toast, topbar } from "../../ui/components.js";
import { $, screenElement } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { mealWhenLabel } from "../../ui/labels.js";
import { goBack } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, plural, qtyLabel } from "../../utils/format.js";
import { affectedText } from "./meal-changes.js";

// The meal's reserved food as one list to edit: every food at home with the amount set aside for this meal,
// where a new amount reserves, changes or (at zero) removes it, all saved together
export function renderReserveFood() {

  hideTabbar();

  const mealId = route.params.id;

  loadScreen({ frame: topbar("Reserved food"), label: "Loading food…" }, async () => {

    const [meal, stock, allocations] = await Promise.all([getMeal(mealId), getFoodStock(), getMealAllocations(mealId)]);
    return { meal, rows: reserveRows(stock.available, allocations) };

  }, ({ meal, rows }, isCurrent) => {

    paint(`
      ${topbar("Reserved food")}
      <p class="muted mb16">For ${escapeHtml(meal.description)}, ${escapeHtml(mealWhenLabel(meal.meal_date, meal.meal_type).toLowerCase())}. Set an amount to reserve, change it, or clear it to free the food.</p>
      ${rows.length ? `
        <form id="reserve-form">
          <div class="portion-list">${rows.map(portionRow).join("")}</div>
          ${formError()}
          <button class="btn btn-primary mt16" type="submit">Save reserved food</button>
        </form>` : mutedCard("There is no food at home to reserve.")}`);

    if (rows.length) {
      bindReserveForm(meal, rows, isCurrent);
    }

  });

}

// One row per food record, reserved ones first; reserved food that is no longer at home can still be freed
function reserveRows(stock, allocations) {

  const reserved = new Map();

  for (const allocation of allocations) {
    reserved.set(allocation.storage_id, (reserved.get(allocation.storage_id) || 0) + Number(allocation.allocated_quantity));
  }

  const rows = stock.map(storage => ({ storage, reserved: reserved.get(storage.storage_id) || 0 }));

  for (const [storageId, amount] of reserved) {
    if (!stock.some(storage => storage.storage_id === storageId)) {
      rows.push({ storage: { storage_id: storageId, name: "Food no longer at home", unit: "", current_quantity: 0, allocated_quantity: amount }, reserved: amount, gone: true });
    }
  }

  return rows.sort((first, second) => (second.reserved > 0) - (first.reserved > 0));

}

// Free for this meal: what nobody has reserved plus what this meal already holds
function reservableQuantity(row) {

  return row.gone ? row.reserved : Math.max(Number(row.storage.current_quantity) - Number(row.storage.allocated_quantity), 0) + row.reserved;

}

function afterText(row, amount) {

  if (row.gone) {
    return amount > row.reserved ? "Only less can be reserved now" : "Clear it to free the reservation";
  }

  const free = reservableQuantity(row) - amount;

  return free < 0 ? `Only ${qtyLabel(reservableQuantity(row), row.storage.unit)} can be reserved` : `${qtyLabel(free, row.storage.unit)} free after this`;

}

function portionRow(row) {

  const { storage } = row;
  const id = storage.storage_id;

  return `
    <div class="portion ${row.reserved ? "reserved" : ""}">
      <div class="portion-food">
        ${foodImage(storage.name)}
        <div class="portion-head"><strong>${escapeHtml(storage.name)}</strong><span>${row.gone ? "" : `${escapeHtml(qtyLabel(storage.current_quantity, storage.unit))} at home`}${row.reserved ? `<br>${escapeHtml(qtyLabel(row.reserved, storage.unit))} reserved here` : ""}</span></div>
      </div>
      <label class="sr-only" for="reserve-${id}">Amount of ${escapeHtml(storage.name)} for this meal</label>
      <input id="reserve-${id}" class="portion-input" type="number" min="0" step="0.01" max="${reservableQuantity(row)}" value="${row.reserved || ""}" placeholder="${reservableQuantity(row) > 0 ? `Not reserved (${escapeHtml(storage.unit)})` : "Nothing free"}" data-storage="${id}" ${reservableQuantity(row) > 0 ? "" : "disabled"}>
      <p class="portion-after" data-after="${id}">${escapeHtml(afterText(row, row.reserved))}</p>
    </div>`;

}

function bindReserveForm(meal, rows, isCurrent) {

  const form = $("#reserve-form");
  const byId = new Map(rows.map(row => [row.storage.storage_id, row]));

  // Show how much stays free as an amount is typed
  form.oninput = event => {

    const row = byId.get(event.target.dataset.storage);

    if (!row) {
      return;
    }

    const amount = Number(event.target.value) || 0;
    const after = screenElement.querySelector(`[data-after="${row.storage.storage_id}"]`);
    after.textContent = afterText(row, amount);
    after.classList.toggle("short", amount > reservableQuantity(row));

  };

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      // Send only the foods whose amount changed; an empty amount is zero
      const changed = [...form.querySelectorAll("[data-storage]")]
        .map(input => ({ storage_id: input.dataset.storage, allocated_quantity: input.value || "0" }))
        .filter(item => Number(item.allocated_quantity) !== byId.get(item.storage_id).reserved);

      if (!changed.length) {
        toast("No changes to save.");
        return;
      }

      const affected = await updateMealAllocations(meal.meal_id, changed);

      if (isCurrent()) {
        toast(savedText(affected));
        goBack();
      }

    });

  };

}

// One food: what happened to it; several: how many, and any that now have no planned use
function savedText(affected) {

  if (affected.length === 1) {
    return affectedText(affected[0]);
  }

  const unused = affected.filter(food => Number(food.freed) > 0 && !food.other_meals.length).map(food => food.name);

  return `Saved ${plural(affected.length, "food")}.${unused.length ? ` No other meal uses ${unused.join(", ")}.` : ""}`;

}

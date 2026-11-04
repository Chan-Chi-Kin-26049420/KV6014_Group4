import { route } from "../../data/state.js";
import { getFoodStock } from "../../services/food.js";
import { allocateFood, getMeal } from "../../services/meals.js";
import { hideTabbar, mutedCard, toast, topbar } from "../../ui/components.js";
import { $, screenElement } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { mealWhenLabel } from "../../ui/labels.js";
import { goBack } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, plural, qtyLabel } from "../../utils/format.js";

// Set food aside for one meal: every food at home, with how much is free before and after
export function renderReserveFood() {

  hideTabbar();

  const mealId = route.params.id;

  loadScreen({ frame: topbar("Reserve food"), label: "Loading food…" }, async () => {

    const [meal, stock] = await Promise.all([getMeal(mealId), getFoodStock()]);
    return { meal, stock: stock.available };

  }, ({ meal, stock }, isCurrent) => {

    paint(`
      ${topbar("Reserve food")}
      <p class="muted mb16">For ${escapeHtml(meal.description)}, ${escapeHtml(mealWhenLabel(meal.meal_date, meal.meal_type).toLowerCase())}</p>
      ${stock.length ? `
        <form id="reserve-form">
          <div class="portion-list">${stock.map(portionRow).join("")}</div>
          ${formError()}
          <button class="btn btn-primary mt16" type="submit">Reserve food</button>
        </form>` : mutedCard("There is no food at home to reserve.")}`);

    if (stock.length) {
      bindReserveForm(meal, stock, isCurrent);
    }

  });

}

function freeOf(storage) {

  return Number(storage.current_quantity) - Number(storage.allocated_quantity);

}

function portionRow(storage) {

  const free = freeOf(storage);

  return `
    <div class="portion">
      <div class="portion-head"><strong>${escapeHtml(storage.name)}</strong><span>${qtyLabel(storage.current_quantity, storage.unit)} at home</span></div>
      <label class="sr-only" for="reserve-${storage.storage_id}">Amount of ${escapeHtml(storage.name)} to reserve</label>
      <input id="reserve-${storage.storage_id}" class="portion-input" type="number" min="0" step="0.01" max="${Math.max(free, 0)}" placeholder="Amount to reserve (${escapeHtml(storage.unit)})" data-storage="${storage.storage_id}" ${free > 0 ? "" : "disabled"}>
      <p class="portion-after ${free > 0 ? "" : "short"}" data-after="${storage.storage_id}">${free > 0 ? `${qtyLabel(free, storage.unit)} free` : "Nothing free, all reserved"}</p>
    </div>`;

}

function bindReserveForm(meal, stock, isCurrent) {

  const form = $("#reserve-form");
  const byId = new Map(stock.map(storage => [storage.storage_id, storage]));

  // Show how much stays free as an amount is typed
  form.oninput = event => {

    const storage = byId.get(event.target.dataset.storage);

    if (!storage) {
      return;
    }

    const free = freeOf(storage);
    const amount = Number(event.target.value) || 0;
    const after = screenElement.querySelector(`[data-after="${storage.storage_id}"]`);

    after.textContent = amount > free ? `Only ${qtyLabel(free, storage.unit)} is free` : `${qtyLabel(free - amount, storage.unit)} free after this`;
    after.classList.toggle("short", amount > free);

  };

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const amounts = [...form.querySelectorAll("[data-storage]")].filter(input => Number(input.value) > 0);

      if (!amounts.length) {
        throw new Error("Enter an amount for at least one food.");
      }

      for (const input of amounts) {
        await allocateFood(meal.meal_id, input.dataset.storage, input.value);
      }

      if (isCurrent()) {
        toast(`Reserved ${plural(amounts.length, "food")}.`);
        goBack();
      }

    });

  };

}

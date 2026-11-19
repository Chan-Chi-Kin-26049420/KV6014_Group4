import { route } from "../../data/state.js";
import { getFoodStock } from "../../services/food.js";
import { completeMeal, getMeal, getMealAllocations } from "../../services/meals.js";
import { hideTabbar, toast, topbar } from "../../ui/components.js";
import { $, screenElement } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { mealWhenLabel } from "../../ui/labels.js";
import { goBack } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, qtyLabel } from "../../utils/format.js";

export function renderFinishMeal() {

  hideTabbar();

  const mealId = route.params.id;

  loadScreen({ frame: topbar("Mark finished"), label: "Loading meal…" }, async () => {

    const [meal, allocations, stock] = await Promise.all([getMeal(mealId), getMealAllocations(mealId), getFoodStock()]);
    return { meal, allocations, stock: stock.available };

  }, ({ meal, allocations, stock }, isCurrent) => {

    const byId = new Map(stock.map(storage => [storage.storage_id, storage]));

    paint(`
      ${topbar("Mark finished")}
      <p class="muted mb16">${escapeHtml(meal.description)}, ${escapeHtml(mealWhenLabel(meal.meal_date, meal.meal_type).toLowerCase())}</p>

      <form id="finish-form">
        ${allocations.length ? `
          <p class="mb16">How much did you use? Each amount starts at what was reserved, or at what is left at home if that is less. Enter 0 for food you did not use.</p>
          <div class="portion-list">${allocations.map(allocation => usedRow(allocation, byId.get(allocation.storage_id))).join("")}</div>` : '<p class="card muted">No food was reserved for this meal.</p>'}
        ${formError()}
        <button class="btn btn-primary mt16" type="submit">Mark finished</button>
      </form>

      <button class="btn btn-text mt8" data-go="updates" data-text="${escapeHtml(`We finished ${meal.description}. `)}">Used other food too? Tell AI Helper instead</button>`);

    bindFinishForm(meal, allocations, byId, isCurrent);

  });

}

function leftText(storage, amount) {

  if (!storage) {
    return { text: "This food is no longer at home.", short: amount > 0 };
  }

  const left = Number(storage.current_quantity) - amount;

  return left < 0
    ? { text: `Only ${qtyLabel(storage.current_quantity, storage.unit)} is at home`, short: true }
    : { text: `Leaves ${qtyLabel(left, storage.unit)} at home`, short: false };

}

function usedRow(allocation, storage) {

  const reserved = Number(allocation.allocated_quantity);
  const atHome = storage ? Number(storage.current_quantity) : 0;

  const used = Math.min(reserved, atHome);
  const after = leftText(storage, used);

  return `
    <div class="portion">
      <div class="portion-head"><strong>${escapeHtml(storage?.name || "Reserved food")}</strong><span>${qtyLabel(reserved, storage?.unit)} reserved</span></div>
      <label class="sr-only" for="used-${allocation.allocation_id}">Amount of ${escapeHtml(storage?.name || "food")} used</label>
      <input id="used-${allocation.allocation_id}" class="portion-input" type="number" min="0" max="${atHome}" step="0.01" required value="${used}" data-allocation="${allocation.allocation_id}">
      <p class="portion-after ${after.short ? "short" : ""}" data-after="${allocation.allocation_id}">${escapeHtml(after.text)}</p>
    </div>`;

}

function bindFinishForm(meal, allocations, byId, isCurrent) {

  const form = $("#finish-form");
  const storageOf = new Map(allocations.map(allocation => [allocation.allocation_id, byId.get(allocation.storage_id)]));

  // Update what is left at home as the amount used changes
  form.oninput = event => {

    const id = event.target.dataset.allocation;

    if (!id) {
      return;
    }

    const after = leftText(storageOf.get(id), Number(event.target.value) || 0);
    const line = screenElement.querySelector(`[data-after="${id}"]`);
    line.textContent = after.text;
    line.classList.toggle("short", after.short);

  };

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const used = allocations.map(allocation => ({
        allocation_id: allocation.allocation_id,
        quantity: form.querySelector(`[data-allocation="${allocation.allocation_id}"]`).value
      }));

      await completeMeal(meal.meal_id, used);

      if (isCurrent()) {
        toast("Meal marked finished.");
        goBack();
      }

    });

  };

}

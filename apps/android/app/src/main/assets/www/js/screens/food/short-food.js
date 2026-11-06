import { route } from "../../data/state.js";
import { freeQuantity, getFoodStock, getStorage, getStorageReservations, isShort } from "../../services/food.js";
import { getMealAllocations, updateMealAllocations } from "../../services/meals.js";
import { hideTabbar, mutedCard, toast, topbar } from "../../ui/components.js";
import { screenElement } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { mealWhenLabel } from "../../ui/labels.js";
import { go, goBack } from "../../ui/navigation.js";
import { loadScreen, paint, reloadScreen } from "../../ui/screen.js";
import { escapeHtml, qtyLabel } from "../../utils/format.js";

export function renderShortFood() {

  hideTabbar();

  const storageId = route.params.id;

  loadScreen({ frame: topbar("Not enough left"), label: "Checking meals…" }, async () => {

    const [storage, reservations, stock] = await Promise.all([getStorage(storageId), getStorageReservations(storageId), getFoodStock()]);
    return { storage, reservations, stock: stock.available };

  }, (data, isCurrent) => {

    paint(`
      ${topbar("Not enough left")}
      ${isShort(data.storage) && data.reservations.length ? shortView(data) : `
        ${mutedCard(`Nothing is short: the meals keep no more ${data.storage.name} than there is.`)}
        <button class="btn btn-soft mt16" data-go="food" data-id="${data.storage.storage_id}">Back to ${escapeHtml(data.storage.name)}</button>`}`);

    bindShortFood(data, isCurrent);

  });

}

function shortView({ storage, reservations, stock }) {

  const unit = storage.unit;
  const short = Number(storage.allocated_quantity) - Number(storage.current_quantity);
  const other = otherFood(storage, stock);

  return `
    <p class="muted mb16">Only ${escapeHtml(qtyLabel(storage.current_quantity, unit))} ${escapeHtml(storage.name)} is left, but meals keep ${escapeHtml(qtyLabel(storage.allocated_quantity, unit))}. Choose what each meal should do about the ${escapeHtml(qtyLabel(short, unit))} missing.</p>
    <div class="short-list">
      ${reservations.map((meal, index) => {
        const moving = Math.min(Number(meal.allocated_quantity), short);
        const keeps = Number(meal.allocated_quantity) - moving;
        const swap = other && freeQuantity(other) >= moving ? other : null;
        return `
          <section class="card short-meal" data-index="${index}">
            <strong>${escapeHtml(meal.description)}</strong>
            <p class="tiny">${escapeHtml(mealWhenLabel(meal.date, meal.type))}, keeps ${escapeHtml(qtyLabel(meal.allocated_quantity, unit))}</p>
            <div class="short-actions mt12">
              ${swap ? `<button class="btn btn-soft" type="button" data-short-step="swap" data-other="${swap.storage_id}">Use other ${escapeHtml(storage.name)} (${escapeHtml(swap.storage_location || "no location")}, ${escapeHtml(qtyLabel(freeQuantity(swap), unit))} free)</button>` : ""}
              <button class="btn btn-outline" type="button" data-short-step="keep">${keeps > 0 ? `Keep only ${escapeHtml(qtyLabel(keeps, unit))}` : "Free it"}</button>
            </div>
            ${formError("mt8")}
          </section>`;
      }).join("")}
    </div>
    <p class="tiny mt12">Or leave it: the missing amount stays on the shopping list until it is bought.</p>`;

}

function otherFood(storage, stock) {

  return stock
    .filter(other => other.storage_id !== storage.storage_id && other.fooditem_id === storage.fooditem_id && other.unit === storage.unit && freeQuantity(other) > 0)
    .sort((first, second) => freeQuantity(second) - freeQuantity(first))[0];

}

function bindShortFood({ storage, reservations }, isCurrent) {

  const short = Number(storage.allocated_quantity) - Number(storage.current_quantity);

  screenElement.querySelectorAll(".short-meal").forEach(section => {

    const meal = reservations[Number(section.dataset.index)];
    const moving = Math.min(Number(meal.allocated_quantity), short);
    const keeps = String(Number(meal.allocated_quantity) - moving);

    section.querySelectorAll("[data-short-step]").forEach(button => {
      button.onclick = () => submitForm(button, async () => {

        const changes = [{ storage_id: storage.storage_id, allocated_quantity: keeps }];

        if (button.dataset.shortStep === "swap") {
          const kept = (await getMealAllocations(meal.meal_id))
            .filter(allocation => allocation.storage_id === button.dataset.other)
            .reduce((sum, allocation) => sum + Number(allocation.allocated_quantity), 0);
          changes.push({ storage_id: button.dataset.other, allocated_quantity: String(kept + moving) });
        }

        await updateMealAllocations(meal.meal_id, changes);
        toast(button.dataset.shortStep === "swap" ? `${meal.description} now uses the other ${storage.name}.` : `${meal.description} keeps only what is left.`);
        reloadScreen(isCurrent);

      }, section.querySelector(".error"));
    });

  });

}

// Sort out the meals next when they keep more than is left
export function leaveFood(saved) {

  if (isShort(saved)) {
    go("short-food", { id: saved.storage_id }, false);
  } else {
    goBack();
  }

}

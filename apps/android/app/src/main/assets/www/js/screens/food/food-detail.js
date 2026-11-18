import { route } from "../../data/state.js";
import { getStorage, getStorageAvailability, getStorageConversions, updateStorage } from "../../services/food.js";
import { compareMeals, getMeals, isUpcomingMeal } from "../../services/meals.js";
import { emoji, tintStyle } from "../../ui/assets.js";
import { linkRow, sectionHead, statusTags, tabbar, toast, topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { mealWhenLabel } from "../../ui/labels.js";
import { loadScreen, paint, reloadScreen } from "../../ui/screen.js";
import { addedLabel, enumLabel, escapeHtml, qtyLabel } from "../../utils/format.js";
import { bindConversions, conversionSections } from "./food-conversions.js";

const UPCOMING_SHOWN = 3;

export function renderFood() {

  tabbar("inventory");

  const storageId = route.params.id;

  loadScreen({ frame: topbar("Food"), label: "Loading food…" }, async () => {

    const storage = await getStorage(storageId);
    const available = storage.status === "AVAILABLE";
    const short = !available && Number(storage.allocated_quantity) > Number(storage.current_quantity);

    // Only available stock has free amounts and meals to go to; used-up stock can still be short
    const [availability, conversions, meals] = await Promise.all([
      available ? getStorageAvailability(storageId) : null,
      getStorageConversions(storageId),
      available ? getMeals() : []
    ]);

    const shortage = short ? {
      storage_id: storage.storage_id,
      allocated_quantity: storage.allocated_quantity,
      remaining_quantity: Number(storage.current_quantity) - Number(storage.allocated_quantity),
      unit: storage.unit
    } : null;

    return { storage, availability, shortage, conversions, meals };

  }, showFood);

}

function showFood({ storage, availability, shortage, conversions, meals }, isCurrent) {

  const editable = storage.status === "AVAILABLE";
  const free = availability ? Number(availability.remaining_quantity) : 0;

  paint(`
    ${topbar(escapeHtml(storage.name))}
    ${foodHero(storage)}
    ${availability ? availabilityCard(availability) : shortage ? availabilityCard(shortage) : ""}
    ${editable ? `
      <div class="food-actions">
        <button class="btn btn-primary" data-go="use-food" data-id="${storage.storage_id}">Record used</button>
        <button class="btn btn-soft" data-go="edit-food" data-id="${storage.storage_id}">Edit</button>
        <div class="food-actions-row">
          <button class="btn btn-soft" type="button" id="freeze-button">${storage.frozen_at ? "Take out of freezer" : "Freeze"}</button>
          ${free > 0 ? `<button class="btn btn-soft" data-go="convert-food" data-id="${storage.storage_id}">Make something</button>` : ""}
        </div>
        ${formError("mt4", "freeze-error")}
      </div>` : '<p class="muted mt16 mb16">This food is used up or discarded. Its history is kept below.</p>'}
    ${conversionSections(conversions)}
    ${free > 0 ? upcomingMeals(meals) : ""}
    <div class="list-card">${linkRow("food-history", "History", "", storage.storage_id)}</div>`);

  if (editable) {
    bindFreeze(storage, isCurrent);
  }

  bindConversions(storage, conversions, isCurrent);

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
          ${storage.frozen_at ? `<div><dt>Frozen</dt><dd>${escapeHtml(addedLabel(storage.frozen_at).replace(/^Added /, ""))}</dd></div>` : ""}
          <div><dt>Status</dt><dd>${storage.status === "AVAILABLE" ? "Available" : storage.status === "CONSUMED" ? "Used up" : "Discarded"}</dd></div>
        </dl>
      </div>
    </section>`;

}

function availabilityCard(availability) {

  const shortage = Number(availability.remaining_quantity) < 0;
  const remaining = shortage ? -Number(availability.remaining_quantity) : availability.remaining_quantity;

  return `
    <div class="card mt16 mb16" id="availability">
      <div class="row between"><span>Reserved</span><strong>${qtyLabel(availability.allocated_quantity, availability.unit)}</strong></div>
      <div class="row between mt8"><span>${shortage ? "Shortage" : "Unreserved"}</span><strong>${qtyLabel(remaining, availability.unit)}</strong></div>
      ${shortage ? `<button class="btn btn-soft mt12" data-go="short-food" data-id="${availability.storage_id}">Sort out the meals</button>` : ""}
    </div>`;

}

function upcomingMeals(meals) {

  const upcoming = meals.filter(isUpcomingMeal).sort(compareMeals).slice(0, UPCOMING_SHOWN);

  if (!upcoming.length) {
    return `
      ${sectionHead("Use it in a meal")}
      <div class="card mb16"><p class="muted">No meals are planned yet.</p><button class="btn btn-soft mt12" data-go="add-meal">Plan a meal</button></div>`;
  }

  return `
    ${sectionHead("Use it in a meal", '<button class="link" data-go="meals">All meals</button>')}
    <div class="list-card mb16">
      ${upcoming.map(meal => `
        <button class="profile-link" data-go="reserve-food" data-id="${meal.meal_id}">
          <span>${escapeHtml(meal.description)}<span class="tiny block">${escapeHtml(mealWhenLabel(meal.meal_date, meal.meal_type))}</span></span>
          <span class="tiny">Reserve</span>
        </button>`).join("")}
    </div>`;

}

function bindFreeze(storage, isCurrent) {

  const button = $("#freeze-button");

  button.onclick = () => submitForm(button, async () => {

    const freezing = !storage.frozen_at;
    await updateStorage(storage.storage_id, freezing
      ? { is_frozen: true, storage_location: "Freezer" }
      : { is_frozen: false, storage_location: "Refrigerator" });

    toast(freezing ? `${storage.name} frozen.` : `${storage.name} moved to the refrigerator.`);
    reloadScreen(isCurrent);

  }, $("#freeze-error"));

}

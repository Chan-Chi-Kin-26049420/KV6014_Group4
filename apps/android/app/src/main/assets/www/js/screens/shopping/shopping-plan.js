import { unitOptions } from "../../data/options.js";
import { route } from "../../data/state.js";
import { findItemByName, getFoodItems, getUsedUpFood } from "../../services/food.js";
import { addMealNeedsToPlan, addShoppingItem, deleteShoppingItem, getShoppingPlan, updateShoppingItem } from "../../services/shopping.js";
import { ICONS } from "../../ui/assets.js";
import { foodImage, sectionHead, tabbar, toast, topbar } from "../../ui/components.js";
import { $, screenElement } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { loadScreen, paint, reloadScreen } from "../../ui/screen.js";
import { escapeHtml, plural, qtyLabel } from "../../utils/format.js";
import { boughtLabel, checkFacts, checkWarning, planWhenLabel } from "./shopping-labels.js";

export function renderShoppingPlan() {

  tabbar("shopping");

  const planId = route.params.id;

  loadScreen({ frame: topbar("Shopping plan"), label: "Loading plan…" }, async () => {

    const [plan, items, usedUp] = await Promise.all([getShoppingPlan(planId), getFoodItems(), getUsedUpFood()]);
    return { plan, items, usedUp };

  }, showPlan);

}

function showPlan({ plan, items, usedUp = [] }, isCurrent) {

  const open = plan.status === "OPEN";
  // A recorded plan can only be deleted
  const edit = `<button class="pill" data-go="edit-shopping-plan" data-id="${plan.plan_id}">${open ? "Edit" : "Delete"}</button>`;

  paint(`
    ${topbar(escapeHtml(plan.name), edit)}
    <p class="muted mb16">${escapeHtml(planWhenLabel(plan))}${plan.created_by_name ? `, planned by ${escapeHtml(plan.created_by_name)}` : ""}</p>
    ${open ? openPlan(plan, items, usedUp) : recordedPlan(plan)}`);

  if (open) {
    bindOpenPlan(plan, items, usedUp, isCurrent);
  }

}

function openPlan(plan, foodItems, usedUp) {

  const units = unitOptions([...foodItems.map(item => item.default_unit), ...plan.items.map(item => item.unit)]);
  const ranOut = notOnPlan(plan, usedUp);

  return `
    ${sectionHead("To buy", `<span class="tiny">${plural(plan.items.length, "item")}</span>`)}
    <div class="food-list mb12">
      ${plan.items.map(itemRow).join("") || '<p class="muted shopping-empty">Nothing on this plan yet. Add food below, or what planned meals need.</p>'}
    </div>
    <button class="btn btn-soft mb20" type="button" id="add-needs">Add what meals need</button>
    ${formError("mb12", "needs-error")}

    ${ranOut.length ? `
      ${sectionHead("Ran out recently")}
      <div class="chips wrap mb20" id="ran-out">
        ${ranOut.map(food => `<button class="chip" type="button" data-ran-out="${escapeHtml(food.fooditem_id)}">${ICONS.plus} ${escapeHtml(food.last_quantity ? `${qtyLabel(food.last_quantity, food.unit)} ${food.name}` : food.name)}</button>`).join("")}
      </div>
      ${formError("mb12", "ran-out-error")}` : ""}

    <form id="item-form" class="card mb20">
      <h2 class="mb12">Add food to buy</h2>
      ${inputField("Food name", { id: "item-name", name: "foodName", required: true, options: [...new Set(foodItems.map(item => item.name))], attributes: 'maxlength="100"' })}
      <div class="field-row">
        ${inputField("Quantity", { id: "item-quantity", name: "quantity", type: "number", required: true, attributes: 'min="0.01" step="0.01"' })}
        ${inputField("Unit", { id: "item-unit", name: "unit", required: true, options: units, attributes: 'maxlength="20" placeholder="e.g. g"' })}
      </div>
      ${formError()}
      <button class="btn btn-amber mt16" type="submit">Add to plan</button>
    </form>

    <button class="btn btn-primary" data-go="shopping-trip" data-id="${plan.plan_id}" ${plan.items.length ? "" : "disabled"}>Record what I bought</button>
    <p class="tiny mt8">After shopping, enter what you bought, or read the receipt, and it is added to your kitchen.</p>`;

}

function itemRow(item) {

  const warning = checkWarning(item);
  const facts = checkFacts(item);

  return `
    <div class="food-row shopping-item" data-item="${item.shopping_item_id}">
      ${foodImage(item.name)}
      <div class="food-row-body">
        <div class="row between gap8"><span class="food-name">${escapeHtml(item.name)}</span><span class="food-meta">${qtyLabel(item.planned_quantity, item.unit)}</span></div>
        ${warning ? `<p class="shopping-warning" role="note">${escapeHtml(warning)}</p>` : ""}
        ${facts.length ? `<p class="tiny mt4">${facts.map(escapeHtml).join(". ")}.</p>` : ""}
        <div class="row gap8 mt8">
          <button class="link" type="button" data-item-step="edit">Change amount</button>
          <button class="link danger" type="button" data-item-step="remove">Remove</button>
        </div>
        <form class="item-edit mt8" hidden>
          <div class="field-row">
            ${inputField("Quantity", { id: `quantity-${item.shopping_item_id}`, name: "quantity", type: "number", value: item.planned_quantity, required: true, attributes: 'min="0.01" step="0.01"' })}
            ${inputField("Unit", { id: `unit-${item.shopping_item_id}`, name: "unit", value: item.unit, required: true, attributes: 'maxlength="20"' })}
          </div>
          ${formError("mt8")}
          <button class="btn btn-soft mt8" type="submit">Save amount</button>
        </form>
      </div>
    </div>`;

}

function notOnPlan(plan, usedUp) {

  const listed = new Set(plan.items.map(item => item.fooditem_id));
  return usedUp.filter(food => !listed.has(food.fooditem_id));

}

function bindOpenPlan(plan, foodItems, usedUp, isCurrent) {

  const form = $("#item-form");

  // One tap adds food that ran out, with the amount the last one started with
  screenElement.querySelectorAll("[data-ran-out]").forEach(button => {
    button.onclick = () => submitForm(button, async () => {

      const food = usedUp.find(entry => entry.fooditem_id === button.dataset.ranOut);
      await addShoppingItem(plan.plan_id, { name: food.name, quantity: food.last_quantity || "1", unit: food.unit });
      toast(`${food.name} added.`);
      reloadScreen(isCurrent);

    }, $("#ran-out-error"));
  });

  // Fill the unit of food the household has recorded before
  form.foodName.onchange = () => {
    const item = findItemByName(foodItems, form.foodName.value);
    if (item && !form.unit.value) {
      form.unit.value = item.default_unit;
    }
  };

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const added = await addShoppingItem(plan.plan_id, {
        name: form.foodName.value.trim(),
        quantity: form.quantity.value,
        unit: form.unit.value.trim()
      });

      // The plan is loaded again with the new item checked; a warning is also said straight away
      const reloaded = await getShoppingPlan(plan.plan_id);
      const warning = checkWarning(reloaded.items.find(item => item.shopping_item_id === added.shopping_item_id) || {});

      if (isCurrent()) {
        toast(warning ? `Added. ${warning}` : `${added.name} added.`);
        showPlan({ plan: reloaded, items: foodItems, usedUp }, isCurrent);
      }

    });

  };

  const needsButton = $("#add-needs");
  needsButton.onclick = () => submitForm(needsButton, async () => {

    const { added_count: added } = await addMealNeedsToPlan(plan.plan_id);
    toast(added ? `Added ${plural(added, "food")} planned meals need.` : "Planned meals need nothing more than what is on the plan.");
    reloadScreen(isCurrent);

  }, $("#needs-error"));

  screenElement.querySelectorAll(".shopping-item").forEach(row => bindItemRow(plan, row, isCurrent));

}

function bindItemRow(plan, row, isCurrent) {

  const itemId = row.dataset.item;
  const editForm = row.querySelector(".item-edit");

  row.querySelector('[data-item-step="edit"]').onclick = () => {
    editForm.hidden = !editForm.hidden;
  };

  const remove = row.querySelector('[data-item-step="remove"]');
  remove.onclick = () => submitForm(remove, async () => {

    await deleteShoppingItem(plan.plan_id, itemId);
    toast("Removed from the plan.");
    reloadScreen(isCurrent);

  }, editForm.querySelector(".error"));

  editForm.onsubmit = event => {

    event.preventDefault();

    submitForm(editForm, async () => {

      await updateShoppingItem(plan.plan_id, itemId, { quantity: editForm.quantity.value, unit: editForm.unit.value.trim() });
      toast("Amount changed.");
      reloadScreen(isCurrent);

    });

  };

}

function recordedPlan(plan) {

  return `
    ${sectionHead("What was bought")}
    <div class="food-list mb16">
      ${plan.items.map(item => `
        <div class="food-row ${item.status === "NOT_BOUGHT" ? "not-bought" : ""}">
          ${foodImage(item.name)}
          <div class="food-row-body">
            <span class="food-name">${escapeHtml(item.name)}</span>
            <span class="food-meta">${escapeHtml(boughtLabel(item))}</span>
          </div>
          ${item.storage_id ? `<button class="pill" data-go="food" data-id="${item.storage_id}">View</button>` : ""}
        </div>`).join("")}
    </div>
    <p class="tiny">Everything bought was added to your kitchen when the trip was recorded.</p>`;

}

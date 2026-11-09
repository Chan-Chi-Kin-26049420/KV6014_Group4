import { route } from "../../data/state.js";
import { deleteShoppingItem, getShoppingPlan, updateShoppingItem } from "../../services/shopping.js";
import { ICONS } from "../../ui/assets.js";
import { foodImage, sectionHead, tabbar, toast, topbar } from "../../ui/components.js";
import { screenElement } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { loadScreen, paint, reloadScreen } from "../../ui/screen.js";
import { escapeHtml, qtyLabel } from "../../utils/format.js";
import { boughtLabel, checkFacts, checkWarning, planWhenLabel } from "./shopping-labels.js";

export function renderShoppingPlan() {

  tabbar("shopping");

  const planId = route.params.id;

  loadScreen({ frame: topbar("Shopping plan"), label: "Loading plan…" }, async () => {

    return { plan: await getShoppingPlan(planId) };

  }, showPlan);

}

function showPlan({ plan }, isCurrent) {

  const open = plan.status === "OPEN";
  // A recorded plan can only be deleted
  const edit = `<button class="pill" data-go="edit-shopping-plan" data-id="${plan.plan_id}">${open ? "Edit" : "Delete"}</button>`;

  paint(`
    ${topbar(escapeHtml(plan.name), edit)}
    <p class="muted mb16">${escapeHtml(planWhenLabel(plan))}${plan.created_by_name ? `, planned by ${escapeHtml(plan.created_by_name)}` : ""}</p>
    ${open ? openPlan(plan) : recordedPlan(plan)}`);

  if (open) {
    bindOpenPlan(plan, isCurrent);
  }

}

// The plan itself is the list; adding food happens on its own page
function openPlan(plan) {

  return `
    ${sectionHead("To buy", `<button class="pill" data-go="add-shopping-item" data-id="${plan.plan_id}">${ICONS.plus} Add</button>`)}
    <div class="food-list mb20">
      ${plan.items.map(itemRow).join("") || '<p class="muted shopping-empty">Nothing on this plan yet. Tap Add to add food, food that ran out, or what planned meals need.</p>'}
    </div>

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

function bindOpenPlan(plan, isCurrent) {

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

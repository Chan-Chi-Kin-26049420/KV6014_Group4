import { unitOptions } from "../../data/options.js";
import { route } from "../../data/state.js";
import { findItemByName, getFoodItems, getUsedUpFood } from "../../services/food.js";
import { addMealNeedsToPlan, addShoppingItem, getShoppingPlan } from "../../services/shopping.js";
import { ICONS } from "../../ui/assets.js";
import { sectionHead, tabbar, toast, topbar } from "../../ui/components.js";
import { $, screenElement } from "../../ui/dom.js";
import { formError, inputField } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { goBack } from "../../ui/navigation.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, plural, qtyLabel } from "../../utils/format.js";
import { checkWarning } from "./shopping-labels.js";

// Three ways to add to a plan: type food in, tap food that ran out, or add what planned meals need
export function renderAddShoppingItem() {

  tabbar("shopping");

  const planId = route.params.id;

  loadScreen({ frame: topbar("Add to plan"), label: "Loading…" }, async () => {

    const [plan, items, usedUp] = await Promise.all([getShoppingPlan(planId), getFoodItems(), getUsedUpFood()]);
    return { plan, items, usedUp };

  }, showAddItem);

}

function showAddItem({ plan, items, usedUp }) {

  const units = unitOptions([...items.map(item => item.default_unit), ...plan.items.map(item => item.unit)]);
  const ranOut = notOnPlan(plan, usedUp);

  paint(`
    ${topbar("Add to plan")}
    <p class="muted mb16">${escapeHtml(plan.name)}</p>

    <form id="item-form" class="card mb20">
      ${inputField("Food name", { id: "item-name", name: "foodName", required: true, options: [...new Set(items.map(item => item.name))], attributes: 'maxlength="100"' })}
      <div class="field-row">
        ${inputField("Quantity", { id: "item-quantity", name: "quantity", type: "number", required: true, attributes: 'min="0.01" step="0.01"' })}
        ${inputField("Unit", { id: "item-unit", name: "unit", required: true, options: units, attributes: 'maxlength="20" placeholder="e.g. g"' })}
      </div>
      ${formError()}
      <button class="btn btn-amber mt16" type="submit">Add to plan</button>
    </form>

    ${ranOut.length ? `
      ${sectionHead("Ran out recently")}
      <div class="chips wrap mb20" id="ran-out">
        ${ranOut.map(food => `<button class="chip" type="button" data-ran-out="${escapeHtml(food.fooditem_id)}">${ICONS.plus} ${escapeHtml(food.last_quantity ? `${qtyLabel(food.last_quantity, food.unit)} ${food.name}` : food.name)}</button>`).join("")}
      </div>
      ${formError("mb12", "ran-out-error")}` : ""}

    ${sectionHead("For planned meals")}
    <button class="btn btn-soft" type="button" id="add-needs">Add what meals need</button>
    <p class="tiny mt8">Adds food that planned meals need and that is not at home or on the plan.</p>
    ${formError("mt8", "needs-error")}`);

  bindAddItem(plan, items, usedUp);

}

function notOnPlan(plan, usedUp) {

  const listed = new Set(plan.items.map(item => item.fooditem_id));
  return usedUp.filter(food => !listed.has(food.fooditem_id));

}

function bindAddItem(plan, foodItems, usedUp) {

  const form = $("#item-form");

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

      // The new item is checked against stock and meals; a warning is said straight away
      const reloaded = await getShoppingPlan(plan.plan_id);
      const warning = checkWarning(reloaded.items.find(item => item.shopping_item_id === added.shopping_item_id) || {});

      toast(warning ? `Added. ${warning}` : `${added.name} added.`);
      goBack();

    });

  };

  // One tap adds food that ran out, with the amount the last one started with
  screenElement.querySelectorAll("[data-ran-out]").forEach(button => {
    button.onclick = () => submitForm(button, async () => {

      const food = usedUp.find(entry => entry.fooditem_id === button.dataset.ranOut);
      await addShoppingItem(plan.plan_id, { name: food.name, quantity: food.last_quantity || "1", unit: food.unit });
      toast(`${food.name} added.`);
      goBack();

    }, $("#ran-out-error"));
  });

  const needsButton = $("#add-needs");
  needsButton.onclick = () => submitForm(needsButton, async () => {

    const { added_count: added } = await addMealNeedsToPlan(plan.plan_id);
    toast(added ? `Added ${plural(added, "food")} planned meals need.` : "Planned meals need nothing more than what is on the plan.");
    goBack();

  }, $("#needs-error"));

}

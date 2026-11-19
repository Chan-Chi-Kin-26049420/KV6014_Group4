import { FOOD_STATES, MEAL_TYPES, categoryOptions, locationOptions, unitOptions } from "../../data/options.js";
import { inputField, selectField } from "../../ui/fields.js";
import { foodRecordLabel, mealOptionLabel } from "../../ui/labels.js";
import { escapeHtml, qtyLabel } from "../../utils/format.js";

const YES_NO = [["false", "No"], ["true", "Yes"]];

function changeInput(index, path, label, value, { type = "text", maxLength = 100, nullable = false, required = !nullable, min = "0.01", options = [] } = {}) {

  const limits = type === "number" ? `min="${min}" max="9999999999.99" step="0.01"` : `maxlength="${maxLength}"`;

  return inputField(label, {
    id: changeId(index, path), type, value, options, required,
    attributes: `data-field="${path}" data-nullable="${nullable}" ${limits}`
  });

}

function changeSelect(index, path, label, value, options) {

  return selectField(label, { id: changeId(index, path), value, options, required: true, attributes: `data-field="${path}"` });

}

function changeId(index, path) {

  return `change-${index}-${path.replaceAll(".", "-")}`;

}

function foodFields(index, data, prefix, onlyChanged, review) {

  const hasField = key => !onlyChanged || Object.hasOwn(data, key);
  const fields = [];

  if (hasField("current_quantity")) {
    fields.push(changeInput(index, `${prefix}.current_quantity`, "Quantity remaining", data.current_quantity, { type: "number", min: onlyChanged ? "0" : "0.01" }));
  }
  if (!onlyChanged) {
    fields.push(changeInput(index, `${prefix}.unit`, "Unit", data.unit, { maxLength: 20, options: unitOptions(review.food_options.map(option => option.unit)) }));
  }
  if (hasField("storage_location")) {
    fields.push(changeInput(index, `${prefix}.storage_location`, "Storage location", data.storage_location, { nullable: true, options: locationOptions(review.food_options.map(option => option.location)) }));
  }
  if (hasField("food_state")) {
    fields.push(changeSelect(index, `${prefix}.food_state`, "Food state", data.food_state || "RAW", FOOD_STATES));
  }
  for (const [key, label] of [["is_opened", "Opened"], ["is_leftover", "Leftover"]]) {
    if (hasField(key)) {
      fields.push(changeSelect(index, `${prefix}.${key}`, label, data[key] || false, YES_NO));
    }
  }

  return fields.join("");

}

function addFoodChange(change, index, review) {

  return {
    title: "Add food",
    fields: changeInput(index, "item.name", "Food name", change.item.name)
      + changeInput(index, "item.category", "Category", change.item.category, { maxLength: 50, nullable: true, options: categoryOptions() })
      + foodFields(index, change.storage, "storage", false, review)
  };

}

function storageChange(change, index, review) {

  const storage = review.food_options.find(option => option.storage_id === change.storage_id);
  const titles = { update_food: "Update food", consume_food: "Record food used", discard_food: "Record food discarded" };
  const recordField = changeSelect(index, "storage_id", "Food record", change.storage_id, review.food_options.map(option => [option.storage_id, foodRecordLabel(option)]));

  return {
    title: titles[change.action],
    description: storage ? `Current stock: ${qtyLabel(storage.quantity, storage.unit)}.` : "Food record unavailable. Please submit your update again.",
    fields: recordField + (change.action === "update_food"
      ? foodFields(index, change.changes, "changes", true, review)
      : changeInput(index, "quantity", `Quantity (${storage?.unit || "stored unit"})`, change.quantity, { type: "number" }))
  };

}

function addMealChange(change, index) {

  return {
    title: "Plan a meal",
    fields: changeInput(index, "meal.description", "Meal description", change.meal.description, { maxLength: 200 })
      + changeInput(index, "meal.meal_date", "Meal date", change.meal.meal_date, { type: "date" })
      + changeSelect(index, "meal.meal_type", "Meal type", change.meal.meal_type, MEAL_TYPES)
      + changeInput(index, "meal.remarks", "Notes", change.meal.remarks, { nullable: true, maxLength: 1000 })
  };

}

function attendanceChange(change, index, review) {

  const meal = review.meal_options.find(option => option.meal_id === change.meal_id);

  return {
    title: "Update my attendance",
    description: meal ? "Choose the planned meal and your attendance." : "Meal unavailable. Please submit your update again.",
    fields: changeSelect(index, "meal_id", "Meal", change.meal_id, review.meal_options.map(option => [option.meal_id, mealOptionLabel(option)]))
      + changeSelect(index, "attendance_status", "Will you eat at home?", change.attendance_status, [["ATTENDING", "Yes"], ["NOT_ATTENDING", "No"]])
  };

}

function completeMealChange(change, index, review) {

  const meal = review.meal_options.find(option => option.meal_id === change.meal_id);

  return {
    title: "Mark meal finished",
    description: meal ? "Its reservations are released. Food you said you used is recorded in the other changes." : "Meal unavailable. Please submit your update again.",
    fields: changeSelect(index, "meal_id", "Meal", change.meal_id, review.meal_options.map(option => [option.meal_id, mealOptionLabel(option)]))
  };

}

function updateMealChange(change, index, review) {

  const meal = review.meal_options.find(option => option.meal_id === change.meal_id);
  const fields = [mealSelect(change, index, review)];

  if (change.description != null) {
    fields.push(changeInput(index, "description", "New name", change.description, { maxLength: 200 }));
  }
  if (change.meal_date != null) {
    fields.push(changeInput(index, "meal_date", "New date", change.meal_date, { type: "date" }));
  }
  if (change.meal_type != null) {
    fields.push(changeSelect(index, "meal_type", "New meal", change.meal_type, MEAL_TYPES));
  }
  if (change.remarks != null) {
    fields.push(changeInput(index, "remarks", "New notes (empty removes them)", change.remarks, { required: false, maxLength: 1000 }));
  }

  const moved = change.meal_date != null || change.meal_type != null;

  return {
    title: "Change a meal",
    description: meal ? (moved ? "Moving it asks everyone again who is eating." : "Only the fields shown change.") : "Meal unavailable. Please submit your update again.",
    fields: fields.join("")
  };

}

function cancelMealChange(change, index, review) {

  const meal = review.meal_options.find(option => option.meal_id === change.meal_id);

  return {
    title: "Cancel a meal",
    description: meal ? "Its reserved food is freed and the rest of the household is told." : "Meal unavailable. Please submit your update again.",
    fields: mealSelect(change, index, review)
  };

}

function reserveFoodChange(change, index, review) {

  const meal = review.meal_options.find(option => option.meal_id === change.meal_id);
  const storage = review.food_options.find(option => option.storage_id === change.storage_id);

  return {
    title: "Reserve food for a meal",
    description: meal && storage ? "The amount is the total this meal keeps. Set 0 to free it." : "Meal or food unavailable. Please submit your update again.",
    fields: mealSelect(change, index, review)
      + changeSelect(index, "storage_id", "Food record", change.storage_id, review.food_options.map(option => [option.storage_id, foodRecordLabel(option)]))
      + changeInput(index, "quantity", `Amount for this meal (${storage?.unit || "stored unit"})`, change.quantity, { type: "number", min: "0" })
  };

}

function mealSelect(change, index, review) {

  return changeSelect(index, "meal_id", "Meal", change.meal_id, review.meal_options.map(option => [option.meal_id, mealOptionLabel(option)]));

}

const CHANGE_VIEWS = {
  add_food: addFoodChange,
  update_food: storageChange,
  consume_food: storageChange,
  discard_food: storageChange,
  add_meal: addMealChange,
  set_attendance: attendanceChange,
  complete_meal: completeMealChange,
  update_meal: updateMealChange,
  cancel_meal: cancelMealChange,
  reserve_food: reserveFoodChange
};

export function changeFields(change, index, review, calculation, shortage) {

  const { title, description = "", fields } = CHANGE_VIEWS[change.action](change, index, review);

  return `
    <section class="card update-change" data-change="${index}">
      <h2 class="mb16">${index + 1}. ${title}</h2>
      ${description ? `<p class="muted mb16" data-record-description>${escapeHtml(description)}</p>` : ""}
      ${calculation ? `<p class="mb16" data-calculation>${escapeHtml(calculationText(change, calculation))}</p>` : ""}
      ${shortage ? `<p class="notice mb16" data-shortage><strong>Shortage</strong>${escapeHtml(shortageText(shortage))}</p>` : ""}
      ${fields}
      <button class="btn btn-outline" type="button" data-remove-change="${index}">Remove this change</button>
    </section>`;

}

function calculationText(change, calculation) {

  const fraction = Number(calculation.fraction);
  const percent = Number.isFinite(fraction) ? fraction * 100 : 0;
  const amount = calculation.quantity_mode === "all" ? "All" : `${percent.toLocaleString(undefined, { maximumFractionDigits: 1 })}%`;
  return `${amount} of ${qtyLabel(calculation.base_quantity, calculation.unit)} = ${qtyLabel(change.quantity, calculation.unit)}`;

}

function shortageText(shortage) {

  const left = qtyLabel(shortage.current_quantity, shortage.unit);
  const reserved = qtyLabel(shortage.allocated_quantity, shortage.unit);
  const short = qtyLabel(shortage.shortage_quantity, shortage.unit);

  return `This leaves ${left}, but ${reserved} is reserved for meals. You will be ${short} short, so you may need to buy more.`;

}

export function readChangeFields(form, changes) {

  const edited = structuredClone(changes);

  form.querySelectorAll("[data-change]").forEach(section => {

    const change = edited[Number(section.dataset.change)];

    section.querySelectorAll("[data-field]").forEach(input => {

      if (input.type === "radio" && !input.checked) {
        return;
      }

      const path = input.dataset.field.split(".");
      const key = path.pop();
      const target = path.reduce((value, part) => value[part], change);
      let value = input.value.trim();

      if (["is_opened", "is_leftover"].includes(key)) {
        value = value === "true";
      } else if (input.dataset.nullable === "true" && value === "") {
        value = null;
      }

      target[key] = value;

    });

    if (change.action === "add_food") {
      change.item.default_unit = change.storage.unit;
    }

  });

  return edited;

}

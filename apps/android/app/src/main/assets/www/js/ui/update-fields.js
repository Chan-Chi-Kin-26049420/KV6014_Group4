import { CATEGORIES, LOCATIONS, MEAL_TYPES, UNITS } from "../config.js";
import { escapeHtml, mealLabel, qtyLabel } from "../utils/format.js";

function inputField(index, path, label, value, { type = "text", maxLength = 100, nullable = false, min = "0.01", options = [] } = {}) {

  const id = `change-${index}-${path.replaceAll(".", "-")}`;
  return `<div class="field"><label for="${id}">${label}</label><input id="${id}" data-field="${path}" data-nullable="${nullable}" type="${type}" value="${escapeHtml(value ?? "")}" ${nullable ? "" : "required"} ${type === "number" ? `min="${min}" max="9999999999.99" step="0.01"` : `maxlength="${maxLength}"`} ${options.length ? `list="${id}-options"` : ""}>${options.length ? `<datalist id="${id}-options">${options.map(option => `<option value="${escapeHtml(option)}"></option>`).join("")}</datalist>` : ""}</div>`;

}

function selectField(index, path, label, value, options) {

  const id = `change-${index}-${path.replaceAll(".", "-")}`;
  return `<div class="field"><label for="${id}">${label}</label><select id="${id}" data-field="${path}" required>${options.map(([key, text]) => `<option value="${escapeHtml(key)}" ${String(value) === key ? "selected" : ""}>${escapeHtml(text)}</option>`).join("")}</select></div>`;

}

function foodFields(index, data, prefix, onlyChanged) {

  const fields = [];
  const hasField = key => !onlyChanged || Object.hasOwn(data, key);

  if (hasField("current_quantity")) {
    fields.push(inputField(index, `${prefix}.current_quantity`, "Quantity remaining", data.current_quantity, { type: "number", min: onlyChanged ? "0" : "0.01" }));
  }
  if (!onlyChanged) {
    fields.push(inputField(index, `${prefix}.unit`, "Unit", data.unit, { maxLength: 20, options: UNITS }));
  }
  if (hasField("storage_location")) {
    fields.push(inputField(index, `${prefix}.storage_location`, "Storage location", data.storage_location, { nullable: true, options: LOCATIONS }));
  }
  if (hasField("food_state")) {
    fields.push(selectField(index, `${prefix}.food_state`, "Food state", data.food_state || "RAW", [["RAW", "Raw"], ["COOKED", "Cooked"]]));
  }
  for (const [key, label] of [["is_opened", "Opened"], ["is_leftover", "Leftover"]]) {
    if (hasField(key)) {
      fields.push(selectField(index, `${prefix}.${key}`, label, data[key] || false, [["false", "No"], ["true", "Yes"]]));
    }
  }

  return fields.join("");

}

export function changeFields(change, index, review, calculation, shortage) {

  let title = "", description = "", fields = "";

  if (change.action === "add_food") {
    title = "Add food";
    fields = inputField(index, "item.name", "Food name", change.item.name)
      + inputField(index, "item.category", "Category", change.item.category, { maxLength: 50, nullable: true, options: CATEGORIES.filter(category => category !== "All") })
      + foodFields(index, change.storage, "storage", false);
  } else if (["update_food", "consume_food", "discard_food"].includes(change.action)) {
    const storage = review.food_options.find(option => option.storage_id === change.storage_id);
    title = change.action === "update_food" ? "Update food" : change.action === "consume_food" ? "Record food used" : "Record food discarded";
    description = storage ? `Current stock: ${storage.quantity} ${storage.unit}.` : "Food record unavailable. Please submit your update again.";
    fields = selectField(index, "storage_id", "Food record", change.storage_id, review.food_options.map(option => [option.storage_id, `${option.name} · ${option.quantity} ${option.unit} · ${option.location || "No location"} · ${option.is_opened ? "Opened" : "Unopened"} · ${option.food_state === "COOKED" ? "Cooked" : "Raw"}${option.is_leftover ? " · Leftover" : ""}`]));
    fields += change.action === "update_food"
      ? foodFields(index, change.changes, "changes", true)
      : inputField(index, "quantity", `Quantity (${escapeHtml(storage?.unit || "stored unit")})`, change.quantity, { type: "number" });
  } else if (change.action === "add_meal") {
    title = "Plan a meal";
    fields = inputField(index, "meal.description", "Meal description", change.meal.description, { maxLength: 200 })
      + inputField(index, "meal.meal_date", "Meal date", change.meal.meal_date, { type: "date" })
      + selectField(index, "meal.meal_type", "Meal type", change.meal.meal_type, MEAL_TYPES.map(type => [type, mealLabel(type)]))
      + inputField(index, "meal.remarks", "Notes", change.meal.remarks, { nullable: true, maxLength: 1000 });
  } else if (change.action === "set_attendance") {
    const meal = review.meal_options.find(option => option.meal_id === change.meal_id);
    title = "Update my attendance";
    description = meal ? "Choose the planned meal and your attendance." : "Meal unavailable. Please submit your update again.";
    fields = selectField(index, "meal_id", "Meal", change.meal_id, review.meal_options.map(option => [option.meal_id, `${option.date} · ${mealLabel(option.type)} · ${option.description}`]))
      + selectField(index, "attendance_status", "Will you eat at home?", change.attendance_status, [["ATTENDING", "Yes"], ["NOT_ATTENDING", "No"]]);
  }

  const calculationText = calculation ? `${calculation.quantity_mode === "all" ? "All" : `${Number(calculation.fraction) * 100}%`} of ${calculation.base_quantity} ${calculation.unit} = ${change.quantity} ${calculation.unit}` : "";
  // Stock may fall below meal reservations, so show the shortage before saving
  const shortageText = shortage ? `This leaves ${qtyLabel(shortage.current_quantity, shortage.unit)}, but ${qtyLabel(shortage.allocated_quantity, shortage.unit)} is reserved for meals. You will be ${qtyLabel(shortage.shortage_quantity, shortage.unit)} short, so you may need to buy more.` : "";
  return `<section class="card update-change" data-change="${index}"><h2 class="mb16">${index + 1}. ${title}</h2>${description ? `<p class="muted mb16" data-record-description>${escapeHtml(description)}</p>` : ""}${calculationText ? `<p class="mb16" data-calculation>${escapeHtml(calculationText)}</p>` : ""}${shortageText ? `<p class="update-warning mb16" data-shortage><strong>Shortage</strong>${escapeHtml(shortageText)}</p>` : ""}${fields}<button class="btn btn-outline" type="button" data-remove-change="${index}">Remove this change</button></section>`;

}

export function readChangeFields(form, changes) {

  const edited = structuredClone(changes);

  form.querySelectorAll("[data-change]").forEach(section => {
    const change = edited[Number(section.dataset.change)];
    section.querySelectorAll("[data-field]").forEach(input => {
      const path = input.dataset.field.split(".");
      const key = path.pop();
      const target = path.reduce((value, part) => value[part], change);
      let value = input.value.trim();
      if (["is_opened", "is_leftover"].includes(key)) value = value === "true";
      else if (input.dataset.nullable === "true" && value === "") value = null;
      target[key] = value;
    });
    if (change.action === "add_food") change.item.default_unit = change.storage.unit;
  });

  return edited;

}

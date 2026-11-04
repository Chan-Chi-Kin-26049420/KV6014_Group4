import { enumLabel, qtyLabel } from "../utils/format.js";

// Describe a food record so similar batches can be told apart in a list
export function foodRecordLabel(option) {

  return [
    option.name,
    qtyLabel(option.quantity, option.unit),
    option.location || "No location",
    option.is_opened ? "Opened" : "Unopened",
    enumLabel(option.food_state),
    ...(option.is_leftover ? ["Leftover"] : [])
  ].join(" · ");

}

export function mealOptionLabel(option) {

  return `${option.date} · ${enumLabel(option.type)} · ${option.description}`;

}

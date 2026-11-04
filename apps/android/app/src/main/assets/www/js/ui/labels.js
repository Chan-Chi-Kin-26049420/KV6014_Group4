import { addDaysISO, enumLabel, qtyLabel, shortDateLabel, todayISO } from "../utils/format.js";

// Describe a food record so similar batches can be told apart in a list
export function foodRecordLabel(option) {

  return [
    option.name,
    qtyLabel(option.quantity, option.unit),
    option.location || "no location",
    option.is_opened ? "opened" : "unopened",
    option.food_state.toLowerCase(),
    ...(option.is_leftover ? ["leftover"] : [])
  ].join(", ");

}

export function mealOptionLabel(option) {

  return `${mealWhenLabel(option.date, option.type)}: ${option.description}`;

}

// Say when a meal is the way people do, such as "Dinner tonight" or "Lunch on Thu, 6 Nov"
export function mealWhenLabel(date, type) {

  const meal = enumLabel(type);
  const today = todayISO();

  if (date === today) {
    return type === "DINNER" ? "Dinner tonight" : `${meal} today`;
  }

  if (date === addDaysISO(today, 1)) {
    return `${meal} tomorrow`;
  }

  return `${meal} on ${shortDateLabel(date)}`;

}

import { dateTimeLabel, qtyLabel, shortDateLabel, todayISO } from "../../utils/format.js";

// When a plan is for, or when it was recorded
export function planWhenLabel(plan) {

  if (plan.status === "COMPLETED") {
    return `Recorded ${dateTimeLabel(plan.completed_at)}`;
  }

  if (!plan.shop_date) {
    return "No day set";
  }

  return plan.shop_date === todayISO() ? "Today" : shortDateLabel(plan.shop_date);

}

// The warning for food that may not need buying, in words (FR6.4)
export function checkWarning(item) {

  const check = item.check;
  const unit = item.unit;

  if (check?.warning === "ENOUGH_AT_HOME") {
    return `You already have ${qtyLabel(check.free_quantity, unit)} free at home, and no planned meal needs more.`;
  }

  if (check?.warning === "MORE_THAN_NEEDED") {
    return `Planned meals only need ${qtyLabel(check.needed_quantity, unit)} more. This buys ${qtyLabel(item.planned_quantity, unit)}.`;
  }

  return "";

}

// What the household needs and has of the food, shown under each item still to buy;
// an amount the warning already gives is not repeated
export function checkFacts(item) {

  const check = item.check;

  if (!check) {
    return [];
  }

  const facts = [];

  if (Number(check.needed_quantity) > 0 && check.warning !== "MORE_THAN_NEEDED") {
    facts.push(`Meals need ${qtyLabel(check.needed_quantity, item.unit)}`);
  }

  if (Number(check.free_quantity) > 0 && check.warning !== "ENOUGH_AT_HOME") {
    facts.push(`${qtyLabel(check.free_quantity, item.unit)} free at home`);
  }

  if (Number(check.reserved_quantity) > 0) {
    facts.push(`${qtyLabel(check.reserved_quantity, item.unit)} reserved for meals`);
  }

  return facts;

}

// What happened to an item on a recorded trip
export function boughtLabel(item) {

  if (item.status === "NOT_BOUGHT") {
    return "Not bought";
  }

  const bought = qtyLabel(item.bought_quantity, item.bought_unit);

  if (item.planned_quantity === null) {
    return `${bought}, not on the plan`;
  }

  return `${bought} of ${qtyLabel(item.planned_quantity, item.unit)} planned`;

}

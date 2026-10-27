import { MEAL_TYPES } from "../config.js";

export function todayISO() {
  return isoDate(new Date());
}

export function isoDate(date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

export function dateFromISO(value) {
  const [year, month, day] = value.split("-").map(Number);
  return new Date(year, month - 1, day);
}

export function addDaysISO(value, amount) {
  const date = dateFromISO(value);
  date.setDate(date.getDate() + amount);
  return isoDate(date);
}

export function startOfWeekISO(value) {
  const date = dateFromISO(value);
  return addDaysISO(value, -((date.getDay() + 6) % 7));
}

export function dateTimeLabel(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString(undefined, {
    day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit"
  });
}

export function addedLabel(value) {
  if (!value) return "";
  const added = new Date(value);
  if (Number.isNaN(added.getTime())) return "";
  const addedDate = isoDate(added);
  const today = todayISO();
  if (addedDate === today) return "Added today";
  if (addedDate === addDaysISO(today, -1)) return "Added yesterday";
  return `Added ${added.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" })}`;
}

export function compareMeals(first, second) {
  return first.meal_date.localeCompare(second.meal_date)
    || MEAL_TYPES.indexOf(first.meal_type) - MEAL_TYPES.indexOf(second.meal_type);
}

export function mealLabel(type) {
  return type.charAt(0) + type.slice(1).toLowerCase();
}

// Use browser's default locale
export function qtyLabel(quantity, unit) {
  const value = Number(quantity);
  const formatted = Number.isFinite(value)
    ? value.toLocaleString(undefined, { maximumFractionDigits: 2 })
    : String(quantity);
  return `${formatted} ${unit || ""}`.trim();
}

export function initials(name) {
  return String(name || "?").trim().split(/\s+/).slice(0, 2)
    .map(part => part.charAt(0).toUpperCase()).join("");
}

export function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, character => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[character]));
}

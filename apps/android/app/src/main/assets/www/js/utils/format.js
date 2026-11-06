// Dates use the device's local calendar day in YYYY-MM-DD form
export function todayISO() {

  return isoDate(new Date());

}

// The local calendar day of a timestamp from the backend
export function localDateISO(value) {

  return isoDate(new Date(value));

}

function isoDate(date) {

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

export function shortDateLabel(value) {

  return dateFromISO(value).toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" });

}

export function dateTimeLabel(value) {

  const date = parseDate(value);
  if (!date) {
    return "";
  }

  return date.toLocaleString(undefined, {
    day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit"
  });

}

export function addedLabel(value) {

  const added = parseDate(value);
  if (!added) {
    return "";
  }

  const addedDate = isoDate(added);
  const today = todayISO();

  if (addedDate === today) {
    return "Added today";
  }
  if (addedDate === addDaysISO(today, -1)) {
    return "Added yesterday";
  }

  return `Added ${added.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" })}`;

}

// Missing or invalid timestamps give null
function parseDate(value) {

  const date = value ? new Date(value) : null;
  return date && !Number.isNaN(date.getTime()) ? date : null;

}

// Turn database values such as "BREAKFAST" or "COOKED" into "Breakfast" or "Cooked"
export function enumLabel(value) {

  return value.charAt(0) + value.slice(1).toLowerCase().replaceAll("_", " ");

}

// Use browser's default locale
export function qtyLabel(quantity, unit) {

  const value = Number(quantity);
  const formatted = Number.isFinite(value)
    ? value.toLocaleString(undefined, { maximumFractionDigits: 2 })
    : String(quantity);

  return `${formatted} ${unit || ""}`.trim();

}

export function plural(count, word) {

  return `${count} ${word}${count === 1 ? "" : "s"}`;

}

export function initials(name) {

  return String(name || "?").trim().split(/\s+/).slice(0, 2)
    .map(part => part.charAt(0).toUpperCase()).join("");

}

export function escapeHtml(value) {

  return String(value ?? "").replace(/[&<>"']/g, character => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[character]));

}

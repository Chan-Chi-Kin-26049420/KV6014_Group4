export function todayISO() {
  const date = new Date();
  return `${date.getFullYear()}
          -${String(date.getMonth() + 1).padStart(2, "0")}
          -${String(date.getDate()).padStart(2, "0")}`;
}

export function mealLabel(type) {
  return type.charAt(0) + type.slice(1).toLowerCase();
}

// Use browser's default locale
export function qtyLabel(quantity, unit) {
  return `${Number(quantity).toLocaleString(undefined, { maximumFractionDigits: 2 })} ${unit}`;
}

export function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, character => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[character]));
}

import { enumLabel, escapeHtml } from "../utils/format.js";

// Text, number and date inputs; options suggest values while still allowing custom input
export function inputField(label, { id, name, value = "", type = "text", required = false, options = [], attributes = "", after = "" }) {

  const listId = options.length ? `${id}-options` : "";

  return `
    <div class="field">
      <label for="${id}">${escapeHtml(label)}</label>
      <input id="${id}" ${name ? `name="${name}"` : ""} type="${type}" value="${escapeHtml(value ?? "")}" ${required ? "required" : ""} ${listId ? `list="${listId}"` : ""} ${attributes}>
      ${listId ? `<datalist id="${listId}">${options.map(option => `<option value="${escapeHtml(option)}"></option>`).join("")}</datalist>` : ""}
      ${after}
    </div>`;

}

export function textAreaField(label, { id, name, value = "", required = false, attributes = "" }) {

  return `
    <div class="field">
      <label for="${id}">${escapeHtml(label)}</label>
      <textarea id="${id}" ${name ? `name="${name}"` : ""} ${required ? "required" : ""} ${attributes}>${escapeHtml(value ?? "")}</textarea>
    </div>`;

}

// Options are database values such as "NOT_ATTENDING", or [value, label] pairs for other labels
// A placeholder adds an empty first choice
export function selectField(label, { id, name, value = "", options, placeholder = "", required = false, attributes = "" }) {

  const pairs = options.map(option => Array.isArray(option) ? option : [option, enumLabel(option)]);
  const choices = placeholder ? [["", placeholder], ...pairs] : pairs;

  return `
    <div class="field">
      <label for="${id}">${escapeHtml(label)}</label>
      <select id="${id}" ${name ? `name="${name}"` : ""} ${required ? "required" : ""} ${attributes}>
        ${choices.map(([key, text]) => `<option value="${escapeHtml(key)}" ${String(value) === String(key) ? "selected" : ""}>${escapeHtml(text)}</option>`).join("")}
      </select>
    </div>`;

}

export function checkField(label, { name, checked = false }) {

  return `<label class="check-row"><input name="${name}" type="checkbox" ${checked ? "checked" : ""}> ${escapeHtml(label)}</label>`;

}

// Hidden until submitForm shows a failure message
export function formError(spacing = "mt12", id = "") {

  return `<p class="error ${spacing}" role="alert" ${id ? `id="${id}"` : ""} hidden></p>`;

}

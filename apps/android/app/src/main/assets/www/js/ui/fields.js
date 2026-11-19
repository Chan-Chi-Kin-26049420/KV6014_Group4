import { enumLabel, escapeHtml } from "../utils/format.js";
import { choiceDropdown, textDropdown } from "./dropdowns.js";

export function inputField(label, { id, name, value = "", type = "text", required = false, options = [], attributes = "" }) {

  if (options.length) {
    return textDropdown(label, { id, name, value, type, required, options, attributes });
  }

  return `
    <div class="field">
      <label for="${id}">${escapeHtml(label)}</label>
      <input id="${id}" ${name ? `name="${name}"` : ""} type="${type}" value="${escapeHtml(value ?? "")}" ${required ? "required" : ""} ${attributes}>
    </div>`;

}

export function textAreaField(label, { id, name, value = "", required = false, attributes = "" }) {

  return `
    <div class="field">
      <label for="${id}">${escapeHtml(label)}</label>
      <textarea id="${id}" ${name ? `name="${name}"` : ""} ${required ? "required" : ""} ${attributes}>${escapeHtml(value ?? "")}</textarea>
    </div>`;

}

export function selectField(label, { id, name, value = "", options, placeholder = "", required = false, attributes = "" }) {

  const pairs = options.map(option => Array.isArray(option) ? option : [option, enumLabel(option)]);
  const choices = placeholder && !required ? [["", placeholder], ...pairs] : pairs;

  if (choices.length > 2) {
    return choiceDropdown(label, { id, name, value, choices, attributes });
  }

  const group = name || id;
  const selected = choices.some(([key]) => String(key) === String(value ?? "")) ? String(value ?? "") : String(choices[0]?.[0] ?? "");

  return `
    <fieldset class="field choice" id="${id}">
      <legend>${escapeHtml(label)}</legend>
      <div class="choice-options">
        ${choices.map(([key, text]) => `
          <label class="choice-option">
            <input type="radio" name="${group}" value="${escapeHtml(key)}" ${String(key) === selected ? "checked" : ""} ${required ? "required" : ""} ${attributes}>
            <span>${escapeHtml(text)}</span>
          </label>`).join("")}
      </div>
    </fieldset>`;

}

export function checkField(label, { name, checked = false, value = "on" }) {

  return `
    <label class="switch-row">
      <span>${escapeHtml(label)}</span>
      <input name="${name}" type="checkbox" role="switch" value="${escapeHtml(value)}" ${checked ? "checked" : ""}>
      <span class="switch" aria-hidden="true"></span>
    </label>`;

}

export function formError(spacing = "mt12", id = "") {

  return `<p class="error ${spacing}" role="alert" ${id ? `id="${id}"` : ""} hidden></p>`;

}

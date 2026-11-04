import { ICONS } from "./assets.js";
import { escapeHtml } from "../utils/format.js";

// Our own drop-downs, drawn in the page so they match the app instead of the phone's system picker
// A text drop-down suggests values while allowing any typed value; a choice drop-down picks one option

// Text field with a list of matching suggestions under it
export function textDropdown(label, { id, name, value = "", type = "text", required = false, options, attributes = "" }) {

  return `
    <div class="field dropdown" data-dropdown="text">
      <label for="${id}">${escapeHtml(label)}</label>
      <input id="${id}" ${name ? `name="${name}"` : ""} type="${type}" value="${escapeHtml(value ?? "")}" ${required ? "required" : ""}
        role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="${id}-list" autocomplete="off" ${attributes}>
      ${optionList(id, options.map(option => [option, option]), null)}
      <p class="hint">Choose from the list or type your own.</p>
    </div>`;

}

// A button showing the chosen option; the value lives in a hidden input so forms read it as usual
export function choiceDropdown(label, { id, name, value, choices, attributes = "" }) {

  const selected = choices.find(([key]) => String(key) === String(value ?? "")) || choices[0];

  return `
    <div class="field dropdown" data-dropdown="choice">
      <span class="field-label" id="${id}-label">${escapeHtml(label)}</span>
      <input type="hidden" id="${id}" ${name ? `name="${name}"` : ""} value="${escapeHtml(selected?.[0] ?? "")}" ${attributes}>
      <button class="dropdown-button" type="button" id="${id}-button" aria-haspopup="listbox" aria-expanded="false" aria-controls="${id}-list" aria-labelledby="${id}-label ${id}-button">
        <span class="dropdown-value">${escapeHtml(selected?.[1] ?? "")}</span>${ICONS.chevronDown}
      </button>
      ${optionList(id, choices, selected?.[0])}
    </div>`;

}

function optionList(id, choices, selected) {

  return `
    <ul class="dropdown-list" id="${id}-list" role="listbox" hidden>
      ${choices.map(([key, text], index) => `<li id="${id}-option-${index}" role="option" data-value="${escapeHtml(key)}" aria-selected="${selected !== null && String(key) === String(selected)}">${escapeHtml(text)}</li>`).join("")}
    </ul>`;

}

// Behaviour, registered once for the whole app

export function initDropdowns(root) {

  root.addEventListener("click", onClick);
  root.addEventListener("focusin", onFocusIn);
  root.addEventListener("input", onInput);
  root.addEventListener("keydown", onKeyDown);

}

function onClick(event) {

  const option = event.target.closest('.dropdown [role="option"]');
  const button = event.target.closest(".dropdown-button");

  if (option) {
    choose(option.closest(".dropdown"), option);
    return;
  }

  if (button) {
    const dropdown = button.closest(".dropdown");
    if (isOpen(dropdown)) {
      close(dropdown);
    } else {
      open(dropdown);
    }
    return;
  }

  closeAll(event.target.closest(".dropdown"));

}

// Typing fields open their suggestions on focus; moving focus elsewhere closes other lists
function onFocusIn(event) {

  closeAll(event.target.closest(".dropdown"));

  if (event.target.matches('[data-dropdown="text"] input')) {
    open(event.target.closest(".dropdown"));
  }

}

function onInput(event) {

  // Typing narrows the list; filling the field from the list does not reopen it
  if (event.target.matches('[data-dropdown="text"] input') && !event.target.dataset.choosing) {
    open(event.target.closest(".dropdown"));
  }

}

function onKeyDown(event) {

  const dropdown = event.target.closest(".dropdown");

  if (!dropdown) {
    return;
  }

  const options = visibleOptions(dropdown);
  const active = dropdown.querySelector('[role="option"].active');
  const index = options.indexOf(active);

  if (event.key === "ArrowDown" || event.key === "ArrowUp") {

    event.preventDefault();

    if (!isOpen(dropdown)) {
      open(dropdown);
      return;
    }

    const next = options[event.key === "ArrowDown" ? Math.min(index + 1, options.length - 1) : Math.max(index - 1, 0)];
    highlight(dropdown, next);

  } else if (event.key === "Enter" && isOpen(dropdown) && active) {

    event.preventDefault();
    choose(dropdown, active);

  } else if (event.key === "Escape" && isOpen(dropdown)) {

    event.preventDefault();
    close(dropdown);

  }

}

function open(dropdown) {

  const list = dropdown.querySelector(".dropdown-list");

  // A text drop-down shows only the options containing what has been typed
  if (dropdown.dataset.dropdown === "text") {

    const query = dropdown.querySelector("input").value.trim().toLowerCase();

    for (const option of list.querySelectorAll('[role="option"]')) {
      option.hidden = !option.dataset.value.toLowerCase().includes(query);
    }

  }

  const hasOptions = visibleOptions(dropdown).length > 0;
  list.hidden = !hasOptions;
  trigger(dropdown).setAttribute("aria-expanded", String(hasOptions));
  highlight(dropdown, dropdown.querySelector('[role="option"][aria-selected="true"]:not([hidden])'));

}

function close(dropdown) {

  dropdown.querySelector(".dropdown-list").hidden = true;
  trigger(dropdown).setAttribute("aria-expanded", "false");
  highlight(dropdown, null);

}

function closeAll(except) {

  document.querySelectorAll(".dropdown").forEach(dropdown => {
    if (dropdown !== except && isOpen(dropdown)) {
      close(dropdown);
    }
  });

}

// Fill the field and tell the form, as if the user had typed or picked it
function choose(dropdown, option) {

  const value = option.dataset.value;
  const input = dropdown.querySelector("input");

  input.value = value;
  dropdown.querySelectorAll('[role="option"]').forEach(item => item.setAttribute("aria-selected", String(item === option)));

  if (dropdown.dataset.dropdown === "choice") {
    dropdown.querySelector(".dropdown-value").textContent = option.textContent;
  }

  input.dataset.choosing = "true";
  input.dispatchEvent(new Event("input", { bubbles: true }));
  input.dispatchEvent(new Event("change", { bubbles: true }));
  delete input.dataset.choosing;

  close(dropdown);
  trigger(dropdown).focus();

}

function highlight(dropdown, option) {

  dropdown.querySelectorAll('[role="option"].active').forEach(item => item.classList.remove("active"));

  if (option) {
    option.classList.add("active");
    option.scrollIntoView({ block: "nearest" });
    trigger(dropdown).setAttribute("aria-activedescendant", option.id);
  } else {
    trigger(dropdown).removeAttribute("aria-activedescendant");
  }

}

function trigger(dropdown) {

  return dropdown.querySelector(".dropdown-button") || dropdown.querySelector("input");

}

function isOpen(dropdown) {

  return !dropdown.querySelector(".dropdown-list").hidden;

}

function visibleOptions(dropdown) {

  return [...dropdown.querySelectorAll('[role="option"]:not([hidden])')];

}

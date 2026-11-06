import { escapeHtml } from "../utils/format.js";
import { $ } from "./dom.js";
import { formError } from "./fields.js";
import { submitForm } from "./forms.js";

// A card that asks once more before its action runs; the question is HTML
export function confirmCard(id, { text, action, question, keep, confirm }) {

  return `
    <div class="card" id="${id}">
      <p class="muted">${escapeHtml(text)}</p>
      <button class="btn btn-outline mt12" type="button" data-confirm-step="ask">${escapeHtml(action)}</button>
      <div class="confirm-step mt12" hidden>
        <p>${question}</p>
        <div class="idea-actions">
          <button class="btn btn-soft" type="button" data-confirm-step="keep">${escapeHtml(keep)}</button>
          <button class="btn btn-danger" type="button" data-confirm-step="confirm">${escapeHtml(confirm)}</button>
        </div>
      </div>
      ${formError()}
    </div>`;

}

export function bindConfirmCard(id, operation) {

  const section = $(`#${id}`);
  const ask = section.querySelector('[data-confirm-step="ask"]');
  const step = section.querySelector(".confirm-step");
  const button = section.querySelector('[data-confirm-step="confirm"]');

  ask.onclick = () => {
    ask.hidden = true;
    step.hidden = false;
  };

  section.querySelector('[data-confirm-step="keep"]').onclick = () => {
    step.hidden = true;
    ask.hidden = false;
  };

  button.onclick = () => submitForm(button, operation, section.querySelector(".error"));

}

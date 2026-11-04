import { topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { paint } from "../../ui/screen.js";
import { plural } from "../../utils/format.js";
import { checkChanges, confirmChanges, showDraft } from "./actions.js";
import { changeFields, readChangeFields } from "./change-fields.js";
import { bindDraftExits } from "./chat.js";
import { removeChange } from "./draft.js";

export function renderUpdateReview(draft) {

  const count = draft.changes.length;

  paint(`
    ${topbar("Review changes")}
    <p class="muted mb16">Check each change and correct any mistakes. Nothing is saved until you confirm.</p>

    <form id="update-review">
      <fieldset class="update-fields" ${draft.pending ? "disabled" : ""}>
        ${draft.changes.map((change, index) => changeFields(change, index, draft.review, draft.calculations[index], draft.shortages[index])).join("")}
        ${count ? "" : '<p class="card muted">No changes to save. Revise your update to try again.</p>'}
        ${formError("mt16")}
        <p class="muted mt16" id="review-needed" ${draft.needsReview ? "" : "hidden"}>Check your edits to refresh the quantities and record details before confirming.</p>
        <button class="btn btn-primary mt16" type="submit" ${count ? "" : "disabled"}>${draft.needsReview ? "Check changes" : `Confirm and save ${plural(count, "change")}`}</button>
        <button class="btn btn-outline mt12" type="button" id="revise-update">Revise written update</button>
        <button class="btn btn-text mt8" type="button" id="cancel-update">Cancel update</button>
      </fieldset>
      <p class="muted mt16" role="status" ${draft.pending ? "" : "hidden"}>Saving your changes…</p>
    </form>`);

  bindReview(draft);

}

function bindReview(draft) {

  const form = $("#update-review");

  // Any edit hides results that no longer match and asks for a recheck before saving
  form.oninput = event => {

    draft.changes = readChangeFields(form, draft.changes);

    const section = event.target.closest("[data-change]");
    if (section) {
      hideOutdatedDetails(draft, section, event.target);
    }

    draft.needsReview = true;
    $("#review-needed").hidden = false;
    form.querySelector('[type="submit"]').textContent = "Check changes";

  };

  form.querySelectorAll("[data-remove-change]").forEach(button => {
    button.onclick = () => {
      draft.changes = readChangeFields(form, draft.changes);
      removeChange(draft, Number(button.dataset.removeChange));
      showDraft(draft);
    };
  });

  bindDraftExits(draft);

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      draft.changes = readChangeFields(form, draft.changes);
      setPending(form, draft, draft.needsReview ? "Checking your changes…" : "Saving your changes…");

      try {
        if (draft.needsReview) {
          await checkChanges(draft);
        } else {
          await confirmChanges(draft);
        }
      } finally {
        setPending(form, draft, "");
      }

      showDraft(draft);

    });

  };

}

function hideOutdatedDetails(draft, section, input) {

  const field = input.dataset.field;

  // A typed quantity replaces any fraction or "all" calculation
  if (field === "quantity") {
    draft.calculations[Number(section.dataset.change)] = null;
  }

  for (const selector of ["[data-calculation]", "[data-shortage]"]) {
    const element = section.querySelector(selector);
    if (element) {
      element.hidden = true;
    }
  }

  const description = section.querySelector("[data-record-description]");
  if (description && ["storage_id", "meal_id"].includes(field)) {
    description.hidden = true;
  }

  // Show the unit of the newly selected food record
  if (field === "storage_id") {
    const storage = draft.review.food_options.find(option => option.storage_id === input.value);
    const quantity = section.querySelector('[data-field="quantity"]');
    if (quantity) {
      section.querySelector(`label[for="${quantity.id}"]`).textContent = `Quantity (${storage?.unit || "stored unit"})`;
    }
  }

}

// An empty message ends the pending state
function setPending(form, draft, message) {

  const status = form.querySelector('[role="status"]');

  draft.pending = Boolean(message);
  form.querySelector("fieldset").disabled = draft.pending;
  status.hidden = !draft.pending;
  if (message) {
    status.textContent = message;
  }

}

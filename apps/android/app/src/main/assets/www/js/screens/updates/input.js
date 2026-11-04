import { topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";
import { requestInterpretation } from "./actions.js";

export function renderUpdateInput(draft) {

  paint(`
    ${topbar("Write an update")}
    <section class="mini-hero">
      <h2>Several changes, one update.</h2>
      <p class="muted">Describe food you bought, used or changed, a new meal, or whether you will eat at home.</p>
    </section>

    <form id="update-input">
      <fieldset class="update-fields" ${draft.pending ? "disabled" : ""}>
        <div class="field">
          <label for="update-text">What has changed?</label>
          <textarea id="update-text" maxlength="4000" required placeholder="I bought 500 g rice and opened the milk.">${escapeHtml(draft.text)}</textarea>
        </div>
        <p class="muted mb16">AI Helper uses your text and a short list of your household's food and meals to suggest changes. Nothing is saved until you review and confirm.</p>
        ${formError("")}
        <button class="btn btn-primary" type="submit">Review suggested changes</button>
      </fieldset>
      <p class="muted mt16" role="status" ${draft.pending ? "" : "hidden"}>Preparing your changes… This can take a few minutes.</p>
    </form>`);

  const form = $("#update-input");

  // Keep the text in the draft so it survives leaving and returning to this screen
  form.querySelector("textarea").oninput = event => draft.text = event.target.value;

  form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, () => requestInterpretation(draft, draft.clarifications));
  };

}

import { topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { paint } from "../../ui/screen.js";
import { foodRecordLabel, mealOptionLabel } from "../../ui/labels.js";
import { escapeHtml } from "../../utils/format.js";
import { requestInterpretation } from "./actions.js";
import { bindDraftExits, updateConversation } from "./chat.js";

// The backend accepts at most 50 answered questions in one update
const MAX_CLARIFICATIONS = 50;

export function renderUpdateQuestions(draft) {

  const questions = draft.review.questions;
  const records = recordOptions(draft.review);

  paint(`
    ${topbar("AI Helper")}
    ${updateConversation(draft)}

    <form id="update-clarification">
      <fieldset class="update-fields" ${draft.pending ? "disabled" : ""}>
        ${questions.map((question, index) => answerFields(draft, question, index, records)).join("")}
        <p class="muted mb16">Your answers will be used with the original update. Nothing will be saved until you review and confirm.</p>
        ${formError("")}
        <button class="btn btn-primary" type="submit">Continue</button>
        <button class="btn btn-outline mt12" type="button" id="revise-update">Revise written update</button>
        <button class="btn btn-text mt8" type="button" id="cancel-update">Cancel update</button>
      </fieldset>
      <p class="muted mt16" role="status" ${draft.pending ? "" : "hidden"}>Checking your answers…</p>
    </form>`);

  bindQuestions(draft, records);

}

// Let the user point to a food or meal record instead of describing it
function recordOptions(review) {

  return [
    ...review.food_options.map(option => ({ value: `food:${option.storage_id}`, label: foodRecordLabel(option) })),
    ...review.meal_options.map(option => ({ value: `meal:${option.meal_id}`, label: mealOptionLabel(option) }))
  ];

}

function answerFields(draft, question, index, records) {

  const label = draft.review.questions.length > 1 ? `Reply ${index + 1}` : "Your reply";

  return `
    <section class="card mb16">
      <div class="field">
        <label for="answer-${index}">${label}</label>
        <textarea id="answer-${index}" aria-label="${escapeHtml(question)}" data-answer="${index}" maxlength="1000" required>${escapeHtml(draft.answers[index] || "")}</textarea>
      </div>
      ${records.length ? `
        <div class="field">
          <label for="answer-record-${index}">Choose a record (optional)</label>
          <select id="answer-record-${index}" data-answer-record="${index}">
            <option value="">No record selected</option>
            ${records.map(option => `<option value="${escapeHtml(option.value)}" ${draft.answerRecords[index] === option.value ? "selected" : ""}>${escapeHtml(option.label)}</option>`).join("")}
          </select>
        </div>` : ""}
    </section>`;

}

function bindQuestions(draft, records) {

  const form = $("#update-clarification");

  form.oninput = event => {

    if (event.target.hasAttribute("data-answer")) {
      draft.answers[Number(event.target.dataset.answer)] = event.target.value;
    }

    if (event.target.hasAttribute("data-answer-record")) {

      const index = Number(event.target.dataset.answerRecord);
      const previous = records.find(option => option.value === draft.answerRecords[index]);
      const option = records.find(option => option.value === event.target.value);

      draft.answerRecords[index] = event.target.value;

      // Fill the reply with the record name unless the user has typed their own reply
      if (option && (!draft.answers[index]?.trim() || draft.answers[index] === previous?.label)) {
        draft.answers[index] = option.label;
        form.querySelector(`#answer-${index}`).value = option.label;
      }

    }

  };

  bindDraftExits(draft);

  form.onsubmit = event => {

    event.preventDefault();

    submitForm(form, async () => {

      const clarifications = [...draft.clarifications, ...readAnswers(draft, form)];
      if (clarifications.length > MAX_CLARIFICATIONS) {
        throw new Error("Please revise your written update to include the details gathered so far.");
      }

      await requestInterpretation(draft, clarifications);

    });

  };

}

function readAnswers(draft, form) {

  return draft.review.questions.map((question, index) => {

    const answer = { question, answer: form.querySelector(`#answer-${index}`).value.trim() };
    const [type, id] = (draft.answerRecords[index] || "").split(":");

    if (type === "food") {
      answer.selected_storage_id = id;
    }
    if (type === "meal") {
      answer.selected_meal_id = id;
    }

    return answer;

  });

}

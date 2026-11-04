import { topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";
import { requestInterpretation } from "./actions.js";
import { bindComposer, bindDraftExits, composer, draftExits, updateConversation } from "./chat.js";

// The backend accepts at most 50 answered questions in one update
const MAX_CLARIFICATIONS = 50;

// One question is answered in the chat's message box; several get a reply field each
export function renderUpdateQuestions(draft) {

  const questions = draft.review.questions;

  if (questions.length === 1) {

    paint(`
      ${topbar("AI Helper")}
      <div class="helper-chat with-composer" role="log" aria-label="Conversation with AI Helper">${updateConversation(draft)}${draftExits()}</div>
      ${composer("update-answer", { value: draft.answers[0] || "", placeholder: "Type your answer", disabled: draft.pending })}`);

    bindDraftExits(draft);
    bindComposer("update-answer", value => draft.answers[0] = value, answer => sendAnswers(draft, [answer]));
    return;

  }

  paint(`
    ${topbar("AI Helper")}
    ${updateConversation(draft)}

    <form id="update-clarification">
      <fieldset class="update-fields" ${draft.pending ? "disabled" : ""}>
        ${questions.map((question, index) => answerField(draft, question, index)).join("")}
        ${formError("")}
        <button class="btn btn-primary" type="submit">Send answers</button>
      </fieldset>
    </form>
    ${draftExits()}`);

  bindDraftExits(draft);

  const form = $("#update-clarification");

  form.oninput = event => {
    if (event.target.hasAttribute("data-answer")) {
      draft.answers[Number(event.target.dataset.answer)] = event.target.value;
    }
  };

  form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, () => sendAnswers(draft, questions.map((question, index) => form.querySelector(`#answer-${index}`).value.trim())));
  };

}

function answerField(draft, question, index) {

  return `
    <section class="card mb16">
      <div class="field">
        <label for="answer-${index}">${escapeHtml(question)}</label>
        <textarea id="answer-${index}" data-answer="${index}" maxlength="1000" required>${escapeHtml(draft.answers[index] || "")}</textarea>
      </div>
    </section>`;

}

// Answers go back with the original update and every earlier answer
async function sendAnswers(draft, answers) {

  const clarifications = [
    ...draft.clarifications,
    ...draft.review.questions.map((question, index) => ({ question, answer: answers[index] }))
  ];

  if (clarifications.length > MAX_CLARIFICATIONS) {
    throw new Error("Please start again and include the details gathered so far in one message.");
  }

  await requestInterpretation(draft, clarifications);

}

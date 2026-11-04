import { topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { submitForm } from "../../ui/forms.js";
import { paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";
import { discardReview, requestInterpretation } from "./actions.js";

// Loading, translating, failed or empty interpretation
export function renderUpdateChat(draft) {

  paint(`
    ${topbar("AI Helper")}
    ${updateConversation(draft)}
    ${draft.chatStatus === "error" ? '<form id="retry-update"><button class="btn btn-primary" type="submit">Try again</button></form>' : ""}
    ${draft.pending ? "" : `
      <button class="btn btn-outline mt12" type="button" id="revise-update">Revise written update</button>
      <button class="btn btn-text mt8" type="button" id="cancel-update">Cancel update</button>`}`);

  if (!draft.pending) {
    bindDraftExits(draft);
  }

  const retry = $("#retry-update");
  if (retry) {
    retry.onsubmit = event => {
      event.preventDefault();
      submitForm(retry, () => requestInterpretation(draft, draft.requestedClarifications));
    };
  }

}

export function bindDraftExits(draft) {

  $("#revise-update").onclick = () => discardReview(draft, false);
  $("#cancel-update").onclick = () => discardReview(draft, true);

}

export function updateConversation(draft) {

  let messages = message("user", draft.text);

  for (const answer of draft.requestedClarifications) {
    messages += message("assistant", answer.question) + message("user", answer.answer);
  }

  if (draft.chatStatus === "loading") {
    messages += `
      <div class="helper-message helper-message-ai">
        <strong>AI Helper</strong>
        <div role="status"><p>Working on your update...</p><span class="helper-typing" aria-hidden="true"><span></span><span></span><span></span></span></div>
      </div>`;
  } else if (draft.chatStatus === "translating") {
    messages += `<div class="helper-message helper-message-ai"><strong>AI Helper</strong><p role="status">Translating into updates ...</p></div>`;
  } else if (draft.chatStatus === "questions") {
    messages += draft.review.questions.map(question => message("assistant", question)).join("");
  } else if (draft.chatStatus === "error") {
    messages += `<div class="helper-message helper-message-ai"><strong>AI Helper</strong><p role="alert">${escapeHtml(draft.chatError)}</p></div>`;
  } else if (draft.chatStatus === "empty") {
    messages += message("assistant", "There are no updates to review. You can revise your message and try again.");
  }

  return `<div class="helper-chat" role="log" aria-label="Conversation with AI Helper" aria-live="polite">${messages}</div>`;

}

function message(role, text) {

  return `<div class="helper-message ${role === "user" ? "helper-message-user" : "helper-message-ai"}"><strong>${role === "user" ? "You" : "AI Helper"}</strong><p>${escapeHtml(text)}</p></div>`;

}

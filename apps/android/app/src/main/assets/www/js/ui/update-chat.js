import { escapeHtml } from "../utils/format.js";

function message(role, text) {

  return `<div class="helper-message ${role === "user" ? "helper-message-user" : "helper-message-ai"}"><strong>${role === "user" ? "You" : "AI Helper"}</strong><p>${escapeHtml(text)}</p></div>`;

}

export function updateConversation(draft) {

  let messages = message("user", draft.text);
  for (const answer of [...draft.clarifications, ...draft.pendingAnswers]) {
    messages += message("assistant", answer.question) + message("user", answer.answer);
  }

  if (draft.chatStatus === "loading") {
    messages += `<div class="helper-message helper-message-ai"><strong>AI Helper</strong><div role="status"><p>Working on your update...</p><span class="helper-typing" aria-hidden="true"><span></span><span></span><span></span></span></div></div>`;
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

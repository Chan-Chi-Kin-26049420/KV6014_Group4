import { route } from "../../data/state.js";
import { hideTabbar } from "../../ui/components.js";
import { renderUpdateChat } from "./chat.js";
import { startDraft } from "./draft.js";
import { renderUpdateInput } from "./input.js";
import { renderUpdateQuestions } from "./questions.js";
import { renderSaveUncertain, renderUpdateSaved } from "./result.js";
import { renderUpdateReview } from "./review.js";

// Written update flow: write, chat with AI Helper, answer questions, review, then save
export function renderUpdates() {

  drawDraft(startDraft(route.params.text || ""));

}

// Each step redraws the same draft without navigating, which would start a new one
export function drawDraft(draft) {

  hideTabbar();

  if (draft.saveUncertain) {
    return renderSaveUncertain(draft);
  }
  if (draft.saved) {
    return renderUpdateSaved(draft);
  }
  if (draft.chatStatus && draft.chatStatus !== "questions") {
    return renderUpdateChat(draft);
  }
  if (!draft.review) {
    return renderUpdateInput(draft);
  }
  if (draft.review.questions.length) {
    return renderUpdateQuestions(draft);
  }

  renderUpdateReview(draft);

}

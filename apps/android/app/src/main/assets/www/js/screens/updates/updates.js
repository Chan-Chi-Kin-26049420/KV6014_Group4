import { route } from "../../data/state.js";
import { hideTabbar } from "../../ui/components.js";
import { renderUpdateChat } from "./chat.js";
import { resumeDraft, startDraft } from "./draft.js";
import { renderUpdateInput } from "./input.js";
import { renderUpdateQuestions } from "./questions.js";
import { renderSaveUncertain, renderUpdateSaved } from "./result.js";
import { renderUpdateReview } from "./review.js";

export function renderUpdates() {

  const text = route.params.text || "";
  drawDraft(text ? startDraft(text) : (resumeDraft() || startDraft()));

}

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

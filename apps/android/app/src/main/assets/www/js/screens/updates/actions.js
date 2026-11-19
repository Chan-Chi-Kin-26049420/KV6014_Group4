import { confirmUpdateChanges, interpretUpdate, reviewUpdateChanges } from "../../services/updates.js";
import { screenElement } from "../../ui/dom.js";
import { goBack } from "../../ui/navigation.js";
import { drawDraft } from "./updates.js";
import { acceptReview, changesForReview, clearDraft, isCurrentDraft, resetConversation } from "./draft.js";

export function showDraft(draft) {

  if (!isCurrentDraft(draft)) {
    return;
  }

  drawDraft(draft);
  screenElement.scrollTop = 0;

  if (draft.chatStatus) {
    requestAnimationFrame(() => {
      if (isCurrentDraft(draft) && draft.chatStatus) {
        screenElement.querySelector(".helper-message:last-child")?.scrollIntoView({ block: "nearest", behavior: "instant" });
      }
    });
  }

}

export async function requestInterpretation(draft, clarifications) {

  if (draft.pending || !isCurrentDraft(draft)) {
    return;
  }

  draft.pending = true;
  draft.chatStatus = "loading";
  draft.chatError = "";
  draft.requestedClarifications = clarifications;
  showDraft(draft);

  try {

    const review = await interpretUpdate(draft.text.trim(), clarifications, draft.localDate);
    if (!isCurrentDraft(draft)) {
      return;
    }

    draft.clarifications = clarifications;
    acceptReview(draft, review);

    if (review.questions.length) {
      draft.chatStatus = "questions";
    } else if (review.changes.length) {

      draft.chatStatus = "translating";
      showDraft(draft);
      await new Promise(resolve => setTimeout(resolve, 1000));
      if (!isCurrentDraft(draft)) {
        return;
      }
      draft.chatStatus = null;

    } else {
      draft.chatStatus = "empty";
    }

  } catch (error) {

    if (!isCurrentDraft(draft)) {
      return;
    }
    draft.chatError = error.message;
    draft.chatStatus = "error";

  } finally {
    draft.pending = false;
    showDraft(draft);
  }

}

export async function checkChanges(draft) {

  const review = await reviewUpdateChanges(changesForReview(draft), draft.localDate);
  if (!isCurrentDraft(draft)) {
    return;
  }

  if (review.questions.length) {
    throw new Error(`${review.questions.join(" ")} Edit the quantity above, then check again.`);
  }

  acceptReview(draft, review);

}

export async function confirmChanges(draft) {

  try {

    const saved = await confirmUpdateChanges(draft.changes, draft.review.snapshots, draft.localDate);
    if (!isCurrentDraft(draft)) {
      return;
    }

    draft.saved = saved;

  } catch (error) {

    if (error.status && error.status < 500) {
      throw error;
    }

    draft.saveUncertain = true;

  }

}

export function discardReview(draft, returnHome) {

  if (draft.pending || !isCurrentDraft(draft)) {
    return;
  }

  resetConversation(draft);

  if (returnHome) {
    clearDraft();
    goBack();
  } else {
    showDraft(draft);
  }

}

export function finishUpdate(draft) {

  if (!isCurrentDraft(draft)) {
    return;
  }

  clearDraft();
  goBack();

}

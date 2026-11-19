import { route, state } from "../../data/state.js";
import { todayISO } from "../../utils/format.js";

let openDraft = null;

function createDraft(text = "") {

  return {

    // Who the draft belongs
    userId: state.user.user_id,
    householdId: state.household.household_id,

    // Written update
    text,
    localDate: todayISO(),

    // Conversation: answered questions, the latest request, and replies still being typed
    clarifications: [],
    requestedClarifications: [],
    answers: [],
    chatStatus: null,
    chatError: "",

    // A receipt photo being read into the message box: null, "reading", "read" or "error"
    receiptStatus: null,
    receiptCount: 0,
    receiptError: "",

    // Suggested changes being reviewed and edited
    review: null,
    changes: [],
    calculations: [],
    shortages: [],
    needsReview: false,

    // Request and save result
    pending: false,
    saved: null,
    saveUncertain: false
  };

}

export function startDraft(text = "") {

  openDraft = createDraft(text);
  return openDraft;

}

export function resumeDraft() {

  if (!openDraft || openDraft.saved || openDraft.userId !== state.user.user_id || openDraft.householdId !== state.household.household_id) {
    return null;
  }

  return openDraft;

}

export function isCurrentDraft(draft) {

  return openDraft === draft && route.name === "updates";

}

export function clearDraft() {

  openDraft = null;

}

export function acceptReview(draft, review) {

  draft.review = review;
  draft.changes = review.changes;
  draft.calculations = review.calculations;
  draft.shortages = review.shortages;
  draft.answers = [];
  draft.needsReview = false;

}

export function resetConversation(draft) {

  Object.assign(draft, {
    review: null,
    changes: [],
    calculations: [],
    shortages: [],
    needsReview: false,
    clarifications: [],
    requestedClarifications: [],
    answers: [],
    chatStatus: null,
    chatError: "",
    receiptStatus: null,
    receiptCount: 0,
    receiptError: ""
  });

}

export function removeChange(draft, index) {

  draft.changes.splice(index, 1);
  draft.calculations.splice(index, 1);
  draft.shortages.splice(index, 1);
  draft.needsReview = true;

}

export function changesForReview(draft) {

  const changes = structuredClone(draft.changes);

  changes.forEach((change, index) => {
    const calculation = draft.calculations[index];
    if (!calculation) {
      return;
    }
    change.quantity_mode = calculation.quantity_mode;
    if (calculation.quantity_mode === "all") {
      delete change.quantity;
    } else {
      change.quantity = calculation.fraction;
    }
  });

  return changes;

}

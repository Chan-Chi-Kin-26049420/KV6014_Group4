import { route, state, ui } from "../data/state.js";
import { confirmUpdateChanges, interpretUpdate, refreshUpdatedHousehold, reviewUpdateChanges } from "../services/updates.js";
import { topbar } from "../ui/components.js";
import { $, screenElement, tabbarElement } from "../ui/dom.js";
import { submitForm } from "../ui/forms.js";
import { go } from "../ui/navigation.js";
import { changeFields, readChangeFields } from "../ui/update-fields.js";
import { updateConversation } from "../ui/update-chat.js";
import { escapeHtml, todayISO } from "../utils/format.js";

export function renderUpdates() {

  tabbarElement.hidden = true;
  screenElement.classList.add("no-tabs");
  const householdId = state.household.household_id;
  const token = state.settings.token;

  if (!ui.updateDraft) {
    ui.updateDraft = { text: "", localDate: todayISO(), clarifications: [], answers: [], answerRecords: [], pendingAnswers: [], chatStatus: null, chatError: "", retryClarifications: [], review: null, changes: [], calculations: [], shortages: [], needsReview: false, pending: false, saved: null };
  }

  const draft = ui.updateDraft;
  const isCurrentDraft = () => ui.updateDraft === draft && state.household?.household_id === householdId && state.settings.token === token;
  const showDraft = () => {
    if (!isCurrentDraft() || route.name !== "updates") return;
    go("updates", {}, false);
    if (draft.chatStatus) requestAnimationFrame(() => {
      if (isCurrentDraft() && route.name === "updates" && draft.chatStatus) {
        screenElement.querySelector(".helper-message:last-child")?.scrollIntoView({ block: "nearest", behavior: "instant" });
      }
    });
  };
  const acceptReview = review => {
    draft.review = review;
    draft.changes = review.changes;
    draft.calculations = review.calculations;
    draft.shortages = review.shortages;
    draft.answers = [];
    draft.answerRecords = [];
    draft.needsReview = false;
  };
  const requestInterpretation = async clarifications => {
    if (draft.pending || !isCurrentDraft()) return;
    draft.pending = true;
    draft.chatStatus = "loading";
    draft.chatError = "";
    draft.retryClarifications = clarifications;
    draft.pendingAnswers = clarifications.slice(draft.clarifications.length);
    showDraft();
    try {
      const review = await interpretUpdate(draft.text.trim(), clarifications, draft.localDate);
      if (!isCurrentDraft()) return;
      draft.clarifications = clarifications;
      draft.pendingAnswers = [];
      acceptReview(review);
      if (review.questions.length) {
        draft.chatStatus = "questions";
      } else if (review.changes.length) {
        draft.chatStatus = "translating";
        showDraft();
        await new Promise(resolve => setTimeout(resolve, 1000));
        if (!isCurrentDraft()) return;
        draft.chatStatus = null;
      } else {
        draft.chatStatus = "empty";
      }
    } catch (error) {
      if (!isCurrentDraft()) return;
      draft.chatError = error.message;
      draft.chatStatus = "error";
    } finally {
      draft.pending = false;
      showDraft();
    }
  };
  const discardReview = returnHome => {
    if (draft.pending || !isCurrentDraft()) return;
    draft.review = null;
    draft.changes = [];
    draft.calculations = [];
    draft.shortages = [];
    draft.clarifications = [];
    draft.answers = [];
    draft.answerRecords = [];
    draft.needsReview = false;
    draft.pendingAnswers = [];
    draft.chatStatus = null;
    draft.chatError = "";
    draft.retryClarifications = [];
    if (returnHome) {
      ui.updateDraft = null;
      go("home");
    } else {
      showDraft();
    }
  };

  if (draft.saveUncertain) {
    screenElement.innerHTML = `${topbar("Check your records")}
      <section class="card"><h2>The save result could not be confirmed.</h2><p class="muted mt12">Your changes may have been saved. Refresh and check your food and meals before entering the update again.</p></section>
      <form id="check-update"><p class="error mt16" role="alert" hidden></p><button class="btn btn-primary mt16" type="submit">Refresh and check records</button></form>`;
    const form = $("#check-update");
    form.onsubmit = event => {
      event.preventDefault();
      submitForm(form, async () => {
        await refreshUpdatedHousehold();
        if (!isCurrentDraft()) return;
        ui.updateDraft = null;
        go("home");
      });
    };
    return;
  }

  if (draft.saved) {
    screenElement.innerHTML = `${topbar("Update saved")}
      <section class="card"><h2>${draft.saved.applied_count} change${draft.saved.applied_count === 1 ? "" : "s"} saved</h2><p class="muted mt12">Your household records have been updated.</p></section>
      <form id="refresh-update"><p class="error mt16" role="alert" ${draft.refreshError ? "" : "hidden"}>${escapeHtml(draft.refreshError || "")}</p>
      <button class="btn btn-primary mt16" type="submit">${draft.refreshError ? "Refresh household" : "Back to home"}</button></form>`;
    const form = $("#refresh-update");
    form.onsubmit = event => {
      event.preventDefault();
      submitForm(form, async () => {
        if (draft.refreshError) await refreshUpdatedHousehold();
        if (!isCurrentDraft()) return;
        ui.updateDraft = null;
        go("home");
      });
    };
    return;
  }

  if (draft.chatStatus && draft.chatStatus !== "questions") {
    screenElement.innerHTML = `${topbar("AI Helper")}
      ${updateConversation(draft)}
      ${draft.chatStatus === "error" ? '<form id="retry-update"><button class="btn btn-primary" type="submit">Try again</button></form>' : ""}
      ${!draft.pending ? '<button class="btn btn-outline mt12" type="button" id="revise-update">Revise written update</button><button class="btn btn-text mt8" type="button" id="cancel-update">Cancel update</button>' : ""}`;
    if (!draft.pending) {
      $("#revise-update").onclick = () => discardReview(false);
      $("#cancel-update").onclick = () => discardReview(true);
    }
    const retry = $("#retry-update");
    if (retry) retry.onsubmit = event => {
      event.preventDefault();
      submitForm(retry, () => requestInterpretation(draft.retryClarifications));
    };
    return;
  }

  if (!draft.review) {
    screenElement.innerHTML = `${topbar("Write an update")}
      <section class="mini-hero"><h2>Several changes, one update.</h2><p class="muted">Describe food you bought, used or changed, a new meal, or whether you will eat at home.</p></section>
      <form id="update-input"><fieldset class="update-fields" ${draft.pending ? "disabled" : ""}>
      <div class="field"><label for="update-text">What has changed?</label><textarea id="update-text" maxlength="4000" required placeholder="I bought 500 g rice and opened the milk.">${escapeHtml(draft.text)}</textarea></div>
      <p class="muted mb16">AI Helper uses your text and a short list of your household's food and meals to suggest changes. Nothing is saved until you review and confirm.</p>
      <p class="error" role="alert" hidden></p><button class="btn btn-primary" type="submit">Review suggested changes</button>
      </fieldset><p class="muted mt16" role="status" ${draft.pending ? "" : "hidden"}>Preparing your changes… This can take a few minutes.</p></form>`;
    const form = $("#update-input");
    form.querySelector("textarea").oninput = event => draft.text = event.target.value;
    form.onsubmit = event => {
      event.preventDefault();
      submitForm(form, () => requestInterpretation(draft.clarifications));
    };
    return;
  }

  if (draft.review.questions.length) {
    const recordOptions = [
      ...draft.review.food_options.map(option => ({ value: `food:${option.storage_id}`, label: `${option.name} · ${option.quantity} ${option.unit} · ${option.location || "No location"} · ${option.is_opened ? "Opened" : "Unopened"}` })),
      ...draft.review.meal_options.map(option => ({ value: `meal:${option.meal_id}`, label: `${option.date} · ${option.type} · ${option.description}` }))
    ];
    screenElement.innerHTML = `${topbar("AI Helper")}
      ${updateConversation(draft)}
      <form id="update-clarification"><fieldset class="update-fields" ${draft.pending ? "disabled" : ""}>
      ${draft.review.questions.map((question, index) => `<section class="card mb16"><div class="field"><label for="answer-${index}">${draft.review.questions.length > 1 ? `Reply ${index + 1}` : "Your reply"}</label><textarea id="answer-${index}" aria-label="${escapeHtml(question)}" data-answer="${index}" maxlength="1000" required>${escapeHtml(draft.answers[index] || "")}</textarea></div>${recordOptions.length ? `<div class="field"><label for="answer-record-${index}">Choose a record (optional)</label><select id="answer-record-${index}" data-answer-record="${index}"><option value="">No record selected</option>${recordOptions.map(option => `<option value="${escapeHtml(option.value)}" ${draft.answerRecords[index] === option.value ? "selected" : ""}>${escapeHtml(option.label)}</option>`).join("")}</select></div>` : ""}</section>`).join("")}
      <p class="muted mb16">Your answers will be used with the original update. Nothing will be saved until you review and confirm.</p>
      <p class="error" role="alert" hidden></p><button class="btn btn-primary" type="submit">Continue</button>
      <button class="btn btn-outline mt12" type="button" id="revise-update">Revise written update</button>
      <button class="btn btn-text mt8" type="button" id="cancel-update">Cancel update</button>
      </fieldset><p class="muted mt16" role="status" ${draft.pending ? "" : "hidden"}>Checking your answers…</p></form>`;
    const form = $("#update-clarification");
    form.oninput = event => {
      if (event.target.hasAttribute("data-answer")) draft.answers[Number(event.target.dataset.answer)] = event.target.value;
      if (event.target.hasAttribute("data-answer-record")) {
        const index = Number(event.target.dataset.answerRecord);
        const previous = recordOptions.find(option => option.value === draft.answerRecords[index]);
        draft.answerRecords[index] = event.target.value;
        const option = recordOptions.find(option => option.value === event.target.value);
        if (option && (!draft.answers[index]?.trim() || draft.answers[index] === previous?.label)) {
          draft.answers[index] = option.label;
          form.querySelector(`#answer-${index}`).value = option.label;
        }
      }
    };
    $("#revise-update").onclick = () => discardReview(false);
    $("#cancel-update").onclick = () => discardReview(true);
    form.onsubmit = event => {
      event.preventDefault();
      submitForm(form, async () => {
        const answers = draft.review.questions.map((question, index) => {
          const answer = { question, answer: form.querySelector(`#answer-${index}`).value.trim() };
          const [type, id] = (draft.answerRecords[index] || "").split(":");
          if (type === "food") answer.selected_storage_id = id;
          if (type === "meal") answer.selected_meal_id = id;
          return answer;
        });
        const clarifications = [...draft.clarifications, ...answers];
        if (clarifications.length > 50) throw new Error("Please revise your written update to include the details gathered so far.");
        await requestInterpretation(clarifications);
      });
    };
    return;
  }

  screenElement.innerHTML = `${topbar("Review changes")}
    <p class="muted mb16">Check each change and correct any mistakes. Nothing is saved until you confirm.</p>
    <form id="update-review"><fieldset class="update-fields" ${draft.pending ? "disabled" : ""}>
      ${draft.changes.map((change, index) => changeFields(change, index, draft.review, draft.calculations[index], draft.shortages[index])).join("")}
      ${!draft.changes.length && !draft.review.questions.length ? '<p class="card muted">No changes to save. Revise your update to try again.</p>' : ""}
      <p class="error mt16" role="alert" hidden></p>
      <p class="muted mt16" id="review-needed" ${draft.needsReview ? "" : "hidden"}>Check your edits to refresh the quantities and record details before confirming.</p>
      <button class="btn btn-primary mt16" type="submit" ${draft.changes.length ? "" : "disabled"}>${draft.needsReview ? "Check changes" : `Confirm and save ${draft.changes.length} change${draft.changes.length === 1 ? "" : "s"}`}</button>
      <button class="btn btn-outline mt12" type="button" id="revise-update">Revise written update</button>
      <button class="btn btn-text mt8" type="button" id="cancel-update">Cancel update</button>
    </fieldset><p class="muted mt16" role="status" ${draft.pending ? "" : "hidden"}>Saving your changes…</p></form>`;

  const form = $("#update-review");
  form.oninput = event => {
    draft.changes = readChangeFields(form, draft.changes);
    const section = event.target.closest("[data-change]");
    if (section && event.target.dataset.field === "quantity") draft.calculations[Number(section.dataset.change)] = null;
    if (section) {
      const calculation = section.querySelector("[data-calculation]");
      if (calculation) calculation.hidden = true;
      const shortage = section.querySelector("[data-shortage]");
      if (shortage) shortage.hidden = true;
      const description = section.querySelector("[data-record-description]");
      if (description && ["storage_id", "meal_id"].includes(event.target.dataset.field)) description.hidden = true;
      if (event.target.dataset.field === "storage_id") {
        const storage = draft.review.food_options.find(option => option.storage_id === event.target.value);
        const quantity = section.querySelector('[data-field="quantity"]');
        if (quantity) section.querySelector(`label[for="${quantity.id}"]`).textContent = `Quantity (${storage?.unit || "stored unit"})`;
      }
    }
    draft.needsReview = true;
    $("#review-needed").hidden = false;
    form.querySelector('[type="submit"]').textContent = "Check changes";
  };
  form.querySelectorAll("[data-remove-change]").forEach(button => {
    button.onclick = () => {
      draft.changes = readChangeFields(form, draft.changes);
      draft.changes.splice(Number(button.dataset.removeChange), 1);
      draft.calculations.splice(Number(button.dataset.removeChange), 1);
      draft.shortages.splice(Number(button.dataset.removeChange), 1);
      draft.needsReview = true;
      showDraft();
    };
  });

  $("#revise-update").onclick = () => discardReview(false);
  $("#cancel-update").onclick = () => discardReview(true);
  form.onsubmit = event => {
    event.preventDefault();
    submitForm(form, async () => {
      draft.changes = readChangeFields(form, draft.changes);
      draft.pending = true;
      form.querySelector("fieldset").disabled = true;
      form.querySelector('[role="status"]').hidden = false;
      form.querySelector('[role="status"]').textContent = draft.needsReview ? "Checking your changes…" : "Saving your changes…";
      if (draft.needsReview) {
        try {
          const changes = structuredClone(draft.changes);
          changes.forEach((change, index) => {
            const calculation = draft.calculations[index];
            if (!calculation) return;
            change.quantity_mode = calculation.quantity_mode;
            if (calculation.quantity_mode === "all") delete change.quantity;
            else change.quantity = calculation.fraction;
          });
          const review = await reviewUpdateChanges(changes, draft.localDate);
          if (!isCurrentDraft()) return;
          if (review.questions.length) throw new Error(`${review.questions.join(" ")} Edit the quantity above, then check again.`);
          acceptReview(review);
        } finally {
          draft.pending = false;
          form.querySelector("fieldset").disabled = false;
          form.querySelector('[role="status"]').hidden = true;
        }
        showDraft();
        return;
      }
      try {
        const saved = await confirmUpdateChanges(draft.changes, draft.review.snapshots);
        if (!isCurrentDraft()) return;
        draft.saved = saved;
        try {
          await refreshUpdatedHousehold();
        } catch {
          draft.refreshError = "Your changes were saved, but the latest records could not be loaded. Refresh to continue.";
        }
      } catch (error) {
        if (error.status && error.status < 500) throw error;
        // A lost response must not encourage submitting the same additions twice.
        draft.saveUncertain = true;
      } finally {
        draft.pending = false;
        form.querySelector("fieldset").disabled = false;
        form.querySelector('[role="status"]').hidden = true;
      }
      showDraft();
    });
  };

}

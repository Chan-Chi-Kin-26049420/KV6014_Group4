import { forgetSpeech, isSpeechAvailable, startSpeech, stopSpeech } from "../../services/speech.js";
import { isTextRecognitionAvailable } from "../../services/text-recognition.js";
import { ICONS } from "../../ui/assets.js";
import { topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { formError } from "../../ui/fields.js";
import { submitForm } from "../../ui/forms.js";
import { paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";
import { discardReview, requestInterpretation } from "./actions.js";

export function renderUpdateChat(draft) {

  paint(`
    ${topbar("AI Helper")}
    ${updateConversation(draft)}
    ${draft.chatStatus === "error" ? '<form id="retry-update"><button class="btn btn-primary" type="submit">Try again</button></form>' : ""}
    ${draft.pending ? "" : draftExits()}`);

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

const HOLD_HINT = "Hold the microphone while you talk.";

const SPEECH_TIMEOUT_MS = 15000;

export function composer(id, { value = "", placeholder = "Type a message", disabled = false, receipt = false } = {}) {

  return `
    <form id="${id}" class="composer">
      ${formError("")}
      <fieldset class="composer-box" ${disabled ? "disabled" : ""}>
        ${receipt && isTextRecognitionAvailable() ? `
          <button class="composer-tool" type="button" id="receipt-button" aria-label="Read a receipt photo">${ICONS.camera}</button>
          <input type="file" id="receipt-photo" accept="image/*" hidden>` : ""}
        <label class="sr-only" for="${id}-text">Message to AI Helper</label>
        <textarea id="${id}-text" rows="1" maxlength="4000" required placeholder="${placeholder}">${escapeHtml(value)}</textarea>
        ${isSpeechAvailable() ? `<button class="composer-tool hold-to-talk" type="button" id="${id}-speech" aria-label="Hold to talk" aria-pressed="false">${ICONS.mic}</button>` : ""}
        <button class="composer-send" type="submit" aria-label="Send to AI Helper">${ICONS.send}</button>
      </fieldset>
    </form>`;

}

export function bindComposer(id, onText, onSend) {

  const form = $(`#${id}`);
  const text = $(`#${id}-text`);

  const showText = value => {
    text.value = value;
    onText(value);
    fitText(text);
  };

  text.oninput = () => {
    onText(text.value);
    fitText(text);
  };

  const stopListening = bindSpeech(form, text, showText);

  form.onsubmit = event => {
    event.preventDefault();
    stopListening();
    submitForm(form, () => onSend(text.value.trim()));
  };

  fitText(text);

}

function fitText(text) {

  text.style.height = "auto";
  text.style.height = `${text.scrollHeight}px`;

}

function bindSpeech(form, text, showText) {

  const button = form.querySelector(`#${form.id}-speech`);

  if (!button) {
    return () => {};
  }

  const placeholder = text.placeholder;
  let typed = "";
  let listening = false;
  let held = false;
  let waiting = false;
  let tooShort = false;
  let resetTimer = 0;

  const setListening = on => {
    listening = on;
    button.setAttribute("aria-pressed", String(on));
    form.classList.toggle("listening", on);
    text.placeholder = on ? "Listening…" : placeholder;
  };

  const heard = said => {
    showText([typed, said.trim()].filter(Boolean).join(" "));
  };

  const finish = () => {
    waiting = false;
    held = false;
    clearTimeout(resetTimer);
    setListening(false);
    forgetSpeech(onSpeech);
  };

  const onSpeech = ({ type, text: said }) => {

    if (!document.contains(button)) {
      waiting = false;
      clearTimeout(resetTimer);
      forgetSpeech(onSpeech);
      stopSpeech();
      return;
    }

    if (type === "listening") {

      if (held) {
        setListening(true);
      } else {
        tooShort = true;
        stopSpeech();
      }

    } else if (type === "partial") {
      heard(said);
    } else if (type === "result") {

      heard(said);
      finish();

      if (tooShort && !said.trim()) {
        showFormError(form, HOLD_HINT);
      }

    } else {

      finish();

      if (type === "error") {
        showFormError(form, tooShort ? HOLD_HINT : said);
      }

    }

  };

  const release = () => {

    held = false;

    if (listening) {
      setListening(false);
      stopSpeech();
    }

  };

  button.onpointerdown = event => {

    if (waiting) {
      return;
    }

    button.setPointerCapture(event.pointerId);

    held = true;
    waiting = true;
    tooShort = false;
    typed = text.value.trim();
    showFormError(form, "");

    resetTimer = setTimeout(() => {
      if (!waiting) {
        return;
      }
      if (!document.contains(button)) {
        waiting = false;
        forgetSpeech(onSpeech);
        stopSpeech();
        return;
      }
      stopSpeech();
      finish();
      showFormError(form, "No speech was heard. Hold the microphone and try again.");
    }, SPEECH_TIMEOUT_MS);

    try {
      startSpeech(onSpeech);
    } catch {
      clearTimeout(resetTimer);
      held = false;
      waiting = false;
      forgetSpeech(onSpeech);
      setListening(false);
      showFormError(form, "The microphone could not start. Try again.");
    }

  };

  button.onpointerup = release;
  button.onpointercancel = release;
  button.oncontextmenu = event => event.preventDefault();

  return release;

}

function showFormError(form, message) {

  const error = form.querySelector(".error");
  error.textContent = message;
  error.hidden = !message;

}

export function draftExits() {

  return `
    <div class="chat-exits">
      <button class="btn btn-text" type="button" id="revise-update">Start again</button>
      <button class="btn btn-text" type="button" id="cancel-update">Cancel update</button>
    </div>`;

}

export function bindDraftExits(draft) {

  $("#revise-update").onclick = () => discardReview(draft, false);
  $("#cancel-update").onclick = () => discardReview(draft, true);

}

// AI Helper's first message explains what it can do
export function helperIntro() {

  return message("assistant", "Tell me what changed at home: food you bought or used, a meal to plan, move or cancel, who is eating, or food to reserve. For example, \u201cI bought 500 g rice and we finished the milk\u201d or \u201cI won\u2019t be home for dinner on Friday\u201d. I will turn it into changes for you to check. Nothing is saved until you confirm.");

}

export function updateConversation(draft) {

  let messages = helperIntro() + message("user", draft.text);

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

export function message(role, text, alert = false) {

  return `<div class="helper-message ${role === "user" ? "helper-message-user" : "helper-message-ai"}"><strong>${role === "user" ? "You" : "AI Helper"}</strong><p ${alert ? 'role="alert"' : ""}>${escapeHtml(text)}</p></div>`;

}

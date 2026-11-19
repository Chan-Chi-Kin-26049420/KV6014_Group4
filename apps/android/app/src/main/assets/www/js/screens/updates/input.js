import { readPhotoText } from "../../services/text-recognition.js";
import { scanReceipt } from "../../services/updates.js";
import { topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { paint } from "../../ui/screen.js";
import { photoDataUrl } from "../../utils/images.js";
import { receiptText } from "../../utils/receipt-text.js";
import { requestInterpretation, showDraft } from "./actions.js";
import { bindComposer, composer, helperIntro, message } from "./chat.js";
import { isCurrentDraft } from "./draft.js";

const UNREADABLE_RECEIPT = "No items could be read from this photo. Take it in good light with the whole receipt flat and in view, or type what you bought.";

export function renderUpdateInput(draft) {

  paint(`
    ${topbar("AI Helper")}
    <div class="helper-chat with-composer" role="log" aria-label="Conversation with AI Helper" aria-live="polite">${helperIntro()}${receiptMessages(draft)}</div>
    ${composer("update-input", { value: draft.text, placeholder: "What changed?", disabled: draft.pending, receipt: true })}`);

  bindComposer("update-input", value => draft.text = value, () => requestInterpretation(draft, draft.clarifications));
  bindReceipt(draft);

}

function receiptMessages(draft) {

  if (!draft.receiptStatus) {
    return "";
  }

  const sent = message("user", "Receipt photo");

  if (draft.receiptStatus === "reading") {
    return `${sent}
      <div class="helper-message helper-message-ai">
        <strong>AI Helper</strong>
        <div role="status"><p>Reading your receipt...</p><span class="helper-typing" aria-hidden="true"><span></span><span></span><span></span></span></div>
      </div>`;
  }

  if (draft.receiptStatus === "error") {
    return sent + message("assistant", draft.receiptError, true);
  }

  const foods = draft.receiptCount === 1 ? "1 food" : `${draft.receiptCount} foods`;

  return sent + message("assistant", `I found ${foods} on your receipt and put them in the box below. Check the names and amounts, take out anything you don't want to add, then send. The photo stayed on your phone; only the item lines were sent.`);

}

function bindReceipt(draft) {

  const button = $("#receipt-button");
  const input = $("#receipt-photo");

  // Reading receipts needs the Android app
  if (!button) {
    return;
  }

  button.onclick = () => input.click();

  input.onchange = () => {
    const file = input.files?.[0];
    input.value = "";
    if (file) {
      readReceipt(draft, file);
    }
  };

}

async function readReceipt(draft, file) {

  if (draft.pending || !isCurrentDraft(draft)) {
    return;
  }

  draft.pending = true;
  draft.receiptStatus = "reading";
  showDraft(draft);

  try {

    const text = receiptText(await readPhotoText(await photoDataUrl(file)));

    if (!text) {
      throw new Error(UNREADABLE_RECEIPT);
    }

    const { items } = await scanReceipt(text);

    // AI Helper can return no food even when it read the lines
    if (!items.length) {
      throw new Error(UNREADABLE_RECEIPT);
    }

    if (!isCurrentDraft(draft)) {
      return;
    }

    draft.text = [draft.text.trim(), boughtText(items)].filter(Boolean).join("\n");
    draft.receiptStatus = "read";
    draft.receiptCount = items.length;

  } catch (error) {

    if (!isCurrentDraft(draft)) {
      return;
    }
    draft.receiptStatus = "error";
    draft.receiptError = error.message;

  } finally {
    draft.pending = false;
    showDraft(draft);
  }

}

function boughtText(items) {

  const lines = items.map(item => {
    const unit = item.unit === "piece" ? "" : ` ${item.unit}`;
    return `${Number(item.quantity)}${unit} ${item.name}`;
  });

  return `I bought:\n${lines.join("\n")}`;

}

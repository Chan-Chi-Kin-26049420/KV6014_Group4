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

// A chat with AI Helper: its instructions first, the message box at the bottom like a messaging app
export function renderUpdateInput(draft) {

  paint(`
    ${topbar("AI Helper")}
    <div class="helper-chat with-composer" role="log" aria-label="Conversation with AI Helper" aria-live="polite">${helperIntro()}${receiptMessages(draft)}</div>
    ${composer("update-input", { value: draft.text, placeholder: "Type or say what changed", disabled: draft.pending, receipt: true })}`);

  bindComposer("update-input", value => draft.text = value, () => requestInterpretation(draft, draft.clarifications));
  bindReceipt(draft);

}

// What happened to the latest receipt photo, as a short exchange in the chat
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

    // The phone reads the photo; only the item lines are sent
    const text = receiptText(await readPhotoText(await photoDataUrl(file)));

    if (!text) {
      throw new Error("No items could be read from this photo. Take it in good light with the whole receipt flat and in view, or type what you bought.");
    }

    const { items } = await scanReceipt(text);

    if (!isCurrentDraft(draft)) {
      return;
    }

    // Anything already typed stays, with the receipt's food after it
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

// One food a line, such as "2.27 l Semi-skimmed milk" or "6 Bananas", for AI Helper to read back
function boughtText(items) {

  const lines = items.map(item => {
    const unit = item.unit === "piece" ? "" : ` ${item.unit}`;
    return `${Number(item.quantity)}${unit} ${item.name}`;
  });

  return `I bought:\n${lines.join("\n")}`;

}

import { topbar } from "../../ui/components.js";
import { paint } from "../../ui/screen.js";
import { requestInterpretation } from "./actions.js";
import { bindComposer, composer, helperIntro } from "./chat.js";

// A chat with AI Helper: its instructions first, the message box at the bottom like a messaging app
export function renderUpdateInput(draft) {

  paint(`
    ${topbar("AI Helper")}
    <div class="helper-chat with-composer" role="log" aria-label="Conversation with AI Helper">${helperIntro()}</div>
    ${composer("update-input", { value: draft.text, placeholder: "Type what changed", disabled: draft.pending })}`);

  bindComposer("update-input", value => draft.text = value, () => requestInterpretation(draft, draft.clarifications));

}

import { topbar } from "../../ui/components.js";
import { $ } from "../../ui/dom.js";
import { paint } from "../../ui/screen.js";
import { plural } from "../../utils/format.js";
import { finishUpdate } from "./actions.js";

export function renderUpdateSaved(draft) {

  paint(`
    ${topbar("Update saved")}
    <section class="card">
      <h2>${plural(draft.saved.applied_count, "change")} saved</h2>
      <p class="muted mt12">Your household records have been updated.</p>
    </section>
    <button class="btn btn-primary mt16" type="button" id="finish-update">Back to home</button>`);

  $("#finish-update").onclick = () => finishUpdate(draft);

}

// The save response was lost, so the changes may or may not have been saved
export function renderSaveUncertain(draft) {

  paint(`
    ${topbar("Check your records")}
    <section class="card">
      <h2>The save result could not be confirmed.</h2>
      <p class="muted mt12">Your changes may have been saved. Check your food and meals before entering the update again.</p>
    </section>
    <button class="btn btn-primary mt16" type="button" id="finish-update">Check my records</button>`);

  $("#finish-update").onclick = () => finishUpdate(draft);

}

import { undoConversion } from "../../services/food.js";
import { sectionHead, toast } from "../../ui/components.js";
import { bindConfirmCard, confirmCard } from "../../ui/confirm.js";
import { go } from "../../ui/navigation.js";
import { escapeHtml, qtyLabel } from "../../utils/format.js";

export function conversionSections({ made_from: madeFrom, used_for: usedFor, can_undo: canUndo }) {

  const putBack = madeFrom.map(link => `${qtyLabel(link.quantity, link.unit)} ${link.name}`).join(" and ");

  return `
    ${madeFrom.length ? `${sectionHead("Made from")}<div class="list-card mb16">${madeFrom.map(linkRow).join("")}</div>` : ""}
    ${canUndo ? `
      <div class="mb16">
        ${confirmCard("undo-conversion", {
          text: "Made by mistake? Undo puts the food back and removes this.",
          action: "Undo making this",
          question: `<strong>Put ${escapeHtml(putBack)} back?</strong>`,
          keep: "Keep it",
          confirm: "Yes, undo"
        })}
      </div>` : ""}
    ${usedFor.length ? `${sectionHead("Used to make")}<div class="list-card mb16">${usedFor.map(linkRow).join("")}</div>` : ""}`;

}

function linkRow(link) {

  return `
    <button class="profile-link" data-go="food" data-id="${link.storage_id}">
      <span>${escapeHtml(link.name)}</span>
      <span class="tiny">${qtyLabel(link.quantity, link.unit)}</span>
    </button>`;

}

export function bindConversions(storage, conversions, isCurrent) {

  if (!conversions.can_undo) {
    return;
  }

  bindConfirmCard("undo-conversion", async () => {

    const { restored } = await undoConversion(storage.storage_id);

    if (isCurrent()) {
      toast(`${storage.name} undone. The food went back.`);
      go("food", { id: restored[0].storage_id }, false);
    }

  });

}

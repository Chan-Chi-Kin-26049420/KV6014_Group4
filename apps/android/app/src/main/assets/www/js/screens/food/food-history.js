import { route } from "../../data/state.js";
import { getStorage, getStorageHistory } from "../../services/food.js";
import { tabbar, topbar } from "../../ui/components.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { dateTimeLabel, enumLabel, escapeHtml, qtyLabel } from "../../utils/format.js";

// Every change to one food, newest first
export function renderFoodHistory() {

  tabbar("inventory");

  const storageId = route.params.id;

  loadScreen({ frame: topbar("History"), label: "Loading history…" }, async () => {

    const [storage, history] = await Promise.all([getStorage(storageId), getStorageHistory(storageId)]);

    return { storage, history };

  }, ({ storage, history }) => paint(`
    ${topbar("History")}
    <p class="muted mb16">${escapeHtml(storage.name)}</p>
    ${historyList(history, storage.unit)}`));

}

function historyList(history, unit) {

  return `
    <div class="card timeline">
      ${history.map(item => `
        <div class="timeline-item">
          <div>
            <strong>${escapeHtml(historyText(item, unit))}</strong>
            <p class="tiny">${escapeHtml(item.user_name || "A former member")}, ${escapeHtml(dateTimeLabel(item.occurred_at))}</p>
          </div>
        </div>`).join("") || '<p class="muted">No history recorded.</p>'}
    </div>`;

}

function historyText({ event_type: event, change_type: change, change_value: value, shopping_item_id: shopping }, unit) {

  const amount = value === null ? "" : qtyLabel(Math.abs(Number(value)), unit);
  const yes = value === "true";

  if (change === "STATUS") {
    return { CONSUMED: "Used up", DISCARDED: "Thrown away", CONVERTED: "All used to make something" }[event] || `Status changed to ${enumLabel(value)}`;
  }

  switch (`${event} ${change}`) {
    case "CREATED CURRENT_QUANTITY":
      return shopping ? `Bought ${amount}` : `Added ${amount}`;
    case "CONSUMED CURRENT_QUANTITY":
      return `Used ${amount}`;
    case "DISCARDED CURRENT_QUANTITY":
      return `Threw away ${amount}`;
    case "CONVERTED CURRENT_QUANTITY":
      return `Used ${amount} to make something`;
    case "CONVERTED UNDONE":
      return `Got ${amount} back when making something was undone`;
    case "UPDATED CURRENT_QUANTITY":
      return `${Number(value) < 0 ? "Corrected down" : "Corrected up"} by ${amount}`;
    case "UPDATED IS_OPENED":
      return yes ? "Opened" : "Marked unopened";
    case "UPDATED IS_LEFTOVER":
      return yes ? "Marked as leftover" : "No longer a leftover";
    case "UPDATED IS_FROZEN":
      return yes ? "Frozen" : "Taken out of the freezer";
    case "UPDATED FOOD_STATE":
      return `Marked ${enumLabel(value).toLowerCase()}`;
    case "UPDATED STORAGE_LOCATION":
      return value === null ? "Location cleared" : `Moved to ${value}`;
    default:
      return `${enumLabel(event)}: ${enumLabel(change)}`;
  }

}

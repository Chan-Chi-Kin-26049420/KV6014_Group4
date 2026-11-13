import { state } from "../../data/state.js";
import { getNotifications, markNotificationsRead } from "../../services/notifications.js";
import { ICONS } from "../../ui/assets.js";
import { hideTabbar, mutedCard, sectionHead, topbar } from "../../ui/components.js";
import { mealWhenLabel } from "../../ui/labels.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { addDaysISO, escapeHtml, localDateISO, shortDateLabel, todayISO } from "../../utils/format.js";
import { changeText } from "../meals/meal-changes.js";

export function renderNotifications() {

  hideTabbar();

  loadScreen({ frame: topbar("Messages"), label: "Loading messages…" }, () => getNotifications(), ({ notifications }) => {

    paint(`
      ${topbar("Messages")}
      ${notifications.length ? dayGroups(notifications) : mutedCard("No messages yet. You will see here when someone else plans or changes a meal, or invites you to a household.")}`);

    const unread = notifications.filter(message => !message.read).map(message => message.notification_id);

    if (unread.length) {
      markNotificationsRead(unread).catch(() => {});
    }

  });

}

function dayGroups(notifications) {

  const days = new Map();

  for (const message of notifications) {
    const day = localDateISO(message.created_at);
    days.set(day, [...(days.get(day) || []), message]);
  }

  return [...days].map(([day, messages]) => `
    ${sectionHead(dayLabel(day))}
    <div class="list-card mb16">${messages.map(messageRow).join("")}</div>`).join("");

}

function dayLabel(day) {

  if (day === todayISO()) {
    return "Today";
  }

  return day === addDaysISO(todayISO(), -1) ? "Yesterday" : shortDateLabel(day);

}

function timeLabel(value) {

  return new Date(value).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });

}

function messageRow(message) {

  const dot = message.read ? '<span class="unread-dot read" aria-hidden="true"></span>' : '<span class="unread-dot" aria-label="New"></span>';

  if (message.notification_type === "FAILED_LOGINS") {
    return `
      <button class="message-row" data-go="edit-account">
        ${dot}
        <span class="grow">
          <span class="message-text">${message.details.failed_count} wrong passwords were tried on your account, so signing in was paused for ${message.details.blocked_minutes} minutes.</span>
          <span class="tiny">${escapeHtml(timeLabel(message.created_at))}. If it was not you, change your password.</span>
        </span>
        <span class="chev" aria-hidden="true">${ICONS.chevron}</span>
      </button>`;
  }

  if (message.notification_type === "INVITATION") {
    return `
      <button class="message-row" data-go="households">
        ${dot}
        <span class="grow">
          <span class="message-text">${escapeHtml(message.invited_by_name || "A former member")} invited you to join ${escapeHtml(message.household_name)}</span>
          <span class="tiny">${escapeHtml(timeLabel(message.created_at))}. Open your invitations to accept or decline.</span>
        </span>
        <span class="chev" aria-hidden="true">${ICONS.chevron}</span>
      </button>`;
  }

  const meal = message.meal;
  const here = message.household_id === state.household?.household_id;
  const change = changeText({ change_type: message.change_type, details: message.change_details });
  const text = `${message.changed_by_name || "A former member"} ${change.charAt(0).toLowerCase()}${change.slice(1)}`;
  const about = `${meal.description}, ${mealWhenLabel(meal.date, meal.type).toLowerCase()}${here ? "" : `, in ${message.household_name}`}`;
  const content = `
    ${dot}
    <span class="grow">
      <span class="message-text">${escapeHtml(text)}</span>
      <span class="tiny">${escapeHtml(about)}. ${escapeHtml(timeLabel(message.created_at))}</span>
    </span>`;

  return here
    ? `<button class="message-row" data-go="meal" data-id="${meal.meal_id}">${content}<span class="chev" aria-hidden="true">${ICONS.chevron}</span></button>`
    : `<div class="message-row">${content}</div>`;

}

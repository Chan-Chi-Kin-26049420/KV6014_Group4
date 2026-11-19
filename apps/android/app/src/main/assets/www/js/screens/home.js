import { state } from "../data/state.js";
import { getFoodNeeds, getFoodStock, useFirstStorage } from "../services/food.js";
import { getInvitations } from "../services/households.js";
import { getMeals, nextPlannedMeal } from "../services/meals.js";
import { getNotifications } from "../services/notifications.js";
import { ICONS } from "../ui/assets.js";
import { fridgeNote, header, tabbar } from "../ui/components.js";
import { mealWhenLabel } from "../ui/labels.js";
import { loadScreen, paint } from "../ui/screen.js";
import { escapeHtml, plural, qtyLabel } from "../utils/format.js";

export function renderHome() {

  tabbar("home");

  const frame = homeFrame(0);

  loadScreen({ frame, label: "Loading your household…" }, async () => {

    const [stock, meals, invitations, needs, messages] = await Promise.all([
      getFoodStock({ unplanned: true }),
      getMeals(),
      getInvitations(),
      getFoodNeeds(),
      getNotifications()
    ]);

    return { stock, meals, invitations, needs, unread: messages.unread_count };

  }, data => showHome(data));

}

function homeFrame(unread) {

  const label = unread ? `Messages, ${plural(unread, "unread message")}` : "Messages";
  const bell = `<button class="icon-btn bell" data-go="notifications" aria-label="${label}">${ICONS.bell}${unread ? `<span class="badge" aria-hidden="true">${unread > 9 ? "9+" : unread}</span>` : ""}</button>`;

  return `<div class="home-greeting">${header(escapeHtml(greeting()), bell)}</div>`;

}

function showHome({ stock, meals, invitations, needs, unread }) {

  paint(`
    ${homeFrame(unread)}
    ${invitations.length ? `<button class="btn btn-soft mb16" data-go="households">View ${plural(invitations.length, "household invitation")}</button>` : ""}
    ${fridgeNote("Kitchen note", noteLines(stock, meals, needs))}
    <button class="btn btn-primary" data-go="updates">Talk to AI for update</button>`);

}

function noteLines(stock, meals, needs) {

  const useFirst = useFirstStorage(stock.available);
  const useFirstNames = [...new Set(useFirst.map(storage => storage.name))];
  const nextMeal = nextPlannedMeal(meals);

  const lines = [
    {
      label: "Use first",
      value: useFirstNames.length ? listNames(useFirstNames) : "Nothing waiting",
    },
    nextMeal
      ? { label: mealWhenLabel(nextMeal.meal_date, nextMeal.meal_type), value: nextMeal.description }
      : { label: "Next meal", value: "Nothing planned yet" }
  ];

  if (needs.length) {
    lines.push({
      label: "To buy",
      value: listNames(needs.map(need => `${qtyLabel(need.quantity, need.unit)} ${need.name.toLowerCase()}`)),
      tone: "buy"
    });
  }

  lines.push(stock.unplanned.length
    ? { label: "Not planned", value: plural(stock.unplanned.length, "food"), go: "inventory", view: "unplanned" }
    : { label: "Not planned", value: "Everything has a meal" });

  return lines;

}

function listNames(names) {

  const shown = names.slice(0, 3).join(", ");
  return names.length > 3 ? `${shown} and ${names.length - 3} more` : shown;

}

function greeting() {

  const hour = new Date().getHours();
  const name = state.user.display_name.split(" ")[0];
  const time = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";

  return `${time}, ${name}`;

}

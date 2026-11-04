import { state } from "../data/state.js";
import { getFoodStock, shortStorage, useFirstStorage } from "../services/food.js";
import { getInvitations } from "../services/households.js";
import { getMeals, nextPlannedMeal } from "../services/meals.js";
import { fridgeNote, header, tabbar } from "../ui/components.js";
import { mealWhenLabel } from "../ui/labels.js";
import { loadScreen, paint } from "../ui/screen.js";
import { escapeHtml, plural, qtyLabel } from "../utils/format.js";

export function renderHome() {

  tabbar("home");

  const frame = `<div class="home-greeting">${header(escapeHtml(greeting()))}</div>`;

  loadScreen({ frame, label: "Loading your household…" }, async () => {

    const [stock, meals, invitations] = await Promise.all([
      getFoodStock({ unplanned: true }),
      getMeals(),
      getInvitations()
    ]);

    return { stock, meals, invitations };

  }, data => showHome(frame, data));

}

// The kitchen note says everything Home needs at a glance; the tabs hold the detail
function showHome(frame, { stock, meals, invitations }) {

  paint(`
    ${frame}
    ${invitations.length ? `<button class="btn btn-soft mb16" data-go="households">View ${plural(invitations.length, "household invitation")}</button>` : ""}
    ${fridgeNote("Kitchen note", noteLines(stock, meals))}
    <button class="btn btn-primary" data-go="updates">Talk to AI for update</button>`);

}

function noteLines(stock, meals) {

  const useFirst = useFirstStorage(stock.available);
  const short = shortStorage(stock.available);
  const nextMeal = nextPlannedMeal(meals);

  const lines = [
    {
      label: "Use first",
      value: useFirst.length ? listNames(useFirst.map(storage => storage.name)) : "Nothing waiting",
    },
    nextMeal
      ? { label: mealWhenLabel(nextMeal.meal_date, nextMeal.meal_type), value: nextMeal.description }
      : { label: "Next meal", value: "Nothing planned yet" }
  ];

  if (short.length) {
    lines.push({
      label: "To buy",
      value: listNames(short.map(storage => `${qtyLabel(storage.shortage_quantity, storage.unit)} ${storage.name.toLowerCase()}`)),
      tone: "buy"
    });
  }

  lines.push(stock.unplanned.length
    ? { label: "Not planned", value: plural(stock.unplanned.length, "food") }
    : { label: "Not planned", value: "Everything has a meal" });

  return lines;

}

// Show up to three names, then how many more
function listNames(names) {

  const shown = names.slice(0, 3).join(", ");
  return names.length > 3 ? `${shown} and ${names.length - 3} more` : shown;

}

// A friendly greeting for the time of day
function greeting() {

  const hour = new Date().getHours();
  const name = state.user.display_name.split(" ")[0];
  const time = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";

  return `${time}, ${name}`;

}

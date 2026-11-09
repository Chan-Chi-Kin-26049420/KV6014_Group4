import { route } from "../../data/state.js";
import { freeQuantity, getFoodStock, useFirstStorage } from "../../services/food.js";
import { ICONS } from "../../ui/assets.js";
import { addFoodButton, emptyState, foodList, header, summaryBanner, tabbar } from "../../ui/components.js";
import { $, screenElement } from "../../ui/dom.js";
import { selectField } from "../../ui/fields.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml } from "../../utils/format.js";

const FRAME = header("Inventory", addFoodButton());

const VIEWS = {
  all: "All food",
  unplanned: "Not planned",
  attention: "Opened or leftover",
  frozen: "Frozen"
};

const SORTS = [
  ["use-first", "Use first"],
  ["name", "Name, A to Z"],
  ["newest", "Newest first"],
  ["oldest", "Oldest first"],
  ["free", "Most free"]
];

export function renderInventory() {

  tabbar("inventory");

  // Each visit starts with no search or category filter
  const view = VIEWS[route.params.view] ? route.params.view : "all";
  const filter = { search: "", category: "All", view, sort: "use-first", open: view !== "all" };

  loadScreen({ frame: FRAME, label: "Loading your food…" }, () => getFoodStock(), ({ available }) => showInventory(available, filter));

}

function showInventory(stock, filter) {

  const categories = ["All", ...new Set(stock.map(storage => storage.category).filter(Boolean))];

  if (!categories.includes(filter.category)) {
    filter.category = "All";
  }

  paint(`
    ${FRAME}
    ${stock.length ? kitchenSummary(stock) : ""}
    <div class="search-row">
      <div class="search">${ICONS.search}<input id="search" aria-label="Search inventory" value="${escapeHtml(filter.search)}" placeholder="Search your food"></div>
      <button class="filter-button ${filterCount(filter) ? "on" : ""}" type="button" id="filter-button" aria-expanded="${filter.open}" aria-controls="filters">${ICONS.filter}<span>Filter${filterCount(filter) ? ` (${filterCount(filter)})` : ""}</span></button>
    </div>
    <div class="filters card mb12" id="filters" ${filter.open ? "" : "hidden"}>
      <p class="field-label">Show</p>
      <div class="tabs-mini views" role="group" aria-label="Show">
        ${Object.entries(VIEWS).map(([key, label]) => `<button class="${filter.view === key ? "on" : ""}" data-view-choice="${key}" aria-pressed="${filter.view === key}">${label}</button>`).join("")}
      </div>
      ${categories.length > 2 ? `
        <p class="field-label">Category</p>
        <div class="chips mb12">
          ${categories.map(category => `<button class="chip ${filter.category === category ? "active" : ""}" data-category="${escapeHtml(category)}" aria-pressed="${filter.category === category}">${escapeHtml(category)}</button>`).join("")}
        </div>` : ""}
      <div class="inventory-sort">${selectField("Sort by", { id: "sort", name: "sort", value: filter.sort, options: SORTS })}</div>
    </div>
    <button class="link clear-search" id="clear-search" ${isFiltered(filter) ? "" : "hidden"}>Clear search and filters</button>
    <div id="inventory-results">${inventoryResults(stock, filter)}</div>`);

  bindInventory(stock, filter);

}

function inventoryResults(stock, filter) {

  if (!stock.length) {
    return `
      <div class="empty">
        <div class="fridge">${ICONS.fridge}</div>
        <h2>Nothing in your kitchen yet</h2>
        <p class="muted mt8 mb20">Add the food you have at home to start planning meals with it.</p>
        <button class="btn btn-primary" data-go="add-food">${ICONS.plus} Add food</button>
      </div>`;
  }

  const query = filter.search.trim().toLowerCase();
  const matches = sortStock(stock.filter(storage => inView(storage, filter.view)
    && storage.name.toLowerCase().includes(query)
    && (filter.category === "All" || storage.category === filter.category)), filter.sort);
  const title = VIEWS[filter.view];
  const [emptyTitle, emptyMessage, emptyAction, emptyRoute] = emptyText(filter);

  return `
    <div class="section-head"><h2>${filter.view === "all" ? "Your food" : escapeHtml(title)}</h2><span class="tiny">${matches.length} ${matches.length === 1 ? "record" : "records"}</span></div>
    ${foodList(matches, emptyState(emptyTitle, emptyMessage, emptyAction, emptyRoute))}`;

}

function inView(storage, view) {

  switch (view) {
    case "unplanned":
      return freeQuantity(storage) > 0;
    case "attention":
      return (storage.is_opened || storage.is_leftover) && freeQuantity(storage) > 0;
    case "frozen":
      return Boolean(storage.frozen_at);
    default:
      return true;
  }

}

function emptyText(filter) {

  if (filter.search.trim() || filter.category !== "All") {
    return ["No matching food", "Try another search or category, or add a new food record.", "Add food", "add-food"];
  }

  if (filter.view === "unplanned") {
    return ["Everything has a meal", "All the food at home is reserved for planned meals.", "See meals", "meals"];
  }

  if (filter.view === "attention") {
    return ["Nothing waiting", "No opened or leftover food is left without a meal.", "See meals", "meals"];
  }

  if (filter.view === "frozen") {
    return ["Nothing frozen", "Freeze food from its page to keep it longer.", "Add food", "add-food"];
  }

  return ["No matching food", "Add a new food record.", "Add food", "add-food"];

}

function sortStock(stock, sort) {

  const byName = (first, second) => first.name.localeCompare(second.name);

  switch (sort) {
    case "name":
      return [...stock].sort(byName);
    case "newest":
      return [...stock].sort((first, second) => new Date(second.created_at) - new Date(first.created_at));
    case "oldest":
      return [...stock].sort((first, second) => new Date(first.created_at) - new Date(second.created_at));
    case "free":
      return [...stock].sort((first, second) => freeQuantity(second) - freeQuantity(first) || byName(first, second));
    default: {
      // Leftovers, opened food and food waiting a while first, then the rest by name
      const first = useFirstStorage(stock);
      const rest = stock.filter(storage => !first.includes(storage)).sort(byName);
      return [...first, ...rest];
    }
  }

}

function kitchenSummary(stock) {

  const unplanned = stock.filter(storage => freeQuantity(storage) > 0).length;
  const useFirst = stock.filter(storage => storage.is_opened || storage.is_leftover).length;

  return summaryBanner("In your kitchen", [
    [String(stock.length), stock.length === 1 ? "food" : "foods"],
    [String(unplanned), "not planned"],
    [String(useFirst), "to use first"]
  ]);

}

function bindInventory(stock, filter) {

  // Update only the results so the search box keeps focus while typing
  $("#search").oninput = event => {
    filter.search = event.target.value;
    showResults(stock, filter);
  };

  screenElement.querySelectorAll("[data-category]").forEach(button => {
    button.onclick = () => {
      filter.category = button.dataset.category;
      showInventory(stock, filter);
    };
  });

  screenElement.querySelectorAll("[data-view-choice]").forEach(button => {
    button.onclick = () => {
      filter.view = button.dataset.viewChoice;
      showInventory(stock, filter);
    };
  });

  $("#filter-button").onclick = () => {
    filter.open = !filter.open;
    showInventory(stock, filter);
  };

  $("#sort").onchange = event => {
    filter.sort = event.target.value;
    showInventory(stock, filter);
  };

  $("#clear-search").onclick = () => {
    filter.search = "";
    filter.category = "All";
    filter.view = "all";
    filter.sort = "use-first";
    showInventory(stock, filter);
  };

}

function showResults(stock, filter) {

  $("#inventory-results").innerHTML = inventoryResults(stock, filter);
  $("#clear-search").hidden = !isFiltered(filter);

}

function isFiltered(filter) {

  return filter.search.trim() !== "" || filterCount(filter) > 0;

}

// How many of view, category and sort differ from the usual
function filterCount(filter) {

  return [filter.view !== "all", filter.category !== "All", filter.sort !== "use-first"].filter(Boolean).length;

}

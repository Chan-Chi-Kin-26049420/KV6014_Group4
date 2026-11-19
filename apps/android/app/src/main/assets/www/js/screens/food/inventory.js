import { route } from "../../data/state.js";
import { freeQuantity, getFoodStock, isShort, useFirstStorage } from "../../services/food.js";
import { ICONS } from "../../ui/assets.js";
import { addFoodButton, emptyState, foodImage, header, sectionHead, summaryBanner, tabbar } from "../../ui/components.js";
import { $, screenElement } from "../../ui/dom.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, qtyLabel } from "../../utils/format.js";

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

const LOCATION_ORDER = ["Refrigerator", "Freezer", "Pantry", "Counter"];

export function renderInventory() {

  tabbar("inventory");

  // Each visit starts with no search or category filter
  const view = VIEWS[route.params.view] ? route.params.view : "all";
  const filter = { search: "", category: "All", view, sort: "use-first", open: false };

  loadScreen({ frame: FRAME, label: "Loading your food…" }, () => getFoodStock(), ({ available }) => showInventory(available, filter));

}

function showInventory(stock, filter) {

  const categories = categoriesOf(stock);

  if (!categories.includes(filter.category)) {
    filter.category = "All";
  }

  paint(`
    ${FRAME}
    ${stock.length ? kitchenSummary(stock) : ""}
    <div class="search-row">
      <div class="search">${ICONS.search}<input id="search" aria-label="Search inventory" value="${escapeHtml(filter.search)}" placeholder="Search your food"></div>
      <button class="filter-button ${filterCount(filter) ? "on" : ""}" type="button" id="filter-button" aria-expanded="${filter.open}" aria-controls="filter-sheet">${ICONS.filter}<span>Filter${filterCount(filter) ? ` (${filterCount(filter)})` : ""}</span></button>
    </div>
    <div class="view-row" role="group" aria-label="Show">
      ${Object.entries(VIEWS).map(([key, label]) => `<button class="view-chip ${filter.view === key ? "on" : ""}" type="button" data-view-choice="${key}" aria-pressed="${filter.view === key}">${label}</button>`).join("")}
    </div>
    <button class="link clear-search" id="clear-search" ${isFiltered(filter) ? "" : "hidden"}>Clear search and filters</button>
    <div id="inventory-results">${inventoryResults(stock, filter)}</div>
    ${filter.open ? filterSheet(stock, filter, categories) : ""}`);

  bindInventory(stock, filter);

}

function kitchenSummary(stock) {

  const unplanned = stock.filter(storage => freeQuantity(storage) > 0).length;
  const useFirst = new Set(useFirstStorage(stock).map(storage => storage.name)).size;

  return summaryBanner("In your kitchen", [
    [String(stock.length), stock.length === 1 ? "food" : "foods"],
    [String(unplanned), "not planned"],
    [String(useFirst), "to use first"]
  ]);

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

  const matches = matchingStock(stock, filter);
  const title = VIEWS[filter.view];
  const [emptyTitle, emptyMessage, emptyAction, emptyRoute] = emptyText(filter);

  if (!matches.length) {
    return `
      ${sectionHead(title, '<span class="tiny">0 records</span>')}
      ${emptyState(emptyTitle, emptyMessage, emptyAction, emptyRoute)}`;
  }

  return `
    ${sectionHead(title, `<span class="tiny">${matches.length} ${matches.length === 1 ? "record" : "records"}</span>`)}
    <div class="inventory-groups">
      ${groupByLocation(matches).map(([location, records]) => `
        <section class="inventory-group">
          <div class="group-head"><h2>${escapeHtml(location)}</h2><span class="tiny">${records.length}</span></div>
          <div class="food-grid">${records.map(inventoryCard).join("")}</div>
        </section>`).join("")}
    </div>`;

}

function inventoryCard(storage) {

  const name = escapeHtml(storage.name);
  const amount = cardAmount(storage);
  const [tone, label] = mainTag(storage);

  return `
    <article class="food-card">
      <button class="food-card-open" type="button" data-go="food" data-id="${storage.storage_id}" aria-label="Open ${name}, ${escapeHtml(amount)}, ${label}">
        ${foodImage(storage.name)}
        <span class="food-card-copy">
          <span class="food-name">${name}</span>
          <span class="food-card-amount">${escapeHtml(amount)}</span>
          <span class="tag ${tone}">${label}</span>
        </span>
      </button>
      <button class="food-card-edit" type="button" data-go="edit-food" data-id="${storage.storage_id}" aria-label="Edit ${name}">${ICONS.pencil}</button>
    </article>`;

}

function cardAmount(storage) {

  const total = Number(storage.current_quantity);
  const free = freeQuantity(storage);

  if (free <= 0) {
    return `${qtyLabel(total, storage.unit)} · reserved`;
  }

  if (free < total) {
    return `${qtyLabel(free, storage.unit)} free`;
  }

  return qtyLabel(total, storage.unit);

}

function mainTag(storage) {

  if (storage.status !== "AVAILABLE") {
    return ["", storage.status === "CONSUMED" ? "Used up" : "Discarded"];
  }
  if (isShort(storage)) {
    return ["soon", "Short"];
  }
  if (storage.is_leftover) {
    return ["soon", "Leftover"];
  }
  if (storage.is_opened) {
    return ["soon", "Opened"];
  }
  if (storage.frozen_at) {
    return ["frozen", "Frozen"];
  }
  if (storage.food_state === "COOKED") {
    return ["ok", "Cooked"];
  }
  if (storage.is_converted) {
    return ["blue", "Made from"];
  }

  return ["ok", "Unopened"];

}

function groupByLocation(stock) {

  const groups = new Map();

  for (const storage of stock) {

    const location = storage.storage_location || "No location";

    if (!groups.has(location)) {
      groups.set(location, []);
    }

    groups.get(location).push(storage);

  }

  return [...groups.entries()].sort(([first], [second]) => {

    const firstIndex = LOCATION_ORDER.includes(first) ? LOCATION_ORDER.indexOf(first) : LOCATION_ORDER.length;
    const secondIndex = LOCATION_ORDER.includes(second) ? LOCATION_ORDER.indexOf(second) : LOCATION_ORDER.length;

    return firstIndex - secondIndex || first.localeCompare(second);

  });

}

function filterSheet(stock, filter, categories) {

  const matches = matchingStock(stock, filter);

  return `
    <div class="sheet-backdrop" data-close-filter></div>
    <section class="filter-sheet" id="filter-sheet" tabindex="-1" role="dialog" aria-modal="true" aria-labelledby="filter-title">
      <div class="sheet-head">
        <h2 id="filter-title">Filter food</h2>
        <button class="icon-btn ghost" type="button" data-close-filter aria-label="Close filters">${ICONS.close}</button>
      </div>
      ${categories.length > 2 ? `
        <p class="field-label">Category</p>
        <div class="chips mb16">
          ${categories.map(category => `<button class="chip ${filter.category === category ? "active" : ""}" type="button" data-category="${escapeHtml(category)}" aria-pressed="${filter.category === category}">${escapeHtml(category)}</button>`).join("")}
        </div>` : ""}
      <p class="field-label">Sort by</p>
      <div class="sort-choices">
        ${SORTS.map(([key, label]) => `<button class="sort-choice ${filter.sort === key ? "on" : ""}" type="button" data-sort-choice="${key}" aria-pressed="${filter.sort === key}">${label}</button>`).join("")}
      </div>
      <div class="sheet-actions">
        <button class="btn btn-soft" type="button" id="clear-filters">Clear all</button>
        <button class="btn btn-primary" type="button" data-close-filter>Show ${matches.length} ${matches.length === 1 ? "food" : "foods"}</button>
      </div>
    </section>`;

}

function categoriesOf(stock) {

  return ["All", ...new Set(stock.map(storage => storage.category).filter(Boolean))];

}

function matchingStock(stock, filter) {

  const query = filter.search.trim().toLowerCase();

  return sortStock(stock.filter(storage => inView(storage, filter.view)
    && storage.name.toLowerCase().includes(query)
    && (filter.category === "All" || storage.category === filter.category)), filter.sort);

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
      const first = useFirstStorage(stock);
      const rest = stock.filter(storage => !first.includes(storage)).sort(byName);
      return [...first, ...rest];
    }
  }

}

function bindInventory(stock, filter) {

  $("#search").oninput = event => {
    filter.search = event.target.value;
    showResults(stock, filter);
  };

  screenElement.querySelectorAll("[data-view-choice]").forEach(button => {
    button.onclick = () => {
      filter.view = button.dataset.viewChoice;
      showInventory(stock, filter);
    };
  });

  $("#filter-button").onclick = () => {
    filter.open = true;
    showInventory(stock, filter);
    $("#filter-sheet")?.focus();
  };

  screenElement.querySelectorAll("[data-close-filter]").forEach(button => {
    button.onclick = () => {
      filter.open = false;
      showInventory(stock, filter);
      $("#filter-button")?.focus();
    };
  });

  screenElement.querySelectorAll("[data-category]").forEach(button => {
    button.onclick = () => {
      filter.category = button.dataset.category;
      showInventory(stock, filter);
      $("#filter-sheet")?.focus();
    };
  });

  screenElement.querySelectorAll("[data-sort-choice]").forEach(button => {
    button.onclick = () => {
      filter.sort = button.dataset.sortChoice;
      showInventory(stock, filter);
      $("#filter-sheet")?.focus();
    };
  });

  const clearSheet = $("#clear-filters");

  if (clearSheet) {
    clearSheet.onclick = () => {
      clearFilters(filter);
      filter.open = true;
      showInventory(stock, filter);
      $("#filter-sheet")?.focus();
    };
  }

  $("#clear-search").onclick = () => {
    clearFilters(filter);
    showInventory(stock, filter);
  };

}

function showResults(stock, filter) {

  $("#inventory-results").innerHTML = inventoryResults(stock, filter);
  $("#clear-search").hidden = !isFiltered(filter);

}

function clearFilters(filter) {

  filter.search = "";
  filter.category = "All";
  filter.view = "all";
  filter.sort = "use-first";

}

function isFiltered(filter) {

  return filter.search.trim() !== "" || filter.view !== "all" || filterCount(filter) > 0;

}

function filterCount(filter) {

  return [filter.category !== "All", filter.sort !== "use-first"].filter(Boolean).length;

}

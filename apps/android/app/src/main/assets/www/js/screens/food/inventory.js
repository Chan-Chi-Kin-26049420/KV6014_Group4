import { getFoodStock } from "../../services/food.js";
import { ICONS } from "../../ui/assets.js";
import { addFoodButton, emptyState, foodImage, header, statusTags, tabbar } from "../../ui/components.js";
import { $, screenElement } from "../../ui/dom.js";
import { loadScreen, paint } from "../../ui/screen.js";
import { escapeHtml, qtyLabel } from "../../utils/format.js";

const FRAME = header("Inventory", addFoodButton());

export function renderInventory() {

  tabbar("inventory");

  // Each visit starts with no search or category filter
  const filter = { search: "", category: "All" };

  loadScreen({ frame: FRAME, label: "Loading your food…" }, () => getFoodStock(), ({ available }) => showInventory(available, filter));

}

// Filtering redraws from the loaded records without another request
function showInventory(stock, filter) {
  const categories = ["All", ...new Set(stock.map(storage => storage.category).filter(Boolean))];

  if (!categories.includes(filter.category)) {
    filter.category = "All";
  }

  paint(`
    ${FRAME}
    <div class="search">${ICONS.search}<input id="search" aria-label="Search inventory" value="${escapeHtml(filter.search)}" placeholder="Search your food"></div>
    <button class="link clear-search" id="clear-search" ${isFiltered(filter) ? "" : "hidden"}>Clear search and filters</button>
    <div class="chips mb16">
      ${categories.map(category => `<button class="chip ${filter.category === category ? "active" : ""}" data-category="${escapeHtml(category)}" aria-pressed="${filter.category === category}">${escapeHtml(category)}</button>`).join("")}
    </div>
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
  const matches = stock.filter(storage => storage.name.toLowerCase().includes(query)
    && (filter.category === "All" || storage.category === filter.category));

  return `
    <div class="section-head"><h2>Your food</h2><span class="tiny">${matches.length} records</span></div>
    <div class="food-grid">${matches.map(foodTile).join("")}</div>
    ${matches.length ? "" : emptyState("No matching food", "Try another search or category, or add a new food record.", "Add food", "add-food")}`;

}

function foodTile(storage) {

  return `
    <button class="food-card food-tile" data-go="food" data-id="${storage.storage_id}">
      ${foodImage(storage.name)}
      <span class="food-card-body">
        <span class="food-name">${escapeHtml(storage.name)}</span>
        <span class="food-meta">${qtyLabel(storage.current_quantity, storage.unit)}</span>
        <span class="row between gap8 food-card-foot">${statusTags(storage)}<span class="tiny">${escapeHtml(storage.storage_location || "No location")}</span></span>
      </span>
    </button>`;

}

function bindInventory(stock, filter) {

  // Update only the results so the search box keeps focus while typing
  $("#search").oninput = event => {
    filter.search = event.target.value;
    $("#inventory-results").innerHTML = inventoryResults(stock, filter);
    $("#clear-search").hidden = !isFiltered(filter);
  };

  screenElement.querySelectorAll("[data-category]").forEach(button => {
    button.onclick = () => {
      filter.category = button.dataset.category;
      showInventory(stock, filter);
    };
  });

  bindClearSearch(stock, filter);

}

function bindClearSearch(stock, filter) {

  $("#clear-search").onclick = () => {
    filter.search = "";
    filter.category = "All";
    showInventory(stock, filter);
  };

}

function isFiltered(filter) {

  return filter.search.trim() !== "" || filter.category !== "All";

}

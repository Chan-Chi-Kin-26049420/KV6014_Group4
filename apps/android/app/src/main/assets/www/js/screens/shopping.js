import { getFoodStock, openedStorage } from "../services/food.js";
import { getMeals, plannedMeals } from "../services/meals.js";
import { ICONS } from "../ui/assets.js";
import { emptyState, foodList, header, heroStats, mutedCard, sectionHead, tabbar } from "../ui/components.js";
import { loadScreen, paint } from "../ui/screen.js";

export function renderShopping() {

  tabbar("shopping");

  const frame = header("Shopping & pantry check");

  loadScreen({ frame, label: "Checking your kitchen…" }, async () => {

    const [stock, meals] = await Promise.all([getFoodStock({ unplanned: true }), getMeals()]);
    return { stock, meals };

  }, ({ stock, meals }) => paint(`
    ${frame}

    <section class="hero shopping-hero">
      ${ICONS.leaf}
      <div class="hero-kicker">${ICONS.shopping}<span>Before you buy</span></div>
      <h2>Shop your kitchen first.</h2>
      <p>Check quantities and planned meals before adding more.</p>
      ${heroStats([
        [stock.available.length, "at home"],
        [stock.unplanned.length, "food to plan"],
        [plannedMeals(meals).length, "meals planned"]
      ])}
    </section>

    ${stock.available.length ? "" : emptyState("Start with what you have", "Record food at home before checking what to buy.", "Add food at home", "add-food")}

    ${sectionHead("Opened & leftovers", '<button class="link" data-go="inventory">See all</button>')}
    ${foodList(openedStorage(stock.available).slice(0, 3), mutedCard("No opened food or leftovers recorded."))}

    ${sectionHead("Food still to plan", '<button class="link" data-go="meals">Meals ›</button>')}
    ${foodList(stock.unplanned.slice(0, 3), mutedCard("No unreserved food."))}

    <button class="btn btn-primary mt16 mb16" data-go="inventory">Check inventory</button>
    <p class="muted">Shopping lists are not available yet.</p>`));

}

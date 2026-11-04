import { getFoodNeeds, getFoodStock, useFirstStorage } from "../services/food.js";
import { ICONS } from "../ui/assets.js";
import { foodList, fridgeNote, header, mutedCard, sectionHead, tabbar } from "../ui/components.js";
import { loadScreen, paint } from "../ui/screen.js";
import { qtyLabel } from "../utils/format.js";

export function renderShopping() {

  tabbar("shopping");

  const frame = header("Shopping");

  loadScreen({ frame, label: "Checking your kitchen…" }, async () => {

    const [stock, needs] = await Promise.all([getFoodStock(), getFoodNeeds()]);
    return { available: stock.available, needs };

  }, ({ available, needs }) => {

    // The list is the note on the fridge: what planned meals still need
    const lines = needs.length
      ? needs.map(need => ({
        label: need.name,
        value: `Buy ${qtyLabel(need.quantity, need.unit)} for ${need.meals.join(", ")}`,
        tone: "buy"
      }))
      : [{ label: "All set", value: "Nothing to buy for your planned meals." }];

    paint(`
      ${frame}
      ${fridgeNote("Shopping list", lines, "shopping")}

      ${sectionHead("Use what you have first", `<button class="link" data-go="inventory">Inventory ${ICONS.chevron}</button>`)}
      ${foodList(useFirstStorage(available).slice(0, 3), mutedCard("Nothing waiting to be used."))}

      <p class="tiny mt16">Shopping plans you can edit are coming later. This list only covers food reserved for meals.</p>`);

  });

}

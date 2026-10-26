import { header, tabbar } from "../ui/components.js";
import { screenElement } from "../ui/dom.js";

export function renderShopping() {
  tabbar("shopping");
  screenElement.innerHTML = `${header("Shopping")}
    <section class="banner"><h3>Check what you have before you shop</h3><p class="banner-note">Review your stock and reservations before buying more.</p></section>
    <button class="btn btn-primary mt16 mb16" data-go="pantry">Check inventory</button>
    <div class="card"><h2 class="mb8">Shopping plans</h2><p class="muted">Creating shopping lists and reconciling purchases are not available yet.</p></div>`;
}

import { route, setRoute } from "../data/state.js";
import { screenElement } from "./dom.js";
import { render } from "./router.js";

export function go(name, params = {}, push = true) {

  setRoute({ name, params });

  const hash = `#/${name}${params.id ? "/" + params.id : ""}${params.date ? "?date=" + params.date : ""}`;

  if (push) {
    window.history.pushState({ ...route }, "", hash);
  } else {
    window.history.replaceState({ ...route }, "", hash);
  }

  render();

  screenElement.scrollTop = 0;

}

import { route, setRoute } from "../data/state.js";
import { screenEl } from "./dom.js";
import { render } from "./router.js";

export function go(name, params = {}, push = true) {
  setRoute({ name, params });
  if (push) {
    const hash = `#/${name}${params.id ? "/" + params.id : ""}${params.date ? "?date=" + params.date : ""}`;
    history.pushState({ ...route }, "", hash);
  }
  render();
  screenEl.scrollTop = 0;
}

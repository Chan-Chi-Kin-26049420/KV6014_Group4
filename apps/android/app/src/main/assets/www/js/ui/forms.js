import { ui } from "../data/state.js";
import { toast } from "./components.js";

export async function submitForm(element, operation, errorElement = element.querySelector(".error")) {

  if (ui.busy) {
    toast("Please wait for the current change to finish.");
    return;
  }

  ui.busy = true;

  const buttons = (element.matches("button") ? [element] : [...element.querySelectorAll('button[type="submit"]')])
    .map(button => ({ button, disabled: button.disabled }));

  buttons.forEach(({ button }) => button.disabled = true);

  if (errorElement) {
    errorElement.hidden = true;
  }

  try {
    await operation();
  } catch (failure) {

    if (errorElement?.isConnected) {
      errorElement.textContent = failure.message;
      errorElement.hidden = false;
      errorElement.scrollIntoView({ block: "nearest", behavior: "smooth" });
    } else {
      toast(failure.message);
    }

  } finally {
    ui.busy = false;
    buttons.forEach(({ button, disabled }) => button.disabled = disabled);
  }

}

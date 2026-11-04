import { ui } from "../data/state.js";
import { toast } from "./components.js";

// Run one form or button action at a time and show any failure next to it
export async function submitForm(element, operation, errorElement = element.querySelector(".error")) {

  if (ui.busy) {
    return;
  }

  ui.busy = true;

  const buttons = (element.matches("button") ? [element] : [...element.querySelectorAll('button[type="submit"]')])
    .map(button => ({ button, disabled: button.disabled }));

  buttons.forEach(({ button }) => button.disabled = true);

  // Hide any existing error message
  if (errorElement) {
    errorElement.hidden = true;
  }

  try {
    await operation();
  } catch (failure) {

    // Fall back to a toast when the screen has no error message or has been replaced
    if (errorElement?.isConnected) {
      errorElement.textContent = failure.message;
      errorElement.hidden = false;
    } else {
      toast(failure.message);
    }

  } finally {
    ui.busy = false;
    buttons.forEach(({ button, disabled }) => button.disabled = disabled);
  }

}

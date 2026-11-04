import { ui } from "../data/state.js";

export async function submitForm(form, operation) {

  if (ui.busy) return;

  ui.busy = true;

  const buttons = [...form.querySelectorAll('button[type="submit"]')]
    .map(button => ({ button, disabled: button.disabled }));
  const error = form.querySelector('.error');

  buttons.forEach(({ button }) => button.disabled = true);

  // Hide any existing error message
  if (error) error.hidden = true;

  try { 
    await operation(); 
  } catch (failure) {
    if (error) { 
      error.textContent = failure.message; 
      error.hidden = false; 
    }
  } finally {
    ui.busy = false;
    buttons.forEach(({ button, disabled }) => button.disabled = disabled);
  }
}

let listener = null;

window.addEventListener("foodplan-speech", event => {
  listener?.(event.detail);
});

export function isSpeechAvailable() {

  try {
    return Boolean(window.FoodPlanSpeech?.isAvailable());
  } catch {
    return false;
  }

}

export function startSpeech(onEvent) {

  listener = onEvent;
  window.FoodPlanSpeech.start();

}

export function stopSpeech() {

  window.FoodPlanSpeech?.stop();

}

export function forgetSpeech(onEvent) {

  if (listener === onEvent) {
    listener = null;
  }

}

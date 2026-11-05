// Speech-to-text from the Android app (window.FoodPlanSpeech); the phone turns speech into text
// and only the text reaches this page. A browser without the app has no microphone button.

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

// Events are { type, text }: listening, partial, result, error or end
export function startSpeech(onEvent) {

  listener = onEvent;
  window.FoodPlanSpeech.start();

}

// Stop listening and keep what was heard so far; the result still arrives
export function stopSpeech() {

  window.FoodPlanSpeech?.stop();

}

// Stop sending events to a screen that has closed
export function forgetSpeech(onEvent) {

  if (listener === onEvent) {
    listener = null;
  }

}

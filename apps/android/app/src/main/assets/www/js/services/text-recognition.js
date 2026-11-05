// Text recognition from the Android app (window.FoodPlanText): the phone reads a photo's text
// and the photo never leaves it. A browser without the app cannot read receipts.

const waiting = new Map();
let lastRequest = 0;

window.addEventListener("foodplan-text", event => {

  const { request, type, value } = event.detail;
  const done = waiting.get(request);

  if (!done) {
    return;
  }

  waiting.delete(request);

  if (type === "result") {
    done.resolve(value);
  } else {
    done.reject(new Error(value));
  }

});

export function isTextRecognitionAvailable() {

  try {
    return Boolean(window.FoodPlanText?.isAvailable());
  } catch {
    return false;
  }

}

// Lines of text with their position on the photo: { text, left, top, right, bottom }
export function readPhotoText(photo) {

  const request = ++lastRequest;

  return new Promise((resolve, reject) => {
    waiting.set(request, { resolve, reject });
    window.FoodPlanText.read(request, photo);
  });

}

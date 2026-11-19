const waiting = new Map();
let lastRequest = 0;

// Stop waiting when the phone never answers
const TIMEOUT_MS = 20000;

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

export function readPhotoText(photo) {

  const request = ++lastRequest;

  return new Promise((resolve, reject) => {

    const timer = setTimeout(() => {
      if (waiting.delete(request)) {
        reject(new Error("Reading the photo took too long. Try again or type what you bought."));
      }
    }, TIMEOUT_MS);

    const finish = (callback, value) => {
      clearTimeout(timer);
      callback(value);
    };

    waiting.set(request, {
      resolve: value => finish(resolve, value),
      reject: error => finish(reject, error)
    });

    try {
      window.FoodPlanText.read(request, photo);
    } catch {
      waiting.delete(request);
      clearTimeout(timer);
      reject(new Error("The photo could not be read. Try again or type what you bought."));
    }

  });

}

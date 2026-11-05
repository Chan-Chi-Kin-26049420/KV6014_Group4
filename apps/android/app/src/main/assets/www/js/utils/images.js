const MAX_SIDE = 2400;
const QUALITY = 0.85;

export async function photoDataUrl(file) {

  if (!file?.type.startsWith("image/")) {
    throw new Error("Choose a photo of your receipt.");
  }

  if (typeof createImageBitmap !== "function") {
    return readDataUrl(file);
  }

  let bitmap;

  try {
    bitmap = await createImageBitmap(file);
  } catch {
    throw new Error("This photo could not be opened. Try another one.");
  }

  const scale = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bitmap.width * scale);
  canvas.height = Math.round(bitmap.height * scale);
  canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  bitmap.close();

  return canvas.toDataURL("image/jpeg", QUALITY);

}

function readDataUrl(file) {

  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error("This photo could not be opened. Try another one."));
    reader.readAsDataURL(file);
  });

}

// Fixed choices match the database CHECK constraints

export const MEAL_TYPES = ["BREAKFAST", "LUNCH", "DINNER", "SNACK"];

export const FOOD_STATES = ["RAW", "COOKED"];

export const STOCK_ACTIONS = ["CONSUMED", "DISCARDED"];

export const DIETS = [
  ["VEGETARIAN", "Vegetarian"],
  ["VEGAN", "Vegan"],
  ["WEIGHT_LOSS", "Weight loss"],
  ["DIGEST_FRIENDLY", "Easy to digest"],
  ["LOW_SUGAR", "Low sugar"],
  ["LOW_SALT", "Low salt"]
];

// Suggested units, categories and locations

const COMMON_UNITS = ["g", "kg", "ml", "l", "piece", "bag", "cup"];

const COMMON_CATEGORIES = ["Vegetables", "Fruit", "Meat", "Seafood", "Eggs", "Dairy", "Grains", "Drinks", "Snacks"];

const COMMON_LOCATIONS = ["Refrigerator", "Freezer", "Pantry", "Counter"];

// Suggest common values first, then any custom values the household already uses

export function unitOptions(used = []) {
  return mergeOptions(COMMON_UNITS, used);
}

export function categoryOptions(used = []) {
  return mergeOptions(COMMON_CATEGORIES, used);
}

export function locationOptions(used = []) {
  return mergeOptions(COMMON_LOCATIONS, used);
}

function mergeOptions(common, used) {

  const options = new Map();

  for (const value of [...common, ...used]) {
    const text = value?.trim();
    if (text && !options.has(text.toLowerCase())) {
      options.set(text.toLowerCase(), text);
    }
  }

  return [...options.values()];

}

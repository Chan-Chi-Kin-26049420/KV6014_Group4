import { isFoodNamed } from "../utils/food-names.js";

// Emoji and tint for food without a bundled drawing, matched by exact name
const FOOD_PICTURES = {
  Spinach: ["🥬", "#dcecdc"],
  "Brown eggs": ["🥚", "#f3e7d4"],
  Egg: ["🥚", "#f3e7d4"],
  Eggs: ["🥚", "#f3e7d4"],
  Milk: ["🥛", "#e7eef6"],
  Tofu: ["🧈", "#efe8d8"],
  Pork: ["🥩", "#efe0d4"],
  Avocado: ["🥑", "#dceee0"],
  Salmon: ["🐟", "#f3ddd4"],
  Fish: ["🐟", "#e2edf3"],
  "Rice cakes": ["🍘", "#efe6d6"],
  "Greek yogurt": ["🥣", "#e8f0ea"],
  "Olive oil": ["🫒", "#e7ecd4"],
  "Cherry tomatoes": ["🍅", "#f3ddd8"],
  Tomato: ["🍅", "#f3ddd8"],
  Chicken: ["🍗", "#f0ddd3"],
  Rice: ["🍚", "#f0ebdd"],
  Carrot: ["🥕", "#f5e3d2"],
  Cheese: ["🧀", "#f6e7c8"],
  Oatmeal: ["🥣", "#efe4d0"],
  Bread: ["🍞", "#f2e3cc"],
  Apple: ["🍎", "#f4dfdc"],
  Banana: ["🍌", "#f6edcf"],
  Broccoli: ["🥦", "#dfeedd"],
  Potato: ["🥔", "#efe7d4"],
  Onion: ["🧅", "#eee4e0"],
  Garlic: ["🧄", "#efe9dc"],
  Lemon: ["🍋", "#f6f0cc"],
  Beef: ["🥩", "#eeddd7"],
  Shrimp: ["🍤", "#f4dfd8"],
  Yogurt: ["🥣", "#e8f0ea"],
  Butter: ["🧈", "#f7eccd"],
  Pasta: ["🍝", "#f3e7d5"],
  Noodles: ["🍜", "#f2e8d4"]
};

const DEFAULT_PICTURE = ["🥗", "#e7f3ea"];

const FOOD_IMAGE_RULES = [
  ["cherry tomato", "cherry-tomatoes"],
  ["rice cake", "rice-cakes"],
  ["greek yogurt", "yogurt"],
  ["olive oil", "olive-oil"],
  ["semi skimmed milk", "milk"],
  ["brown egg", "eggs"],
  ["chicken curry", "chicken-curry"],
  ["tofu", "tofu"],
  ["spinach", "spinach"],
  ["pork", "pork"],
  ["avocado", "avocado"],
  ["salmon", "salmon"],
  ["fish", "fish"],
  ["yogurt", "yogurt"],
  ["tomato", "tomato"],
  ["chicken", "chicken"],
  ["rice", "rice"],
  ["carrot", "carrot"],
  ["cheese", "cheese"],
  ["oatmeal", "oatmeal"],
  ["bread", "bread"],
  ["apple", "apple"],
  ["banana", "banana"],
  ["broccoli", "broccoli"],
  ["potato", "potato"],
  ["onion", "onion"],
  ["garlic", "garlic"],
  ["lemon", "lemon"],
  ["beef", "beef"],
  ["shrimp", "shrimp"],
  ["butter", "butter"],
  ["pasta", "pasta"],
  ["noodle", "noodles"],
  ["egg", "eggs"],
  ["milk", "milk"]
];

const FOOD_IMAGE_FILES = new Set([
  "apple", "avocado", "banana", "beef", "bread", "broccoli", "butter",
  "carrot", "cheese", "cherry-tomatoes", "chicken", "chicken-curry",
  "eggs", "fish", "garlic", "lemon", "milk", "noodles", "oatmeal",
  "olive-oil", "onion", "pasta", "pork", "potato", "rice", "rice-cakes",
  "salmon", "shrimp", "spinach", "tofu", "tomato", "yogurt"
]);

export const ICONS = {
  home: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>',
  inventory: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 6a4 4 0 0 1 4-4h6a4 4 0 0 1 4 4v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6Z"/><path d="M5 10h14"/><path d="M15 7v6"/></svg>',
  meals: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2"/><path d="M7 2v20"/><path d="M21 15V2a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3Zm0 0v7"/></svg>',
  shopping: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 11-1 9"/><path d="m19 11-4-7"/><path d="M2 11h20"/><path d="m3.5 11 1.6 7.4a2 2 0 0 0 2 1.6h9.8a2 2 0 0 0 2-1.6l1.7-7.4"/><path d="M4.5 15.5h15"/><path d="m5 11 4-7"/><path d="m9 11 1 9"/></svg>',
  profile: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>',
  plus: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14"/><path d="M12 5v14"/></svg>',
  pencil: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/><path d="m15 5 4 4"/></svg>',
  close: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>',
  snowflake: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="2" x2="22" y1="12" y2="12"/><line x1="12" x2="12" y1="2" y2="22"/><path d="m20 16-4-4 4-4"/><path d="m4 8 4 4-4 4"/><path d="m16 4-4 4-4-4"/><path d="m8 20 4-4 4 4"/></svg>',
  back: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6"/></svg>',
  forward: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6"/></svg>',
  chevronDown: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>',
  filter: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="21" x2="14" y1="4" y2="4"/><line x1="10" x2="3" y1="4" y2="4"/><line x1="21" x2="12" y1="12" y2="12"/><line x1="8" x2="3" y1="12" y2="12"/><line x1="21" x2="16" y1="20" y2="20"/><line x1="12" x2="3" y1="20" y2="20"/><line x1="14" x2="14" y1="2" y2="6"/><line x1="8" x2="8" y1="10" y2="14"/><line x1="16" x2="16" y1="18" y2="22"/></svg>',
  search: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m21 21-4.34-4.34"/><circle cx="11" cy="11" r="8"/></svg>',
  chevron: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6"/></svg>',
  send: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.714 3.048a.498.498 0 0 0-.683.627l2.843 7.627a2 2 0 0 1 0 1.396l-2.842 7.627a.498.498 0 0 0 .682.627l18-8.5a.5.5 0 0 0 0-.904z"/><path d="M6 12h16"/></svg>',
  mic: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M19 10v1a7 7 0 0 1-14 0v-1"/><path d="M12 18v4"/></svg>',
  camera: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3z"/><circle cx="12" cy="13" r="3"/></svg>',
  bell: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10.268 21a2 2 0 0 0 3.464 0"/><path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/></svg>',
  calendar: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 2v3"/><path d="M16 2v3"/><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/><path d="M8 13h.01"/><path d="M12 13h.01"/><path d="M16 13h.01"/><path d="M8 17h.01"/><path d="M12 17h.01"/><path d="M16 17h.01"/></svg>',
  leaf: '<svg class="leaf" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 20a10 10 0 0010-10 25.9 25.9 0 00-1.04-7.281 1 1 0 00-1.755-.325C15.833 5.5 13 5.5 9.8 6.1A7 7 0 0011 20"/><path d="M2 21a5 5 0 012.911-4.544C7.613 15.212 8.351 15.24 11 13"/></svg>',
  fridge: `<svg viewBox="0 0 220 180" fill="none">
    <rect x="62" y="18" width="96" height="132" rx="16" fill="#dfe8df" stroke="#9eb39f" stroke-width="3"/>
    <rect x="70" y="26" width="80" height="52" rx="8" fill="#f7faf7"/>
    <rect x="70" y="86" width="80" height="54" rx="8" fill="#f7faf7"/>
    <rect x="78" y="38" width="8" height="22" rx="4" fill="#8aa58c"/>
    <rect x="78" y="100" width="8" height="22" rx="4" fill="#8aa58c"/>
    <circle cx="148" cy="148" r="16" fill="#3d8c55"/>
    <path d="M148 136c8 8 14 16 12 26" stroke="#245c36" stroke-width="2"/>
    <rect x="52" y="142" width="28" height="10" rx="3" fill="#d7c39a"/>
  </svg>`
};

const pictureOf = name => FOOD_PICTURES[name] || DEFAULT_PICTURE;

// The bundled drawing for a food, or null when the name has no match
export function foodImageFile(name) {

  const rule = FOOD_IMAGE_RULES.find(([phrase, slug]) => isFoodNamed(name, phrase) && FOOD_IMAGE_FILES.has(slug));
  return rule ? `${rule[1]}.webp` : null;

}

export const emoji = name => pictureOf(name)[0];

export const tintStyle = name => `background:${pictureOf(name)[1]};`;

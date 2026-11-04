// Food pictures matched by name: [emoji, background tint, optional Unsplash photo id]
const FOOD_PICTURES = {
  Spinach: ["🥬", "#dcecdc", "1576045057995-568fce2e10d8"],
  "Brown eggs": ["🥚", "#f3e7d4", "1582722872445-44dc5f7e3c8f"],
  Egg: ["🥚", "#f3e7d4", "1582722872445-44dc5f7e3c8f"],
  Eggs: ["🥚", "#f3e7d4", "1582722872445-44dc5f7e3c8f"],
  Milk: ["🥛", "#e7eef6", "1550583724-b2692b85b150"],
  Tofu: ["🧈", "#efe8d8", "1609501676725-7186f3a47f1c"],
  Pork: ["🥩", "#efe0d4", "1544025162-d76694265947"],
  Avocado: ["🥑", "#dceee0", "1523049673857-eb18f1d7b578"],
  Salmon: ["🐟", "#f3ddd4", "1467003909585-2f8a72700288"],
  Fish: ["🐟", "#e2edf3", "1467003909585-2f8a72700288"],
  "Rice cakes": ["🍘", "#efe6d6", "1512058564366-18510be2db19"],
  "Greek yogurt": ["🥣", "#e8f0ea", "1488477183347-91227d6d877c"],
  "Olive oil": ["🫒", "#e7ecd4", "1474979266404-7eaacbcd87c5"],
  "Cherry tomatoes": ["🍅", "#f3ddd8", "1546094096-0df4bcaaa337"],
  Tomato: ["🍅", "#f3ddd8", "1546094096-0df4bcaaa337"],
  Chicken: ["🍗", "#f0ddd3", "1604908176997-125f25cc6f3d"],
  Rice: ["🍚", "#f0ebdd", "1586201375761-83865001e31c"],
  Carrot: ["🥕", "#f5e3d2", "1447175008436-054170c2e979"],
  Cheese: ["🧀", "#f6e7c8", "1452195100486-9cc805987862"],
  Oatmeal: ["🥣", "#efe4d0", "1517673132405-a56a62b18caf"],
  Bread: ["🍞", "#f2e3cc", "1509440159596-0249088772ff"],
  Apple: ["🍎", "#f4dfdc", "1560806887-1e4cd0b6cbd6"],
  Banana: ["🍌", "#f6edcf", "1571771894821-ce9b6c11b08e"],
  Broccoli: ["🥦", "#dfeedd", "1459411621453-7b03977f4bfc"],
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

export const ICONS = {
  home: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 10.5L12 3.5l8.5 7V20a1 1 0 01-1 1H15v-6H9v6H4.5a1 1 0 01-1-1v-9.5z"/></svg>',
  inventory: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 4h10a3 3 0 013 3v13H7a2 2 0 01-2-2V4z"/><path d="M5 4a2 2 0 00-2 2v12"/><path d="M9 8h6M9 12h6M9 16h4"/></svg>',
  meals: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="5.5" y="3.5" width="13" height="17" rx="2.5"/><path d="M9 8h6M9 12h6M9 16h4"/></svg>',
  shopping: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5.5 8h13l-1.1 11.2a1 1 0 01-1 .8H7.6a1 1 0 01-1-.8L5.5 8z"/><path d="M9 8V7a3 3 0 016 0v1"/></svg>',
  profile: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="3.2"/><path d="M5 19c1.2-3.2 3.8-5 7-5s5.8 1.8 7 5"/></svg>',
  plus: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>',
  back: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 6l-6 6 6 6"/></svg>',
  search: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3-3"/></svg>',
  chevron: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6"/></svg>',
  clock: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>',
  leaf: '<svg class="leaf" viewBox="0 0 48 48" fill="none"><path d="M10 28c8-16 28-20 30-20-2 14-8 28-24 30-8 1-12-4-6-10z" fill="rgba(255,255,255,.9)"/><path d="M16 30c6-4 12-12 18-18" stroke="#2f6f45" stroke-width="2"/></svg>',
  leafSmall: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 14c4-8 14-10 15-10-1 7-4 14-12 15-4 .5-6-2-3-5z"/><path d="M8 15c3-2 6-6 9-9"/></svg>',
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

export const emoji = name => pictureOf(name)[0];

export const photoStyle = name => `background:${pictureOf(name)[1]};position:relative;`;

export const photoImg = name => {
  const photo = pictureOf(name)[2];
  return photo ? `<img alt="" src="https://images.unsplash.com/photo-${photo}?auto=format&fit=crop&w=800&q=60" onerror="this.remove()">` : "";
};

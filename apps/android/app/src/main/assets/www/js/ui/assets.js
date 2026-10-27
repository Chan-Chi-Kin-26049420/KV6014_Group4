// ===== 視覺素材 =====
// EMOJI / TINT / PHOTOS 都是"按食物英文名查表"：
// 有對應圖片就用 Unsplash 照片，沒有就回退到 emoji + 顏色塊。
// 這樣後端不需要存圖片，介面也不會因為缺圖而空白。

export const EMOJI = {
  Spinach: "🥬", "Brown eggs": "🥚", Egg: "🥚", Eggs: "🥚", Milk: "🥛", Tofu: "🧈", Pork: "🥩",
  Avocado: "🥑", Salmon: "🐟", Fish: "🐟", "Rice cakes": "🍘", "Greek yogurt": "🥣",
  "Olive oil": "🫒", "Cherry tomatoes": "🍅", Tomato: "🍅", Chicken: "🍗", Rice: "🍚", Carrot: "🥕",
  Cheese: "🧀", Oatmeal: "🥣", Bread: "🍞", Apple: "🍎", Banana: "🍌", Broccoli: "🥦",
  Potato: "🥔", Onion: "🧅", Garlic: "🧄", Lemon: "🍋", Beef: "🥩", Shrimp: "🍤",
  Yogurt: "🥣", Butter: "🧈", Pasta: "🍝", Noodles: "🍜", default: "🥗"
};

export const TINT = {
  Spinach: "#dcecdc", "Brown eggs": "#f3e7d4", Egg: "#f3e7d4", Eggs: "#f3e7d4",
  Milk: "#e7eef6", Tofu: "#efe8d8", Pork: "#efe0d4", Avocado: "#dceee0",
  Salmon: "#f3ddd4", Fish: "#e2edf3", "Rice cakes": "#efe6d6",
  "Greek yogurt": "#e8f0ea", "Olive oil": "#e7ecd4", "Cherry tomatoes": "#f3ddd8",
  Tomato: "#f3ddd8", Cheese: "#f6e7c8", Oatmeal: "#efe4d0", Chicken: "#f0ddd3",
  Rice: "#f0ebdd", Carrot: "#f5e3d2", Bread: "#f2e3cc", Apple: "#f4dfdc",
  Banana: "#f6edcf", Broccoli: "#dfeedd", Potato: "#efe7d4", Onion: "#eee4e0",
  Garlic: "#efe9dc", Lemon: "#f6f0cc", Beef: "#eeddd7", Shrimp: "#f4dfd8",
  Yogurt: "#e8f0ea", Butter: "#f7eccd", Pasta: "#f3e7d5", Noodles: "#f2e8d4",
  default: "#e7f3ea"
};

export const PHOTOS = {
  Spinach: "https://images.unsplash.com/photo-1576045057995-568fce2e10d8?auto=format&fit=crop&w=800&q=60",
  "Brown eggs": "https://images.unsplash.com/photo-1582722872445-44dc5f7e3c8f?auto=format&fit=crop&w=800&q=60",
  Egg: "https://images.unsplash.com/photo-1582722872445-44dc5f7e3c8f?auto=format&fit=crop&w=800&q=60",
  Eggs: "https://images.unsplash.com/photo-1582722872445-44dc5f7e3c8f?auto=format&fit=crop&w=800&q=60",
  Milk: "https://images.unsplash.com/photo-1550583724-b2692b85b150?auto=format&fit=crop&w=800&q=60",
  Tofu: "https://images.unsplash.com/photo-1609501676725-7186f3a47f1c?auto=format&fit=crop&w=800&q=60",
  Pork: "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=800&q=60",
  Avocado: "https://images.unsplash.com/photo-1523049673857-eb18f1d7b578?auto=format&fit=crop&w=800&q=60",
  Salmon: "https://images.unsplash.com/photo-1467003909585-2f8a72700288?auto=format&fit=crop&w=800&q=60",
  Fish: "https://images.unsplash.com/photo-1467003909585-2f8a72700288?auto=format&fit=crop&w=800&q=60",
  "Rice cakes": "https://images.unsplash.com/photo-1512058564366-18510be2db19?auto=format&fit=crop&w=800&q=60",
  "Greek yogurt": "https://images.unsplash.com/photo-1488477183347-91227d6d877c?auto=format&fit=crop&w=800&q=60",
  "Olive oil": "https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?auto=format&fit=crop&w=800&q=60",
  "Cherry tomatoes": "https://images.unsplash.com/photo-1546094096-0df4bcaaa337?auto=format&fit=crop&w=800&q=60",
  Tomato: "https://images.unsplash.com/photo-1546094096-0df4bcaaa337?auto=format&fit=crop&w=800&q=60",
  Cheese: "https://images.unsplash.com/photo-1452195100486-9cc805987862?auto=format&fit=crop&w=800&q=60",
  Oatmeal: "https://images.unsplash.com/photo-1517673132405-a56a62b18caf?auto=format&fit=crop&w=800&q=60",
  Chicken: "https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?auto=format&fit=crop&w=800&q=60",
  Carrot: "https://images.unsplash.com/photo-1447175008436-054170c2e979?auto=format&fit=crop&w=800&q=60",
  Rice: "https://images.unsplash.com/photo-1586201375761-83865001e31c?auto=format&fit=crop&w=800&q=60",
  Bread: "https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=800&q=60",
  Apple: "https://images.unsplash.com/photo-1560806887-1e4cd0b6cbd6?auto=format&fit=crop&w=800&q=60",
  Banana: "https://images.unsplash.com/photo-1571771894821-ce9b6c11b08e?auto=format&fit=crop&w=800&q=60",
  Broccoli: "https://images.unsplash.com/photo-1459411621453-7b03977f4bfc?auto=format&fit=crop&w=800&q=60"
};

// 每個分類對應的 emoji 和顯示名，用於篩選 chips 和空狀態。
export const CATEGORY_META = {
  All: { emoji: "✨", label: "All" },
  Vegetables: { emoji: "🥬", label: "Vegetables" },
  Meat: { emoji: "🥩", label: "Meat" },
  Eggs: { emoji: "🥚", label: "Eggs" },
  Dairy: { emoji: "🥛", label: "Dairy" },
  Drinks: { emoji: "🧃", label: "Drinks" },
  Grains: { emoji: "🌾", label: "Grains" },
  Seafood: { emoji: "🐟", label: "Seafood" },
  Snacks: { emoji: "🍪", label: "Snacks" }
};

// 內聯 SVG 圖示：直接作為字串拼進 HTML，顏色跟隨 currentColor，不需要額外圖片請求。
export const ICONS = {
  plan: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 10.5L12 3.5l8.5 7V20a1 1 0 01-1 1H15v-6H9v6H4.5a1 1 0 01-1-1v-9.5z"/></svg>',
  recipes: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 4h10a3 3 0 013 3v13H7a2 2 0 01-2-2V4z"/><path d="M5 4a2 2 0 00-2 2v12"/><path d="M9 8h6M9 12h6M9 16h4"/></svg>',
  meals: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="5.5" y="3.5" width="13" height="17" rx="2.5"/><path d="M9 8h6M9 12h6M9 16h4"/></svg>',
  shopping: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5.5 8h13l-1.1 11.2a1 1 0 01-1 .8H7.6a1 1 0 01-1-.8L5.5 8z"/><path d="M9 8V7a3 3 0 016 0v1"/></svg>',
  profile: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="3.2"/><path d="M5 19c1.2-3.2 3.8-5 7-5s5.8 1.8 7 5"/></svg>',
  bell: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9a6 6 0 1112 0c0 7 3 7 3 9H3c0-2 3-2 3-9"/><path d="M10 20a2 2 0 004 0"/></svg>',
  plus: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>',
  back: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 6l-6 6 6 6"/></svg>',
  close: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>',
  search: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3-3"/></svg>',
  arrow: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
  chevron: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6"/></svg>',
  clock: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/></svg>',
  calendar: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="5.5" width="16" height="15" rx="2.5"/><path d="M8 3.5v4M16 3.5v4M4 10h16"/></svg>',
  check: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7"/></svg>',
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

// 查表失敗時統一回退，保證永遠有圖/有顏色/有 emoji。
export const emoji = name => EMOJI[name] || EMOJI.default;

export const tint = name => TINT[name] || TINT.default;

export const photoStyle = name => `background:${tint(name)};position:relative;`;

// 照片載入失敗（離線、被牆、連結失效）時自動移除 <img>，
// 底下的 emoji 就會顯示出來，不會出現破圖圖示。
export const photoImg = name => {
  const url = PHOTOS[name];
  return url ? `<img alt="" src="${url}" onerror="this.remove()">` : "";
};

export const categoryEmoji = category => CATEGORY_META[category]?.emoji || "🥗";

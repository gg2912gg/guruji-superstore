// Guruji Superstore - Customer Application (Fortunate Prime, Fortune Residency & Nearby)
const state = {
  products: [],
  categories: [],
  societies: [],
  coupons: [],
  banners: [],
  bannerIndex: 0,
  bannerTimer: null,
  settings: {},
  deliveryInfo: { fee: 0, label: "Free Delivery", free_threshold: 0, amount_needed_for_free: 0 },
  appliedCoupon: null, // { code, discount, title, terms }
  activeCategory: "All",
  searchQuery: "",
  selectedVariants: {},
  selectedSociety: (localStorage.getItem("gsm_society") === "Fortune Prime" ? "Fortunate Prime" : localStorage.getItem("gsm_society")) || "Fortunate Prime",
  cart: JSON.parse(localStorage.getItem("gsm_cart") || "{}")
};

document.addEventListener("DOMContentLoaded", async () => {
  syncStickyCategoryOffset();
  window.addEventListener("resize", syncStickyCategoryOffset);
  await loadStoreSettings();
  await loadBanners();
  await loadSocieties();
  await loadCategories();
  await loadCoupons();
  await loadProducts();
  setupEventListeners();
  updateCartUI();
  populateSavedUserDetails();
  startLiveStorefrontRefresh();
});

function startLiveStorefrontRefresh() {
  setInterval(async () => {
    if (document.visibilityState !== "visible") return;
    await Promise.all([loadCategories(), loadProducts()]);
  }, 30000);

  document.addEventListener("visibilitychange", async () => {
    if (document.visibilityState === "visible") {
      await Promise.all([loadCategories(), loadProducts()]);
    }
  });
}

function syncStickyCategoryOffset() {
  const header = document.querySelector(".store-header");
  const catBar = document.querySelector(".category-bar-wrapper");
  if (header && catBar) {
    catBar.style.top = `${header.offsetHeight}px`;
  }
}

// Load Settings
async function loadStoreSettings() {
  try {
    const res = await fetch("/api/settings");
    state.settings = await res.json();
    
    const statusEl = document.getElementById("store-status-badge");
    const eta = state.settings.delivery_eta || "Instant Delivery";
    if (statusEl) {
      if (state.settings.store_open === "1") {
        statusEl.innerHTML = `<span class="live-beacon"></span> Open Now • ${eta}`;
        statusEl.style.color = "#4ade80";
      } else {
        statusEl.innerHTML = `<span style="display:inline-block;width:8px;height:8px;background:#ef4444;border-radius:50%;margin-right:4px;"></span> Store Closed`;
        statusEl.style.color = "#f87171";
      }
    }

    const cleanWa = (state.settings.whatsapp_number || "919717812829").replace(/\D/g, "");
    const rawPhone = (state.settings.store_phone || "+91-9717812829").trim();
    const cleanTel = rawPhone.replace(/\s+/g, "");

    const footerWa = document.getElementById("footer-wa-link");
    if (footerWa && cleanWa) {
      footerWa.href = `https://wa.me/${cleanWa}`;
      footerWa.innerText = `💬 WhatsApp (${rawPhone})`;
    }
    const heroWa = document.getElementById("hero-wa-link");
    if (heroWa && cleanWa) {
      heroWa.href = `https://wa.me/${cleanWa}`;
      heroWa.innerText = `💬 WhatsApp ${rawPhone}`;
    }
    const footerCall = document.getElementById("footer-call-link");
    if (footerCall && cleanTel) footerCall.href = `tel:${cleanTel}`;
    const heroCall = document.getElementById("hero-call-link");
    if (heroCall && cleanTel) heroCall.href = `tel:${cleanTel}`;
  } catch (err) {
    console.error("Failed to load settings:", err);
  }
}

// Load & Run Promotional Banners Carousel
async function loadBanners() {
  try {
    const res = await fetch("/api/banners");
    const list = await res.json();
    state.banners = Array.isArray(list) ? list : [];
    renderBannerCarousel();
  } catch (err) {
    console.error("Failed to load banners:", err);
  }
}

function renderBannerCarousel() {
  const section = document.getElementById("banner-carousel-section");
  const track = document.getElementById("banner-carousel-track");
  const dots = document.getElementById("banner-carousel-dots");
  const box = document.getElementById("promo-banners-carousel");
  if (!section || !track || !dots) return;

  if (!state.banners || state.banners.length === 0) {
    section.style.display = "none";
    stopBannerAutoSlide();
    return;
  }

  section.style.display = "block";
  state.bannerIndex = 0;

  track.innerHTML = state.banners.map(b => {
    const href = b.link_url && b.link_url.trim() ? b.link_url.trim() : "#products-grid";
    const isExternal = href.startsWith("http");

    return `
      <a href="${href}" ${isExternal ? 'target="_blank" rel="noopener"' : ''} class="banner-slide" title="${b.title || 'Guruji Superstore Offer'}">
        <img src="${b.image_url}" alt="${b.title || 'Guruji Superstore Offer'}">
      </a>
    `;
  }).join("");

  const multi = state.banners.length > 1;
  dots.innerHTML = multi ? state.banners.map((_, idx) =>
    `<button type="button" class="banner-dot ${idx === 0 ? 'active' : ''}" onclick="goToBanner(${idx})" aria-label="Banner ${idx + 1}"></button>`
  ).join("") : "";

  const prevBtn = box?.querySelector(".banner-arrow-prev");
  const nextBtn = box?.querySelector(".banner-arrow-next");
  if (prevBtn) prevBtn.style.display = multi ? "" : "none";
  if (nextBtn) nextBtn.style.display = multi ? "" : "none";

  updateBannerTransform();

  if (box && !box.dataset.carouselBound) {
    box.dataset.carouselBound = "1";
    box.addEventListener("mouseenter", stopBannerAutoSlide);
    box.addEventListener("mouseleave", startBannerAutoSlide);
    let touchStartX = 0;
    box.addEventListener("touchstart", (e) => {
      touchStartX = e.changedTouches[0].clientX;
      stopBannerAutoSlide();
    }, { passive: true });
    box.addEventListener("touchend", (e) => {
      const dx = e.changedTouches[0].clientX - touchStartX;
      if (Math.abs(dx) > 40) {
        if (dx < 0) nextBanner();
        else prevBanner();
      }
      startBannerAutoSlide();
    }, { passive: true });
  }

  startBannerAutoSlide();
}

function updateBannerTransform() {
  const track = document.getElementById("banner-carousel-track");
  if (track) track.style.transform = `translateX(-${state.bannerIndex * 100}%)`;
  document.querySelectorAll("#banner-carousel-dots .banner-dot").forEach((dot, idx) => {
    dot.classList.toggle("active", idx === state.bannerIndex);
  });
}

function goToBanner(idx) {
  if (!state.banners.length) return;
  state.bannerIndex = (idx + state.banners.length) % state.banners.length;
  updateBannerTransform();
}

function nextBanner() {
  goToBanner(state.bannerIndex + 1);
}

function prevBanner() {
  goToBanner(state.bannerIndex - 1);
}

function startBannerAutoSlide() {
  stopBannerAutoSlide();
  if (state.banners.length > 1) {
    state.bannerTimer = setInterval(nextBanner, 4500);
  }
}

function stopBannerAutoSlide() {
  if (state.bannerTimer) {
    clearInterval(state.bannerTimer);
    state.bannerTimer = null;
  }
}

// Load Societies (Fortunate Prime, Fortune Residency & Others)
async function loadSocieties() {
  try {
    const res = await fetch("/api/societies");
    state.societies = await res.json();

    if (state.societies.length > 0) {
      const validMatch = state.societies.find(s => s.name === state.selectedSociety);
      if (!validMatch) {
        state.selectedSociety = state.societies[0].name;
        localStorage.setItem("gsm_society", state.selectedSociety);
      }
    }
    
    const selectEl = document.getElementById("checkout-society");
    if (selectEl) {
      selectEl.innerHTML = state.societies.map(s => 
        `<option value="${s.name}" ${s.name === state.selectedSociety ? 'selected' : ''}>${s.name}</option>`
      ).join("");
      onCheckoutSocietyChange();
    }
    
    const headerSocPill = document.getElementById("header-society-pill");
    if (headerSocPill) {
      headerSocPill.innerText = `📍 ${state.selectedSociety}`;
    }
  } catch (err) {
    console.error("Failed to load societies:", err);
  }
}

function onCheckoutSocietyChange() {
  const selectEl = document.getElementById("checkout-society");
  const hintEl = document.getElementById("others-society-hint");
  if (!selectEl || !hintEl) return;
  hintEl.style.display = selectEl.value === "Others" ? "block" : "none";
}

// Load Coupons
async function loadCoupons() {
  try {
    const res = await fetch("/api/coupons");
    state.coupons = await res.json();
    renderAvailableCoupons();
  } catch (err) {
    console.error("Failed to load coupons:", err);
  }
}

function renderAvailableCoupons() {
  const container = document.getElementById("available-coupons-chips");
  if (!container) return;

  if (state.coupons.length === 0) {
    container.innerHTML = `<span style="font-size: 11px; color: #64748b;">Enter a promo code above if available.</span>`;
    return;
  }

  container.innerHTML = state.coupons.map(c => `
    <span class="coupon-available-badge" onclick="selectCouponCode('${c.code}')" title="${c.terms || c.description}">
      🏷️ <strong>${c.code}</strong> (${c.title})
    </span>
  `).join("");
}

function selectCouponCode(code) {
  const input = document.getElementById("coupon-code-input");
  if (input) input.value = code;
  applyCouponCode();
}

// Load Categories
async function loadCategories() {
  try {
    const res = await fetch("/api/categories");
    state.categories = await res.json();
    renderCategories();
  } catch (err) {
    console.error("Failed to load categories:", err);
  }
}

function escHtml(str) {
  return String(str ?? "").replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/'/g, "&#39;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

const CATEGORY_ICON_MAP = {
  "Haldiram's Namkeen": "🥨",
  "Cold Drinks & Juices": "🥤",
  "Dairy & Bread": "🥛",
  "Biscuits, Chips & Noodles": "🍪",
  "Daily Staples, Oil & Tea": "🌾",
  "Cleaning & Personal Care": "🧼",
  "Dairy, Bread & Eggs": "🥛",
  "Daily Staples & Atta": "🌾",
  "Biscuits & Munchies": "🍿",
  "Cold Drinks & Instant Mix": "🥤",
  "Cleaning & Household": "🧼",
  "Personal & Baby Care": "🧴",
  "Pooja Needs & Spices": "🪔"
};

function renderCategories() {
  const container = document.getElementById("category-bar");
  if (!container) return;

  let html = `
    <button class="cat-pill ${state.activeCategory === 'All' ? 'active' : ''}" data-category="All" onclick="selectCategory(this.dataset.category)">
      ⚡ All Items
    </button>
  `;

  state.categories.forEach(cat => {
    const icon = cat.icon || CATEGORY_ICON_MAP[cat.category] || "🛍️";
    html += `
      <button class="cat-pill ${state.activeCategory === cat.category ? 'active' : ''}" data-category="${escHtml(cat.category)}" onclick="selectCategory(this.dataset.category)">
        ${escHtml(icon)} ${escHtml(cat.category)}
      </button>
    `;
  });

  container.innerHTML = html;
  renderBottomCategories();
  renderCategoriesModal();
}

function getCategoryCardsData() {
  const cards = [{
    category: "All",
    icon: "⚡",
    count: state.products.length,
    thumb: state.products[0]?.image_url || ""
  }];
  state.categories.forEach(cat => {
    const firstProd = state.products.find(p => p.category === cat.category && p.image_url);
    cards.push({
      category: cat.category,
      icon: cat.icon || CATEGORY_ICON_MAP[cat.category] || "🛍️",
      count: cat.count,
      thumb: firstProd ? firstProd.image_url : ""
    });
  });
  return cards;
}

function buildCategoryCardHtml(item) {
  const isActive = state.activeCategory === item.category;
  const label = item.category === "All" ? "All Products" : item.category;
  const sub = `${item.count} ${item.count === 1 ? "pack" : "packs"}`;
  return `
    <button type="button" class="bottom-cat-card ${isActive ? 'active' : ''}" data-category="${escHtml(item.category)}" onclick="selectCategory(this.dataset.category, true)">
      <div class="bottom-cat-thumb">
        ${item.thumb ? `<img src="${escHtml(item.thumb)}" alt="${escHtml(label)}" loading="lazy">` : item.icon}
      </div>
      <div class="bottom-cat-info">
        <strong>${item.icon} ${escHtml(label)}</strong>
        <span>${sub}</span>
      </div>
    </button>
  `;
}

function renderBottomCategories() {
  const grid = document.getElementById("bottom-categories-grid");
  if (!grid) return;
  const cards = getCategoryCardsData();
  grid.innerHTML = cards.map(buildCategoryCardHtml).join("");
}

function renderCategoriesModal() {
  const grid = document.getElementById("categories-modal-grid");
  if (!grid) return;
  const cards = getCategoryCardsData();
  grid.innerHTML = cards.map(buildCategoryCardHtml).join("");
}

function openCategoriesModal() {
  renderCategoriesModal();
  document.getElementById("categories-modal")?.classList.add("open");
}

function closeCategoriesModal() {
  document.getElementById("categories-modal")?.classList.remove("open");
}

function selectCategory(catName, shouldScroll = false) {
  state.activeCategory = catName;
  const titleEl = document.getElementById("section-title");
  if (titleEl) {
    titleEl.innerText = catName === "All" ? "Daily Necessities & Fresh Groceries" : catName;
  }
  renderCategories();
  renderProducts();
  closeCategoriesModal();

  if (shouldScroll) {
    const bar = document.querySelector(".category-bar-wrapper");
    const header = document.querySelector(".store-header");
    if (bar) {
      const offset = header ? header.offsetHeight : 0;
      const top = bar.getBoundingClientRect().top + window.scrollY - offset;
      window.scrollTo({ top: Math.max(0, top), behavior: "smooth" });
    }
  }
}

function selectVariant(groupKey, productId) {
  state.selectedVariants[groupKey] = productId;
  renderProducts();
}

// Load Products
async function loadProducts() {
  try {
    const res = await fetch("/api/products");
    state.products = await res.json();
    renderProducts();
    renderCategories();
  } catch (err) {
    console.error("Failed to load products:", err);
  }
}

function getUnitSortScore(unitStr, price) {
  const s = String(unitStr || "").toLowerCase().trim();
  const weightMatch = s.match(/(\d+(?:\.\d+)?)\s*(kgs?|gms?|grams?|g|ml|ltrs?|litres?|l)\b/i);
  if (weightMatch) {
    const val = parseFloat(weightMatch[1]);
    const u = weightMatch[2].toLowerCase();
    const mult = (u.startsWith("kg") || u === "l" || u.startsWith("ltr") || u.startsWith("litre")) ? 1000 : 1;
    return val * mult;
  }
  const packMatch = s.match(/pack\s*of\s*(\d+(?:\.\d+)?)/i) || s.match(/(\d+(?:\.\d+)?)\s*(?:pcs?|pieces?|packs?|units?|tabs?|bars?)/i);
  if (packMatch) {
    return parseFloat(packMatch[1]);
  }
  const numMatch = s.match(/(\d+(?:\.\d+)?)/);
  if (numMatch) {
    return parseFloat(numMatch[1]);
  }
  return Number(price) || 0;
}

function renderProducts() {
  const container = document.getElementById("products-grid");
  if (!container) return;

  let filtered = state.products;

  if (state.activeCategory !== "All") {
    filtered = filtered.filter(p => p.category === state.activeCategory);
  }

  if (state.searchQuery.trim()) {
    const q = state.searchQuery.toLowerCase().trim();
    filtered = filtered.filter(p => 
      p.name.toLowerCase().includes(q) || 
      p.category.toLowerCase().includes(q) ||
      p.unit.toLowerCase().includes(q)
    );
  }

  // Group different pack sizes of the same product cleanly under one card with pack selector pills
  const groupMap = new Map();
  filtered.forEach(p => {
    const gKey = `${p.name.trim().toLowerCase()}||${p.category}`;
    if (!groupMap.has(gKey)) {
      groupMap.set(gKey, { key: gKey, name: p.name, category: p.category, variants: [] });
    }
    groupMap.get(gKey).variants.push(p);
  });
  const groups = Array.from(groupMap.values());
  groups.forEach(grp => {
    grp.variants.sort((a, b) => {
      const diff = getUnitSortScore(a.unit, a.price) - getUnitSortScore(b.unit, b.price);
      if (Math.abs(diff) > 1e-6) return diff;
      return (Number(a.price) || 0) - (Number(b.price) || 0);
    });
  });

  const countEl = document.getElementById("item-count-label");
  if (countEl) {
    countEl.innerText = `${groups.length} items (${filtered.length} packs)`;
  }

  if (groups.length === 0) {
    const cleanWa = (state.settings.whatsapp_number || "919717812829").replace(/\D/g, "");
    const rawPhone = state.settings.store_phone || "+91-9717812829";
    if (state.products.length === 0) {
      container.innerHTML = `
        <div style="grid-column: 1/-1; text-align: center; padding: 40px 18px; background: white; border-radius: 18px; border: 1px solid #dbe4f0;">
          <div style="font-size: 42px; margin-bottom: 10px;">🏪</div>
          <h3 style="font-size: 18px; font-weight: 900; color: var(--primary-navy); margin-bottom: 6px;">Fresh Stock Listings Coming Right Up!</h3>
          <p style="font-size: 13px; color: #475569; max-width: 440px; margin: 0 auto 16px auto; line-height: 1.5;">
            We are adding fresh products to <strong>Guruji Superstore</strong>. Need anything right now? Order directly on WhatsApp or Call with <strong>NO Minimum Order Value</strong>!
          </p>
          <div style="display: flex; justify-content: center; gap: 10px; flex-wrap: wrap;">
            <a href="https://wa.me/${cleanWa}" target="_blank" class="btn-hero-wa">💬 WhatsApp ${rawPhone}</a>
            <a href="tel:${rawPhone.replace(/\s+/g, '')}" class="btn-primary-action" style="width: auto; padding: 10px 18px; font-size: 12.5px; text-decoration: none;">📞 Call Store</a>
          </div>
        </div>
      `;
    } else if (state.activeCategory !== "All" && !state.searchQuery) {
      container.innerHTML = `
        <div style="grid-column: 1/-1; text-align: center; padding: 48px 16px; background: white; border-radius: 16px; border: 1px solid #e2e8f0;">
          <div style="font-size: 40px; margin-bottom: 10px;">📂</div>
          <h3 style="font-size: 16px; font-weight: 800; margin-bottom: 6px; color: var(--primary-navy);">No products in ${escHtml(state.activeCategory)} yet</h3>
          <p style="font-size: 13px; color: #64748b;">Products added to this category will appear here right away.</p>
          <button class="btn-add-item" style="margin-top: 14px;" onclick="resetSearch()">View All Products</button>
        </div>
      `;
    } else {
      container.innerHTML = `
        <div style="grid-column: 1/-1; text-align: center; padding: 48px 16px; background: white; border-radius: 16px;">
          <div style="font-size: 40px; margin-bottom: 12px;">🔍</div>
          <h3 style="font-size: 16px; font-weight: 800; margin-bottom: 6px;">No products found</h3>
          <p style="font-size: 13px; color: #64748b;">Try a different search term or show all items.</p>
          <button class="btn-add-item" style="margin-top: 14px;" onclick="resetSearch()">Show All Items</button>
        </div>
      `;
    }
    return;
  }

  container.innerHTML = groups.map(grp => {
    const vars = grp.variants;
    const savedId = state.selectedVariants[grp.key];
    let p = savedId ? vars.find(v => v.id === savedId) : null;
    if (!p) {
      p = vars.find(v => {
        const ci = state.cart[v.id] || state.cart[String(v.id)];
        return ci && ci.quantity > 0;
      }) || vars.find(v => v.is_available !== 0 && v.stock_quantity > 0) || vars[0];
    }

    const cartItem = state.cart[p.id] || state.cart[String(p.id)];
    const qty = cartItem && cartItem.quantity > 0 ? cartItem.quantity : 0;
    const isOutOfStock = p.is_available === 0 || p.stock_quantity <= 0;
    const hasDiscount = p.mrp > p.price;
    const discountPercent = hasDiscount ? Math.round(((p.mrp - p.price) / p.mrp) * 100) : 0;

    const unitBlock = vars.length > 1
      ? `<div class="variant-pills-row">
          ${vars.map(v => {
            const vc = state.cart[v.id] || state.cart[String(v.id)];
            const vQty = vc && vc.quantity > 0 ? vc.quantity : 0;
            const vOos = v.is_available === 0 || v.stock_quantity <= 0;
            const activeCls = v.id === p.id ? "active" : "";
            const inCartCls = vQty > 0 ? "in-cart" : "";
            const oosCls = vOos ? "oos-pill" : "";
            return `<button type="button" class="variant-pill ${activeCls} ${inCartCls} ${oosCls}" data-group="${escHtml(grp.key)}" data-pid="${v.id}" onclick="selectVariant(this.dataset.group, Number(this.dataset.pid))">${escHtml(v.unit)}${vOos ? " (Out)" : (vQty > 0 ? ` (${vQty})` : "")}</button>`;
          }).join("")}
         </div>`
      : `<span class="product-unit">${escHtml(p.unit)}</span>`;

    return `
      <div class="product-card ${isOutOfStock ? 'out-of-stock' : ''}">
        <div class="product-img-box">
          <img src="${escHtml(p.image_url || '/static/images/logo-mark.png')}" 
               alt="${escHtml(p.name)} - ${escHtml(p.unit)}" 
               loading="lazy" 
               onerror="this.src='/static/images/logo-mark.png'">
          ${hasDiscount ? `<span class="badge-discount">${discountPercent}% OFF</span>` : ''}
          <span class="badge-fast">⚡ Instant</span>
        </div>

        <div class="product-info">
          <h4 class="product-title" title="${escHtml(p.name)}">${escHtml(p.name)}</h4>
          ${unitBlock}

          <div class="product-bottom">
            <div class="product-price-box">
              <span class="current-price">₹${p.price}</span>
              ${hasDiscount ? `<span class="mrp-price">₹${p.mrp}</span>` : ''}
            </div>

            ${isOutOfStock ? `
              <span style="font-size: 11px; font-weight: 700; color: #94a3b8; background: #f1f5f9; padding: 4px 8px; border-radius: 6px;">Out of Stock</span>
            ` : qty > 0 ? `
              <div class="qty-counter">
                <button class="btn-qty" onclick="changeQuantity(${p.id}, -1)">−</button>
                <span class="qty-value">${qty}</span>
                <button class="btn-qty" onclick="changeQuantity(${p.id}, 1)">+</button>
              </div>
            ` : `
              <button class="btn-add-item" onclick="changeQuantity(${p.id}, 1)">+ ADD</button>
            `}
          </div>
        </div>
      </div>
    `;
  }).join("");
}

// Cart Management
async function changeQuantity(productId, delta) {
  const pId = Number(productId);
  const pKey = String(productId);

  // Retrieve item from cart using either key format
  const existingItem = state.cart[pKey] || state.cart[pId];
  const prod = state.products.find(p => p.id == productId) || (existingItem ? existingItem.product : null);

  if (delta > 0) {
    if (!existingItem) {
      if (prod) {
        state.cart[pKey] = { product: prod, quantity: delta };
      }
    } else {
      existingItem.quantity += delta;
    }
  } else if (delta < 0) {
    if (existingItem) {
      existingItem.quantity += delta;
      if (existingItem.quantity <= 0) {
        delete state.cart[pKey];
        delete state.cart[pId];
      }
    }
  }

  saveCart();
  renderProducts();
  await updateCartUI();
  await revalidateCoupon();
  renderCartModalItems();
}

function removeFromCart(productId) {
  const pId = Number(productId);
  const pKey = String(productId);
  delete state.cart[pKey];
  delete state.cart[pId];

  saveCart();
  renderProducts();
  updateCartUI().then(() => {
    revalidateCoupon();
    renderCartModalItems();
  });
}

function saveCart() {
  localStorage.setItem("gsm_cart", JSON.stringify(state.cart));
}

function getCartTotals() {
  let count = 0;
  let subtotal = 0;
  let mrpTotal = 0;

  Object.entries(state.cart).forEach(([key, item]) => {
    if (!item || !item.product || item.quantity <= 0) {
      delete state.cart[key];
      return;
    }
    count += item.quantity;
    subtotal += item.product.price * item.quantity;
    mrpTotal += (item.product.mrp || item.product.price) * item.quantity;
  });

  return { count, subtotal, savings: Math.max(0, mrpTotal - subtotal) };
}

async function updateCartUI() {
  const { count, subtotal } = getCartTotals();

  // Fetch tiered delivery fee
  if (subtotal > 0) {
    try {
      const res = await fetch(`/api/delivery-fee?cart_total=${subtotal}`);
      state.deliveryInfo = await res.json();
    } catch (e) {
      console.error(e);
    }
  } else {
    state.deliveryInfo = { fee: 0, label: "Free Delivery", free_threshold: 0, amount_needed_for_free: 0 };
  }

  // Header cart button
  const headerCartCount = document.getElementById("header-cart-count");
  if (headerCartCount) {
    headerCartCount.innerText = count > 0 ? `(${count}) ₹${subtotal}` : "Cart";
  }

  // Bottom app nav cart badge
  const bottomBadge = document.getElementById("bottom-nav-cart-badge");
  if (bottomBadge) {
    if (count > 0) {
      bottomBadge.style.display = "inline-block";
      bottomBadge.innerText = count;
    } else {
      bottomBadge.style.display = "none";
    }
  }

  // Floating mobile bar
  const mobileBar = document.getElementById("mobile-cart-bar");
  if (mobileBar) {
    if (count > 0) {
      mobileBar.style.display = "flex";
      document.getElementById("bar-item-count").innerText = `${count} ITEM${count > 1 ? 'S' : ''}`;
      document.getElementById("bar-total-amount").innerText = `₹${subtotal}`;
    } else {
      mobileBar.style.display = "none";
    }
  }

  renderDeliveryMeter();
}

function renderDeliveryMeter() {
  const meterEl = document.getElementById("cart-delivery-meter");
  if (!meterEl) return;

  const { subtotal } = getCartTotals();
  if (subtotal === 0) {
    meterEl.style.display = "none";
    return;
  }

  meterEl.style.display = "block";
  const { free_threshold, amount_needed_for_free } = state.deliveryInfo;

  if (amount_needed_for_free <= 0 && free_threshold > 0) {
    meterEl.innerHTML = `
      <div class="meter-text" style="color: #15803d;">
        <span>🎉 You unlocked <strong>FREE Delivery</strong> to your flat!</span>
        <span>₹0</span>
      </div>
      <div class="meter-bar-track">
        <div class="meter-bar-fill" style="width: 100%;"></div>
      </div>
    `;
  } else if (free_threshold > 0) {
    const percent = Math.min(100, Math.round((subtotal / free_threshold) * 100));
    meterEl.innerHTML = `
      <div class="meter-text">
        <span>🚚 Add <strong>₹${amount_needed_for_free}</strong> more for <strong>FREE Delivery</strong>!</span>
        <span>${percent}%</span>
      </div>
      <div class="meter-bar-track">
        <div class="meter-bar-fill" style="width: ${percent}%;"></div>
      </div>
    `;
  } else {
    meterEl.innerHTML = `
      <div class="meter-text" style="color: #15803d;">
        <span>⚡ <strong>Instant Delivery</strong> • NO Min Order • ₹0 Handling</span>
      </div>
    `;
  }
}

// Cart Drawer / Modal
function openCartModal() {
  renderCartModalItems();
  document.getElementById("cart-modal").classList.add("open");
}

function closeCartModal() {
  document.getElementById("cart-modal").classList.remove("open");
}

function renderCartModalItems() {
  const listEl = document.getElementById("cart-modal-items");
  if (!listEl) return;
  const { count, subtotal, savings } = getCartTotals();

  const btnCheckout = document.getElementById("btn-proceed-checkout");
  const warningEl = document.getElementById("cart-status-warning");
  const isClosed = state.settings.store_open && state.settings.store_open !== "1";
  const minOrderVal = parseFloat(state.settings.min_order_value || "0") || 0;

  if (count === 0) {
    listEl.innerHTML = `
      <div style="text-align: center; padding: 36px 0;">
        <div style="font-size: 38px; margin-bottom: 8px;">🛒</div>
        <p style="font-weight: 800; font-size: 15px; color: #1e293b;">Your cart is empty</p>
        <p style="font-size: 12px; color: #64748b; margin-top: 4px;">NO Minimum Order Value &amp; ₹0 Handling Charge — Add even 1 item for Instant Delivery!</p>
      </div>
    `;
    if (btnCheckout) btnCheckout.style.display = "none";
    if (warningEl) warningEl.style.display = "none";
    const modalSummary = document.getElementById("cart-modal-summary");
    if (modalSummary) modalSummary.style.display = "none";
    const couponBox = document.getElementById("cart-coupon-box");
    if (couponBox) couponBox.style.display = "none";
    return;
  }

  if (btnCheckout) {
    btnCheckout.style.display = "flex";
    if (isClosed) {
      btnCheckout.disabled = true;
      btnCheckout.style.opacity = "0.55";
      btnCheckout.style.cursor = "not-allowed";
      if (warningEl) {
        warningEl.style.display = "block";
        warningEl.innerText = "⏰ Store is currently closed and not accepting orders right now.";
      }
    } else if (minOrderVal > 0 && subtotal < minOrderVal) {
      const needed = Math.round((minOrderVal - subtotal) * 100) / 100;
      btnCheckout.disabled = true;
      btnCheckout.style.opacity = "0.55";
      btnCheckout.style.cursor = "not-allowed";
      if (warningEl) {
        warningEl.style.display = "block";
        warningEl.innerText = `🪙 Minimum order value is ₹${minOrderVal}. Add ₹${needed} more to proceed.`;
      }
    } else {
      btnCheckout.disabled = false;
      btnCheckout.style.opacity = "1";
      btnCheckout.style.cursor = "pointer";
      if (warningEl) warningEl.style.display = "none";
    }
  }
  const modalSummary = document.getElementById("cart-modal-summary");
  if (modalSummary) modalSummary.style.display = "block";
  const couponBox = document.getElementById("cart-coupon-box");
  if (couponBox) couponBox.style.display = "block";

  listEl.innerHTML = Object.values(state.cart).map(item => `
    <div style="display: flex; align-items: center; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #f1f5f9;">
      <div style="display: flex; align-items: center; gap: 10px; flex: 1; min-width: 0;">
        <img src="${item.product.image_url || 'https://images.unsplash.com/photo-1542838132-92c53300491e?w=100'}" 
             style="width: 44px; height: 44px; object-fit: cover; border-radius: 8px; flex-shrink: 0;"
             onerror="this.src='https://images.unsplash.com/photo-1542838132-92c53300491e?w=100'">
        <div style="min-width: 0;">
          <h5 style="font-size: 13px; font-weight: 750; color: #1e293b; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${item.product.name}</h5>
          <span style="font-size: 11px; color: #64748b;">${item.product.unit} • ₹${item.product.price}</span>
        </div>
      </div>

      <div style="display: flex; align-items: center; gap: 8px; flex-shrink: 0; margin-left: 8px;">
        <div class="qty-counter">
          <button class="btn-qty" onclick="changeQuantity(${item.product.id}, -1)" title="Subtract">−</button>
          <span class="qty-value">${item.quantity}</span>
          <button class="btn-qty" onclick="changeQuantity(${item.product.id}, 1)" title="Add">+</button>
        </div>
        <span style="font-size: 14px; font-weight: 800; color: #0f172a; min-width: 45px; text-align: right;">₹${item.product.price * item.quantity}</span>
        <button class="btn-remove-cart-item" onclick="removeFromCart(${item.product.id})" title="Remove item" style="background: none; border: none; color: #94a3b8; font-size: 15px; cursor: pointer; padding: 4px; border-radius: 6px; line-height: 1; transition: color 0.15s;" onmouseover="this.style.color='#ef4444'" onmouseout="this.style.color='#94a3b8'">✕</button>
      </div>
    </div>
  `).join("");

  updateBillDisplay();
}

// Coupon Logic
async function applyCouponCode() {
  const codeInput = document.getElementById("coupon-code-input");
  const code = (codeInput?.value || "").trim().toUpperCase();
  if (!code) {
    alert("Please enter a coupon code");
    return;
  }

  const { subtotal } = getCartTotals();
  const msgEl = document.getElementById("coupon-feedback-msg");

  try {
    const res = await fetch("/api/coupons/validate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: code, cart_total: subtotal })
    });
    const data = await res.json();

    if (data.valid) {
      state.appliedCoupon = {
        code: code,
        discount: data.discount,
        title: data.coupon.title,
        terms: data.coupon.terms
      };
      if (msgEl) {
        msgEl.innerHTML = `<span style="color: #15803d; font-weight: 700;">${data.message}</span>`;
      }
    } else {
      state.appliedCoupon = null;
      if (msgEl) {
        msgEl.innerHTML = `<span style="color: #b91c1c; font-weight: 600;">${data.message}</span>`;
      }
    }
  } catch (err) {
    alert("Failed to validate coupon");
  }

  updateBillDisplay();
}

function removeAppliedCoupon() {
  state.appliedCoupon = null;
  const codeInput = document.getElementById("coupon-code-input");
  if (codeInput) codeInput.value = "";
  const msgEl = document.getElementById("coupon-feedback-msg");
  if (msgEl) msgEl.innerText = "";
  updateBillDisplay();
}

async function revalidateCoupon() {
  if (state.appliedCoupon) {
    const { subtotal } = getCartTotals();
    if (subtotal <= 0) {
      state.appliedCoupon = null;
      const msgEl = document.getElementById("coupon-feedback-msg");
      if (msgEl) msgEl.innerText = "";
    } else {
      try {
        const res = await fetch("/api/coupons/validate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ code: state.appliedCoupon.code, cart_total: subtotal })
        });
        const data = await res.json();
        if (data.valid) {
          state.appliedCoupon.discount = data.discount;
        } else {
          state.appliedCoupon = null;
          const msgEl = document.getElementById("coupon-feedback-msg");
          if (msgEl) msgEl.innerHTML = `<span style="color: #b91c1c; font-weight: 600;">${data.message}</span>`;
        }
      } catch (err) {
        console.error("Coupon revalidation failed:", err);
      }
    }
  }
  updateBillDisplay();
}

function updateBillDisplay() {
  const { subtotal, savings } = getCartTotals();
  const deliveryFee = state.deliveryInfo.fee || 0;
  const couponDiscount = state.appliedCoupon ? state.appliedCoupon.discount : 0;
  const grandTotal = Math.max(0, subtotal + deliveryFee - couponDiscount);

  document.getElementById("summary-item-total").innerText = `₹${subtotal}`;
  document.getElementById("summary-delivery-fee").innerText = deliveryFee === 0 ? "FREE" : `₹${deliveryFee}`;
  
  // Coupon row
  const couponRow = document.getElementById("summary-coupon-row");
  if (state.appliedCoupon && couponDiscount > 0) {
    couponRow.style.display = "flex";
    document.getElementById("summary-coupon-name").innerText = `Coupon (${state.appliedCoupon.code})`;
    document.getElementById("summary-coupon-discount").innerText = `−₹${couponDiscount}`;
  } else {
    couponRow.style.display = "none";
  }

  // MRP Savings
  const savingsRow = document.getElementById("summary-savings-row");
  if (savings > 0) {
    savingsRow.style.display = "flex";
    document.getElementById("summary-savings").innerText = `−₹${savings}`;
  } else {
    savingsRow.style.display = "none";
  }

  document.getElementById("summary-grand-total").innerText = `₹${grandTotal}`;
}

// Checkout Modal
function openCheckoutModal() {
  const { count, subtotal } = getCartTotals();
  if (count === 0) {
    alert("Your cart is empty!");
    return;
  }
  if (state.settings.store_open && state.settings.store_open !== "1") {
    alert("Store is currently closed and not accepting new orders.");
    return;
  }
  const minOrderVal = parseFloat(state.settings.min_order_value || "0") || 0;
  if (minOrderVal > 0 && subtotal < minOrderVal) {
    alert(`Minimum order value is ₹${minOrderVal}. Please add ₹${Math.round((minOrderVal - subtotal) * 100) / 100} more.`);
    return;
  }

  closeCartModal();
  const deliveryFee = state.deliveryInfo.fee || 0;
  const couponDiscount = state.appliedCoupon ? state.appliedCoupon.discount : 0;
  const grandTotal = Math.max(0, subtotal + deliveryFee - couponDiscount);

  document.getElementById("checkout-total-badge").innerText = `₹${grandTotal}`;
  document.getElementById("checkout-modal").classList.add("open");
}

function closeCheckoutModal() {
  document.getElementById("checkout-modal").classList.remove("open");
}

function populateSavedUserDetails() {
  const saved = JSON.parse(localStorage.getItem("gsm_user_details") || "{}");
  if (saved.phone) document.getElementById("checkout-phone").value = saved.phone;
  if (saved.name) document.getElementById("checkout-name").value = saved.name;
  if (saved.flat) document.getElementById("checkout-flat").value = saved.flat;
  if (saved.tower) document.getElementById("checkout-tower").value = saved.tower;
  const select = document.getElementById("checkout-society");
  if (select && saved.society) {
    const hasOption = Array.from(select.options).some(opt => opt.value === saved.society);
    if (hasOption) {
      select.value = saved.society;
    } else if (select.options.length > 0) {
      select.selectedIndex = 0;
    }
  }
}

// Submit Order
async function submitOrder(e) {
  e.preventDefault();

  const phone = document.getElementById("checkout-phone").value.trim();
  const name = document.getElementById("checkout-name").value.trim();
  const society = document.getElementById("checkout-society").value.trim();
  const tower = document.getElementById("checkout-tower").value.trim();
  const flat = document.getElementById("checkout-flat").value.trim();
  const paymentMethod = document.querySelector('input[name="payment-method"]:checked')?.value || "COD";
  const notes = document.getElementById("checkout-notes")?.value.trim() || "";

  // Strictly validated 5 fields:
  if (!phone || phone.replace(/\D/g, "").length < 10) {
    alert("Please enter a valid 10-digit mobile number.");
    return;
  }
  if (!name) {
    alert("Please enter your name.");
    return;
  }
  if (!society) {
    alert("Please select your society (Fortune Residency).");
    return;
  }
  if (!tower) {
    alert("Please enter your Tower / Block.");
    return;
  }
  if (!flat) {
    alert("Please enter your Flat No.");
    return;
  }

  const items = Object.values(state.cart).map(item => ({
    product_id: item.product.id,
    product_name: item.product.name,
    unit: item.product.unit,
    price: item.product.price,
    quantity: item.quantity
  }));

  if (items.length === 0) {
    alert("Your cart is empty!");
    return;
  }

  localStorage.setItem("gsm_user_details", JSON.stringify({ phone, name, flat, tower, society }));
  localStorage.setItem("gsm_society", society);

  const btnSubmit = document.getElementById("btn-submit-order");
  btnSubmit.disabled = true;
  btnSubmit.innerHTML = `<span>⏳ Confirming Order...</span>`;

  try {
    const res = await fetch("/api/orders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        customer_name: name,
        phone_number: phone,
        society_name: society,
        tower: tower,
        flat_no: flat,
        items: items,
        payment_method: paymentMethod,
        notes: notes,
        coupon_code: state.appliedCoupon ? state.appliedCoupon.code : ""
      })
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "Failed to place order");
    }

    state.cart = {};
    state.appliedCoupon = null;
    saveCart();
    renderProducts();
    renderCartModalItems();
    updateCartUI();
    closeCheckoutModal();

    window.location.href = `/track?order_id=${data.order_id}`;

  } catch (err) {
    alert("Error placing order: " + err.message);
    btnSubmit.disabled = false;
    btnSubmit.innerHTML = `<span>Place Order • Instant Delivery ➔</span>`;
  }
}

// Society Selection Modal
function openSocietyModal() {
  const container = document.getElementById("society-selection-list");
  if (!container) return;

  container.innerHTML = state.societies.map(s => `
    <div style="padding: 14px; border: 2px solid ${s.name === state.selectedSociety ? 'var(--primary-navy)' : '#e2e8f0'}; 
                background: ${s.name === state.selectedSociety ? 'var(--primary-navy-light)' : 'white'};
                border-radius: 14px; margin-bottom: 8px; cursor: pointer; display: flex; justify-content: space-between; align-items: center;"
         onclick="chooseSociety('${s.name}')">
      <div>
        <strong style="font-size: 14px; color: #0f172a;">${s.name}</strong>
        <p style="font-size: 11px; color: #64748b;">${s.name === 'Others' ? 'Other nearby society • Specify in Tower/Notes' : 'No Minimum Order Value • Direct Flat Delivery'}</p>
      </div>
      <span style="font-size: 11px; font-weight: 800; color: #0c831f; background: #dcfce7; padding: 4px 10px; border-radius: 8px; white-space: nowrap;">
        ⚡ Instant Delivery
      </span>
    </div>
  `).join("");

  document.getElementById("society-modal").classList.add("open");
}

function closeSocietyModal() {
  document.getElementById("society-modal").classList.remove("open");
}

function chooseSociety(socName) {
  state.selectedSociety = socName;
  localStorage.setItem("gsm_society", socName);
  
  const headerPill = document.getElementById("header-society-pill");
  if (headerPill) headerPill.innerText = `📍 ${socName}`;
  
  const checkoutSelect = document.getElementById("checkout-society");
  if (checkoutSelect) checkoutSelect.value = socName;

  closeSocietyModal();
}

function setupEventListeners() {
  const searchInput = document.getElementById("search-input");
  if (searchInput) {
    searchInput.addEventListener("input", (e) => {
      state.searchQuery = e.target.value;
      const clearBtn = document.getElementById("search-clear-btn");
      if (clearBtn) clearBtn.style.display = state.searchQuery ? "flex" : "none";
      renderProducts();
    });
  }

  const orderForm = document.getElementById("society-checkout-form");
  if (orderForm) {
    orderForm.addEventListener("submit", submitOrder);
  }

  const catModal = document.getElementById("categories-modal");
  if (catModal) {
    catModal.addEventListener("click", (e) => {
      if (e.target === catModal) closeCategoriesModal();
    });
  }
}

function resetSearch() {
  state.searchQuery = "";
  state.activeCategory = "All";
  const titleEl = document.getElementById("section-title");
  if (titleEl) titleEl.innerText = "Daily Necessities & Fresh Groceries";
  const searchInput = document.getElementById("search-input");
  if (searchInput) searchInput.value = "";
  const clearBtn = document.getElementById("search-clear-btn");
  if (clearBtn) clearBtn.style.display = "none";
  renderCategories();
  renderProducts();
}

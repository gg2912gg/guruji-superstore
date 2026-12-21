// Guruji Superstore - Merchant Admin Portal Logic
let adminOrders = [];
let adminProducts = [];
let adminCategories = [];
let adminSocieties = [];

function escAdminHtml(str) {
  return String(str ?? "").replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/'/g, "&#39;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
let adminBanners = [];
let adminCoupons = [];
let adminDeliveryTiers = [];
let adminStats = {};
let adminSettings = {
  store_name: "Guruji Superstore",
  store_phone: "+91-7835872248",
  whatsapp_number: "917835872248",
  delivery_area: "Fortunate Prime, Fortune Residency & Nearby, Rajnagar Extension"
};
let currentStatusFilter = "ALL";
let currentSocietyFilter = "ALL";
let adminWebSocket = null;
let adminPollingTimer = null;
let wsKeepAliveTimer = null;
let knownOrderIds = new Set();
let ordersInitialized = false;

document.addEventListener("DOMContentLoaded", async () => {
  setupTabs();
  setupEventListeners();
  await checkAuth();
  if (sessionStorage.getItem("gsm_admin_auth")) {
    await loadAdminData();
    setupWebSocket();
    startAdminPolling();
  }
});

// Admin Pin Authentication Check
async function checkAuth() {
  const token = sessionStorage.getItem("gsm_admin_auth");
  if (!token) {
    document.getElementById("pin-modal").classList.add("open");
  } else {
    document.getElementById("pin-modal").classList.remove("open");
  }
}

async function verifyPin(e) {
  e.preventDefault();
  const pin = document.getElementById("admin-pin-input").value.trim();
  try {
    const res = await fetch("/api/admin/verify-pin", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pin })
    });
    const data = await res.json();
    if (res.ok && data.success) {
      sessionStorage.setItem("gsm_admin_auth", "true");
      document.getElementById("pin-modal").classList.remove("open");
      await loadAdminData();
      setupWebSocket();
      startAdminPolling();
    } else {
      alert("Invalid PIN. Please try again.");
    }
  } catch (err) {
    alert("Authentication failed: " + err.message);
  }
}

function startAdminPolling() {
  if (adminPollingTimer) clearInterval(adminPollingTimer);
  adminPollingTimer = setInterval(() => {
    if (sessionStorage.getItem("gsm_admin_auth")) {
      fetchOrders();
      fetchStats();
    }
  }, 6000);
}

async function refreshOrdersNow() {
  await Promise.all([fetchOrders(), fetchStats()]);
}

function adminLogout() {
  sessionStorage.removeItem("gsm_admin_auth");
  window.location.reload();
}

// Navigation Tabs
function switchAdminTab(target) {
  const tabs = document.querySelectorAll(".admin-nav-tab");
  tabs.forEach(t => t.classList.toggle("active", t.dataset.target === target));
  document.querySelectorAll(".admin-view-panel").forEach(p => p.style.display = "none");
  const panel = document.getElementById(target);
  if (panel) panel.style.display = "block";
}

function setupTabs() {
  const tabs = document.querySelectorAll(".admin-nav-tab");
  tabs.forEach(tab => {
    tab.addEventListener("click", () => {
      switchAdminTab(tab.dataset.target);
    });
  });
}

// Load All Backend Data
async function loadAdminData() {
  await Promise.all([
    fetchStats(),
    fetchOrders(),
    fetchProducts(),
    fetchCategories(),
    fetchSocieties(),
    fetchBanners(),
    fetchCoupons(),
    fetchDeliveryTiers(),
    fetchSettings(),
    fetchAlertSettings(),
    fetchBuckets(),
    fetchGoogleSheetStatus()
  ]);
  updateConnectionBadge();
  updateBrowserAlertBtn();
}

function updateConnectionBadge() {
  const wsPill = document.getElementById("ws-status-pill");
  if (!wsPill) return;
  const dbTag = adminStats.storage_backend === "neon-postgres" ? " • Neon Cloud DB" : " • Temp Local DB";
  if (adminWebSocket && adminWebSocket.readyState === WebSocket.OPEN) {
    wsPill.innerText = "🟢 Live Alerts" + dbTag;
    wsPill.style.color = adminStats.storage_backend === "neon-postgres" ? "#4ade80" : "#fbbf24";
  } else {
    wsPill.innerText = "🟢 Sync" + dbTag;
    wsPill.style.color = adminStats.storage_backend === "neon-postgres" ? "#4ade80" : "#fbbf24";
  }
}

// Fetch Stats
async function fetchStats() {
  try {
    const res = await fetch("/api/admin/stats");
    if (!res.ok) throw new Error("Stats error");
    adminStats = await res.json();
    document.getElementById("stat-today-sales").innerText = `₹${adminStats.today_sales}`;
    document.getElementById("stat-today-orders").innerText = adminStats.today_orders;
    document.getElementById("stat-pending-orders").innerText = adminStats.pending_orders;
    document.getElementById("stat-total-products").innerText = `${adminStats.in_stock_products} / ${adminStats.total_products}`;
    const couponStat = document.getElementById("stat-active-coupons");
    if (couponStat) couponStat.innerText = adminStats.active_coupons || 0;
    updateConnectionBadge();
  } catch (err) {
    console.error("Failed to fetch stats", err);
    const wsPill = document.getElementById("ws-status-pill");
    if (wsPill) {
      wsPill.innerText = "🟡 Reconnecting...";
      wsPill.style.color = "#fbbf24";
    }
  }
}

// Fetch Orders
async function fetchOrders() {
  try {
    const res = await fetch("/api/admin/orders");
    if (!res.ok) throw new Error("Orders error");
    const freshOrders = await res.json();
    if (ordersInitialized) {
      const newlyArrived = freshOrders.filter(o => !knownOrderIds.has(o.id) && o.order_status === "RECEIVED");
      if (newlyArrived.length > 0) {
        playOrderChime(newlyArrived[0]);
        showNewOrderToast(newlyArrived[0]);
        triggerBrowserOrderNotification(newlyArrived[0]);
      }
    }
    knownOrderIds = new Set(freshOrders.map(o => o.id));
    ordersInitialized = true;
    adminOrders = freshOrders;
    renderOrders();
    updateConnectionBadge();
  } catch (err) {
    console.error("Failed to fetch orders", err);
  }
}

function formatOrderAge(createdAtStr) {
  if (!createdAtStr) return "";
  const iso = String(createdAtStr).replace(" ", "T");
  const dt = new Date(iso);
  if (isNaN(dt.getTime())) return "";
  const mins = Math.max(0, Math.floor((Date.now() - dt.getTime()) / 60000));
  if (mins < 1) return "Just now";
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  return `${hrs}h ${mins % 60}m ago`;
}

function renderLiveOrdersTicker() {
  const summaryEl = document.getElementById("live-ticker-summary");
  const itemsEl = document.getElementById("live-ticker-items");
  if (!summaryEl || !itemsEl) return;

  const active = adminOrders.filter(o => ["RECEIVED", "PACKING", "OUT_FOR_DELIVERY"].includes(o.order_status));
  const recCnt = active.filter(o => o.order_status === "RECEIVED").length;
  const packCnt = active.filter(o => o.order_status === "PACKING").length;
  const delCnt = active.filter(o => o.order_status === "OUT_FOR_DELIVERY").length;

  if (active.length === 0) {
    summaryEl.innerText = "Waiting for new orders • Alerts active";
    itemsEl.innerHTML = `<span style="font-size: 11.5px; color: #94a3b8;">New orders and live stage transitions will stream here automatically.</span>`;
    return;
  }

  summaryEl.innerText = `${active.length} active: ${recCnt} Received • ${packCnt} Packing • ${delCnt} Out for Delivery`;
  const pillColorMap = {
    "RECEIVED": "#f59e0b",
    "PACKING": "#3b82f6",
    "OUT_FOR_DELIVERY": "#22c55e"
  };
  itemsEl.innerHTML = active.map(o => `
    <div style="flex: 0 0 auto; background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.22); border-radius: 10px; padding: 6px 10px; font-size: 11.5px; cursor: pointer;"
         onclick="filterOrdersByStatus('${o.order_status}')">
      <div style="display: flex; align-items: center; gap: 6px;">
        <span style="width: 7px; height: 7px; border-radius: 50%; background: ${pillColorMap[o.order_status] || '#fff'}; display: inline-block;"></span>
        <strong>#${escAdminHtml(o.id)}</strong>
        <span style="color: #86efac; font-weight: 800;">₹${o.total_amount}</span>
        <span style="opacity: 0.8; font-size: 10.5px;">${formatOrderAge(o.created_at)}</span>
      </div>
      <div style="font-size: 10.5px; color: #cbd5e1; margin-top: 2px;">
        Flat ${escAdminHtml(o.flat_no)}, ${escAdminHtml(o.tower)} • ${escAdminHtml(o.order_status.replace(/_/g, " "))}
      </div>
    </div>
  `).join("");
}

function filterOrdersByStatus(status) {
  currentStatusFilter = status || "ALL";
  document.querySelectorAll(".order-filter-pill").forEach(p => {
    p.classList.toggle("active", p.dataset.status === currentStatusFilter);
  });
  renderOrders();
}

function updateBrowserAlertBtn() {
  const btn = document.getElementById("btn-enable-browser-alerts");
  if (!btn || !("Notification" in window)) return;
  if (Notification.permission === "granted") {
    btn.innerText = "🔔 Browser Alerts ON";
    btn.style.background = "#16a34a";
  } else if (Notification.permission === "denied") {
    btn.innerText = "🔕 Alerts Blocked in Browser";
  } else {
    btn.innerText = "🔔 Enable Phone/Browser Alerts";
  }
}

async function requestBrowserOrderAlerts(btn) {
  if (!("Notification" in window)) {
    alert("This browser does not support desktop/mobile popup notifications. Use the free ntfy app or CallMeBot WhatsApp alerts in Store Settings!");
    return;
  }
  const perm = await Notification.requestPermission();
  updateBrowserAlertBtn();
  if (perm === "granted") {
    new Notification("Guruji Superstore Alerts Enabled", {
      body: "You will now receive instant popups on this device when orders arrive.",
      icon: "/static/images/icon-192.png"
    });
  }
}

function triggerBrowserOrderNotification(order, customTitle) {
  try {
    if ("Notification" in window && Notification.permission === "granted" && order) {
      const title = customTitle || `🔔 New Order #${order.id} (₹${order.total_amount})`;
      const body = `${order.customer_name} • Flat ${order.flat_no}, ${order.tower}, ${order.society_name}`;
      new Notification(title, { body, icon: "/static/images/icon-192.png" });
    }
  } catch (e) {}
}

function renderOrders() {
  renderLiveOrdersTicker();
  const container = document.getElementById("admin-orders-list");
  if (!container) return;

  let filtered = adminOrders;

  if (currentStatusFilter !== "ALL") {
    filtered = filtered.filter(o => o.order_status === currentStatusFilter);
  }

  if (currentSocietyFilter !== "ALL") {
    filtered = filtered.filter(o => o.society_name === currentSocietyFilter);
  }

  if (filtered.length === 0) {
    container.innerHTML = `
      <div style="text-align: center; padding: 48px 16px; background: white; border-radius: 16px; border: 1px solid #e2e8f0;">
        <div style="font-size: 36px; margin-bottom: 8px;">📭</div>
        <h4 style="font-size: 15px; font-weight: 700; color: #1e293b;">No orders found</h4>
        <p style="font-size: 12px; color: #64748b;">No orders matching your active filter criteria.</p>
      </div>
    `;
    return;
  }

  container.innerHTML = filtered.map(o => {
    const statusBadges = {
      "RECEIVED": `<span class="status-pill status-received">📋 Received</span>`,
      "PACKING": `<span class="status-pill status-packing">📦 Packing</span>`,
      "OUT_FOR_DELIVERY": `<span class="status-pill status-delivery">🛵 Out for Delivery</span>`,
      "DELIVERED": `<span class="status-pill status-delivered">🎉 Delivered</span>`,
      "CANCELLED": `<span class="status-pill status-cancelled">❌ Cancelled</span>`
    };

    return `
      <div class="admin-order-card">
        <div class="admin-order-header">
          <div>
            <div style="display: flex; align-items: center; gap: 8px;">
              <strong style="font-size: 16px; color: #0f172a;">#${o.id}</strong>
              ${statusBadges[o.order_status] || o.order_status}
              ${o.coupon_code ? `<span style="background: #fef3c7; color: #b45309; font-size: 10px; font-weight: 800; padding: 2px 6px; border-radius: 4px;">Coupon: ${o.coupon_code} (-₹${o.discount_amount})</span>` : ''}
            </div>
            <span style="font-size: 11px; color: #64748b;">Placed: ${o.created_at}</span>
          </div>

          <div style="text-align: right;">
            <strong style="font-size: 19px; color: #0c831f;">₹${o.total_amount}</strong>
            <span style="font-size: 11px; display: block; color: #475569;">
              ${o.payment_method === 'COD' ? '💵 Cash on Delivery' : '📲 UPI QR on Delivery'}
            </span>
          </div>
        </div>

        <!-- Customer & Flat Box -->
        <div style="background: #f8fafc; border-radius: 12px; padding: 12px; margin: 12px 0; border-left: 4px solid #0c831f;">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 8px;">
            <div>
              <strong style="font-size: 14px; color: #0f172a;">${o.customer_name}</strong>
              <div style="font-size: 13.5px; font-weight: 800; color: #1e293b; margin-top: 2px;">
                🏢 Flat ${o.flat_no}, ${o.tower}
              </div>
              <div style="font-size: 12px; color: #0c831f; font-weight: 700;">
                📍 ${o.society_name}
              </div>
            </div>

            <div style="display: flex; gap: 6px;">
              <a href="tel:${o.phone_number}" class="btn-micro" style="background: #e2e8f0; color: #0f172a; text-decoration: none;">
                📞 Call (${o.phone_number})
              </a>
              <a href="https://wa.me/91${o.phone_number.replace(/\D/g, '').slice(-10)}?text=Namaste%20${encodeURIComponent(o.customer_name)}%20ji%2C%20Guruji%20Superstore%20here%20regarding%20your%20Order%20${o.id}" 
                 target="_blank" class="btn-micro" style="background: #25D366; color: white; text-decoration: none;">
                💬 WhatsApp
              </a>
            </div>
          </div>
          ${o.notes ? `<p style="font-size: 11px; color: #b45309; margin-top: 6px; font-style: italic;">Note: "${o.notes}"</p>` : ''}
        </div>

        <!-- Ordered Items Summary -->
        <div style="margin-bottom: 12px;">
          <strong style="font-size: 12px; color: #64748b; text-transform: uppercase;">Items (${o.items.length}):</strong>
          <div style="margin-top: 6px; display: flex; flex-direction: column; gap: 4px;">
            ${o.items.map(it => `
              <div style="display: flex; justify-content: space-between; font-size: 12px;">
                <span>• <strong>${it.product_name}</strong> (${it.unit}) × <strong>${it.quantity}</strong></span>
                <span style="font-weight: 600;">₹${it.total}</span>
              </div>
            `).join("")}
          </div>
          <div style="font-size: 11px; color: #64748b; margin-top: 6px; display: flex; justify-content: space-between;">
            <span>Subtotal: ₹${o.subtotal || o.total_amount} | Delivery: ${o.delivery_fee > 0 ? '₹'+o.delivery_fee : 'FREE'}</span>
            ${o.discount_amount > 0 ? `<span style="color: #0c831f; font-weight: 700;">Discount: −₹${o.discount_amount}</span>` : ''}
          </div>
        </div>

        <!-- Actions Bar -->
        <div class="admin-order-actions">
          <div style="display: flex; gap: 6px; flex-wrap: wrap;">
            ${o.order_status === 'RECEIVED' ? `
              <button class="btn-action-status btn-status-packing" onclick="changeOrderStatus('${o.id}', 'PACKING')">
                📦 Mark Packing
              </button>
            ` : ''}
            
            ${(o.order_status === 'RECEIVED' || o.order_status === 'PACKING') ? `
              <button class="btn-action-status btn-status-delivery" onclick="changeOrderStatus('${o.id}', 'OUT_FOR_DELIVERY')">
                🛵 Send Out for Delivery
              </button>
            ` : ''}

            ${o.order_status === 'OUT_FOR_DELIVERY' ? `
              <button class="btn-action-status btn-status-delivered" onclick="changeOrderStatus('${o.id}', 'DELIVERED')">
                ✅ Mark Delivered
              </button>
            ` : ''}

            ${(o.order_status !== 'DELIVERED' && o.order_status !== 'CANCELLED') ? `
              <button class="btn-action-status btn-status-cancel" onclick="changeOrderStatus('${o.id}', 'CANCELLED', this)">
                ✕ Cancel
              </button>
            ` : ''}

            ${o.order_status === 'CANCELLED' ? `
              <button class="btn-action-status" style="background: #f1f5f9; color: #b91c1c; border: 1px solid #fecaca;" onclick="deleteCancelledOrder('${o.id}')">
                🗑️ Remove
              </button>
            ` : ''}
          </div>

          <div style="display: flex; gap: 6px; align-items: center;">
            <a href="/track?order_id=${o.id}" target="_blank" class="btn-micro" style="background: #eef4fc; color: #08254c; border: 1px solid #c2d6f0; text-decoration: none;">
              📍 Track
            </a>
            <button class="btn-micro" style="background: #f1f5f9; border: 1px solid #cbd5e1; cursor: pointer;" onclick="printOrderSlip('${o.id}')">
              🖨️ Print Delivery Slip
            </button>
          </div>
        </div>
      </div>
    `;
  }).join("");
}

// Change Order Status
async function changeOrderStatus(orderId, newStatus, btnEl) {
  if (newStatus === "CANCELLED" && !confirm(`Cancel Order #${orderId}? Stock will be restored.`)) {
    return;
  }
  if (btnEl) {
    btnEl.disabled = true;
    btnEl.style.opacity = "0.6";
  }
  try {
    const res = await fetch(`/api/admin/orders/${encodeURIComponent(orderId)}/status`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status: newStatus })
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "Failed to update order status");
    }
    await Promise.all([fetchOrders(), fetchStats(), fetchProducts()]);
  } catch (err) {
    alert("Error updating order: " + err.message);
    if (btnEl) {
      btnEl.disabled = false;
      btnEl.style.opacity = "1";
    }
  }
}

async function deleteCancelledOrder(orderId) {
  if (!confirm(`Permanently remove cancelled order #${orderId}?`)) return;
  try {
    const res = await fetch(`/api/admin/orders/${encodeURIComponent(orderId)}`, {
      method: "DELETE"
    });
    if (!res.ok) {
      const data = await res.json();
      throw new Error(data.detail || "Failed to delete order");
    }
    await Promise.all([fetchOrders(), fetchStats()]);
  } catch (err) {
    alert("Error removing order: " + err.message);
  }
}

// Print Order Slip / KOT format
function printOrderSlip(orderId) {
  const o = adminOrders.find(item => item.id === orderId);
  if (!o) return;

  const storeName = (adminSettings.store_name || "Guruji Superstore").toUpperCase();
  const area = adminSettings.delivery_area || "Fortunate Prime & Fortune Residency, Rajnagar Ext.";
  const phone = adminSettings.store_phone || "+91-7835872248";

  const printWindow = window.open("", "_blank", "width=380,height=600");
  printWindow.document.write(`
    <html>
    <head>
      <title>${storeName} - Order ${o.id}</title>
      <style>
        body { font-family: monospace; padding: 12px; margin: 0; font-size: 13px; color: #000; }
        .center { text-align: center; }
        .bold { font-weight: bold; }
        .dashed { border-top: 1px dashed #000; margin: 8px 0; }
        .row { display: flex; justify-content: space-between; }
        h2 { margin: 0 0 4px 0; font-size: 17px; }
      </style>
    </head>
    <body>
      <div class="center">
        <h2>${storeName}</h2>
        <div>${area}</div>
        <div>Ph: ${phone}</div>
        <div class="dashed"></div>
        <div class="bold" style="font-size: 14px;">DELIVERY SLIP</div>
        <div>Order: #${o.id}</div>
        <div>Date: ${o.created_at}</div>
      </div>

      <div class="dashed"></div>
      <div><strong>CUSTOMER:</strong> ${o.customer_name} (${o.phone_number})</div>
      <div style="font-size: 14px; margin: 4px 0;"><strong>FLAT:</strong> ${o.flat_no}, ${o.tower}</div>
      <div><strong>SOCIETY:</strong> ${o.society_name}</div>
      ${o.notes ? `<div><strong>NOTE:</strong> ${o.notes}</div>` : ''}

      <div class="dashed"></div>
      <div class="bold">ITEMS:</div>
      ${o.items.map(it => `
        <div class="row">
          <span>${it.product_name} (${it.unit}) x${it.quantity}</span>
          <span>₹${it.total}</span>
        </div>
      `).join("")}

      <div class="dashed"></div>
      <div class="row">
        <span>Subtotal:</span>
        <span>₹${o.subtotal || o.total_amount}</span>
      </div>
      <div class="row">
        <span>Delivery Fee:</span>
        <span>${o.delivery_fee > 0 ? '₹'+o.delivery_fee : 'FREE'}</span>
      </div>
      ${o.discount_amount > 0 ? `
        <div class="row" style="color: #0c831f;">
          <span>Coupon (${o.coupon_code}):</span>
          <span>-₹${o.discount_amount}</span>
        </div>
      ` : ''}

      <div class="dashed"></div>
      <div class="row bold" style="font-size: 16px;">
        <span>TOTAL TO COLLECT:</span>
        <span>₹${o.total_amount}</span>
      </div>
      <div class="center" style="margin-top: 6px;">
        Payment: <strong>${o.payment_method === 'COD' ? 'CASH ON DELIVERY' : 'UPI QR ON DELIVERY'}</strong>
      </div>

      <div class="dashed"></div>
      <div class="center" style="font-size: 11px;">
        *** Thank you for shopping local! ***<br>
        Instant Delivery • NO Minimum Order Value • ₹0 Handling Charge
      </div>
      <script>
        window.onload = function() { window.print(); }
      </script>
    </body>
    </html>
  `);
  printWindow.document.close();
}

// Product Inventory Management
async function fetchProducts() {
  try {
    const res = await fetch("/api/products");
    adminProducts = await res.json();
    renderInventoryTable();
  } catch (err) {
    console.error("Failed to fetch products", err);
  }
}

function renderInventoryTable() {
  const tbody = document.getElementById("inventory-table-body");
  if (!tbody) return;

  const searchVal = document.getElementById("inventory-search")?.value.toLowerCase().trim() || "";
  const catVal = document.getElementById("inventory-cat-filter")?.value || "ALL";

  let filtered = adminProducts;

  if (catVal && catVal !== "ALL" && catVal !== "All") {
    filtered = filtered.filter(p => p.category === catVal);
  }

  if (searchVal) {
    filtered = filtered.filter(p =>
      p.name.toLowerCase().includes(searchVal) ||
      p.unit.toLowerCase().includes(searchVal) ||
      (p.barcode && p.barcode.toLowerCase().includes(searchVal))
    );
  }

  document.getElementById("inventory-count-badge").innerText = `${filtered.length} products listed`;

  if (filtered.length === 0) {
    if (adminProducts.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="6" style="text-align: center; padding: 40px 16px; color: #64748b;">
            <div style="font-size: 32px; margin-bottom: 8px;">🛒</div>
            <strong style="color: #0f172a;">Inventory is currently blank</strong>
            <p style="font-size: 12.5px; margin-top: 4px;">Create your custom categories first in <strong>📂 Categories</strong>, then click <strong>+ Add New Product</strong> to list items.</p>
          </td>
        </tr>
      `;
    } else {
      tbody.innerHTML = `
        <tr>
          <td colspan="6" style="text-align: center; padding: 36px 16px; color: #64748b;">
            <div style="font-size: 28px; margin-bottom: 6px;">📦</div>
            <strong>No products match the active filter</strong>
            <div style="margin-top: 8px;">
              <button type="button" class="btn-micro" style="background: #eef4fc; color: #08254c; border: 1px solid #c2d6f0; cursor: pointer;" onclick="document.getElementById('inventory-search').value=''; document.getElementById('inventory-cat-filter').value='ALL'; renderInventoryTable();">
                Show All Products
              </button>
            </div>
          </td>
        </tr>
      `;
    }
    return;
  }

  tbody.innerHTML = filtered.map(p => `
    <tr>
      <td>
        <div style="display: flex; align-items: center; gap: 10px;">
          <img src="${escAdminHtml(p.image_url || '/static/images/logo-mark.png')}" 
               onerror="this.src='/static/images/logo-mark.png'"
               style="width: 38px; height: 38px; object-fit: contain; background: #fff; border: 1px solid #e2e8f0; border-radius: 6px;">
          <div>
            <strong style="color: #0f172a; font-size: 13px;">${escAdminHtml(p.name)}</strong>
            <span style="display: block; font-size: 11px; color: #64748b;">
              ${escAdminHtml(p.category)}${p.barcode ? ` • <code style="background:#f1f5f9;padding:1px 5px;border-radius:4px;">${escAdminHtml(p.barcode)}</code>` : ''}
            </span>
          </div>
        </div>
      </td>
      <td><span style="font-size: 12px; font-weight: 700; color: #475569;">${escAdminHtml(p.unit)}</span></td>
      <td>
        <div style="display: flex; align-items: center; gap: 4px;">
          <span style="font-size: 12px; color: #64748b;">₹</span>
          <input type="number" step="0.5" min="0" id="inv-price-${p.id}" value="${p.price}"
                 style="width: 68px; padding: 4px 6px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12.5px; font-weight: 800; color: #0c831f;"
                 onkeydown="if(event.key==='Enter'){quickSavePrice(${p.id}, this.closest('tr').querySelector('.btn-quick-save'));}">
        </div>
      </td>
      <td>
        <div style="display: flex; align-items: center; gap: 4px;">
          <span style="font-size: 12px; color: #64748b;">₹</span>
          <input type="number" step="0.5" min="0" id="inv-mrp-${p.id}" value="${p.mrp}"
                 style="width: 68px; padding: 4px 6px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 12.5px; font-weight: 700; color: #334155;"
                 onkeydown="if(event.key==='Enter'){quickSavePrice(${p.id}, this.closest('tr').querySelector('.btn-quick-save'));}">
        </div>
      </td>
      <td>
        <button class="btn-micro" 
                style="background: ${p.is_available && p.stock_quantity > 0 ? '#dcfce7' : '#fee2e2'}; color: ${p.is_available && p.stock_quantity > 0 ? '#166534' : '#991b1b'}; font-weight: 700; cursor: pointer;"
                onclick="toggleStock(${p.id}, this)">
          ${p.is_available && p.stock_quantity > 0 ? `🟢 In Stock (${p.stock_quantity})` : `🔴 Out of Stock (${p.stock_quantity})`}
        </button>
      </td>
      <td>
        <div style="display: flex; gap: 5px;">
          <button class="btn-micro btn-quick-save" style="background: #dcfce7; color: #166534; border: 1px solid #86efac; cursor: pointer;" onclick="quickSavePrice(${p.id}, this)">
            💾 Save
          </button>
          <button class="btn-micro" style="background: #eef4fc; color: #08254c; border: 1px solid #c2d6f0; cursor: pointer;" onclick="openEditProductModal(${p.id})">
            ✏️ Edit
          </button>
          <button class="btn-micro" style="background: #fee2e2; color: #dc2626; cursor: pointer;" onclick="deleteProduct(${p.id}, this)">
            🗑️
          </button>
        </div>
      </td>
    </tr>
  `).join("");
}

async function quickSavePrice(productId, btn) {
  const priceEl = document.getElementById(`inv-price-${productId}`);
  const mrpEl = document.getElementById(`inv-mrp-${productId}`);
  const price = parseFloat(priceEl?.value);
  const mrp = parseFloat(mrpEl?.value);
  if (isNaN(price) || price < 0) {
    alert("Enter a valid Selling Price");
    return;
  }
  const finalMrp = (!isNaN(mrp) && mrp > 0) ? mrp : price;
  const origText = btn ? btn.innerText : "💾 Save";
  if (btn) { btn.disabled = true; btn.innerText = "Saving..."; }
  try {
    const res = await fetch(`/api/admin/products/${productId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ price, mrp: finalMrp })
    });
    if (!res.ok) throw new Error("Failed");
    const prod = adminProducts.find(x => x.id === productId);
    if (prod) { prod.price = price; prod.mrp = finalMrp; }
    if (btn) {
      btn.innerText = "✅ Saved";
      setTimeout(() => { btn.disabled = false; btn.innerText = origText; }, 1200);
    }
  } catch (err) {
    alert("Failed to update price: " + err.message);
    if (btn) { btn.disabled = false; btn.innerText = origText; }
  }
}

let pendingNewProdDataUrl = "";
let pendingEditProdDataUrl = "";

function compressImageFileToDataUrl(file, maxDim = 560, quality = 0.85) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error("Could not read image file"));
    reader.onload = () => {
      const img = new Image();
      img.onerror = () => reject(new Error("Invalid image file"));
      img.onload = () => {
        const longest = Math.max(img.width, img.height);
        const scale = longest > maxDim ? (maxDim / longest) : 1;
        const w = Math.max(1, Math.round(img.width * scale));
        const h = Math.max(1, Math.round(img.height * scale));
        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext("2d");
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(0, 0, w, h);
        ctx.drawImage(img, 0, 0, w, h);
        resolve(canvas.toDataURL("image/jpeg", quality));
      };
      img.src = reader.result;
    };
    reader.readAsDataURL(file);
  });
}

function getProductPhotoState(mode) {
  const isNew = mode === "new";
  return {
    isNew,
    fileEl: document.getElementById(isNew ? "new-prod-file" : "edit-prod-file"),
    urlEl: document.getElementById(isNew ? "new-prod-image" : "edit-prod-image"),
    previewEl: document.getElementById(isNew ? "new-prod-img-preview" : "edit-prod-img-preview"),
    statusEl: document.getElementById(isNew ? "new-prod-file-status" : "edit-prod-file-status")
  };
}

function updateProductPreview(mode) {
  const { isNew, urlEl, previewEl, statusEl } = getProductPhotoState(mode);
  const dataUrl = isNew ? pendingNewProdDataUrl : pendingEditProdDataUrl;
  const activeSrc = dataUrl || (urlEl ? urlEl.value.trim() : "");
  if (previewEl) {
    if (activeSrc) {
      previewEl.src = activeSrc;
      previewEl.style.display = "block";
    } else {
      previewEl.style.display = "none";
    }
  }
  if (statusEl) {
    if (dataUrl) {
      const approxKb = Math.max(1, Math.round((dataUrl.length * 0.75) / 1024));
      statusEl.innerText = `✅ Uploaded photo ready (~${approxKb} KB)`;
      statusEl.style.color = "#166534";
    } else if (urlEl && urlEl.value.trim()) {
      statusEl.innerText = "🔗 Using image URL / path below";
      statusEl.style.color = "#08254c";
    } else {
      statusEl.innerText = "Choose from camera/gallery or paste a link below";
      statusEl.style.color = "#64748b";
    }
  }
}

function onProductImageUrlInput(mode) {
  if (mode === "new") pendingNewProdDataUrl = "";
  else pendingEditProdDataUrl = "";
  const { fileEl } = getProductPhotoState(mode);
  if (fileEl) fileEl.value = "";
  updateProductPreview(mode);
}

function clearProductPhoto(mode) {
  if (mode === "new") pendingNewProdDataUrl = "";
  else pendingEditProdDataUrl = "";
  const { fileEl, urlEl } = getProductPhotoState(mode);
  if (fileEl) fileEl.value = "";
  if (urlEl) {
    urlEl.value = "";
    urlEl.placeholder = "https://... or /static/images/products/...";
  }
  updateProductPreview(mode);
}

async function handleProductFileSelect(mode, e) {
  const file = e.target.files?.[0];
  if (!file) return;
  const { statusEl, urlEl } = getProductPhotoState(mode);
  if (statusEl) {
    statusEl.innerText = "⏳ Optimizing photo...";
    statusEl.style.color = "#b45309";
  }
  try {
    const dataUrl = await compressImageFileToDataUrl(file, 560, 0.85);
    if (mode === "new") pendingNewProdDataUrl = dataUrl;
    else pendingEditProdDataUrl = dataUrl;
    if (urlEl) {
      urlEl.value = "";
      urlEl.placeholder = "Uploaded photo attached (or paste URL to replace)";
    }
    updateProductPreview(mode);
  } catch (err) {
    alert("Could not process photo: " + err.message);
    updateProductPreview(mode);
  }
}

function openAddProductModal(prefill) {
  const form = document.getElementById("new-product-form");
  if (form) form.reset();
  pendingNewProdDataUrl = "";
  const newUrlEl = document.getElementById("new-prod-image");
  if (newUrlEl) newUrlEl.placeholder = "https://... or /static/images/products/...";
  document.getElementById("new-prod-stock").value = "50";
  const badgeEl = document.getElementById("barcode-autofill-badge");

  if (prefill) {
    document.getElementById("new-prod-barcode").value = prefill.barcode || "";
    document.getElementById("new-prod-name").value = prefill.name || "";
    if (prefill.category) document.getElementById("new-prod-cat").value = prefill.category;
    document.getElementById("new-prod-unit").value = prefill.unit || "";
    document.getElementById("new-prod-image").value = prefill.image_url || "";
    if (prefill.price_hint) {
      document.getElementById("new-prod-mrp").value = prefill.price_hint;
      document.getElementById("new-prod-price").value = prefill.price_hint;
    }
    if (badgeEl) {
      badgeEl.style.display = "block";
      badgeEl.innerText = prefill.badgeText || "✨ Auto-filled from barcode! Verify MRP & Selling Price.";
      badgeEl.style.background = prefill.isWarning ? "#fef3c7" : "#ecfdf5";
      badgeEl.style.color = prefill.isWarning ? "#92400e" : "#166534";
      badgeEl.style.borderColor = prefill.isWarning ? "#fcd34d" : "#86efac";
    }
  } else if (badgeEl) {
    badgeEl.style.display = "none";
  }

  updateProductPreview("new");
  document.getElementById("new-product-modal").classList.add("open");

  if (prefill && prefill.name) {
    setTimeout(() => document.getElementById("new-prod-mrp")?.focus(), 150);
  } else if (prefill && prefill.barcode) {
    setTimeout(() => document.getElementById("new-prod-name")?.focus(), 150);
  }
}

function updateNewProductPreview() {
  updateProductPreview("new");
}

function openEditProductModal(productId) {
  const p = adminProducts.find(item => item.id === productId);
  if (!p) return;

  document.getElementById("edit-prod-id").value = p.id;
  document.getElementById("edit-prod-barcode").value = p.barcode || "";
  document.getElementById("edit-prod-name").value = p.name;
  document.getElementById("edit-prod-cat").value = p.category;
  document.getElementById("edit-prod-unit").value = p.unit;
  document.getElementById("edit-prod-stock").value = p.stock_quantity;
  document.getElementById("edit-prod-price").value = p.price;
  document.getElementById("edit-prod-mrp").value = p.mrp;

  const fileEl = document.getElementById("edit-prod-file");
  if (fileEl) fileEl.value = "";
  const editUrlEl = document.getElementById("edit-prod-image");
  const rawImg = p.image_url || "";
  if (rawImg.startsWith("data:image/")) {
    pendingEditProdDataUrl = rawImg;
    if (editUrlEl) {
      editUrlEl.value = "";
      editUrlEl.placeholder = "Uploaded photo attached (or paste URL to replace)";
    }
  } else {
    pendingEditProdDataUrl = "";
    if (editUrlEl) {
      editUrlEl.value = rawImg;
      editUrlEl.placeholder = "https://... or /static/images/products/...";
    }
  }
  updateProductPreview("edit");

  document.getElementById("edit-product-modal").classList.add("open");
}

async function submitEditProduct(e) {
  e.preventDefault();
  const id = parseInt(document.getElementById("edit-prod-id").value, 10);
  const barcode = document.getElementById("edit-prod-barcode")?.value.trim() || "";
  const name = document.getElementById("edit-prod-name").value.trim();
  const category = document.getElementById("edit-prod-cat").value;
  const unit = document.getElementById("edit-prod-unit").value.trim();
  const stockQty = parseInt(document.getElementById("edit-prod-stock").value || "0", 10);
  const price = parseFloat(document.getElementById("edit-prod-price").value);
  const mrp = parseFloat(document.getElementById("edit-prod-mrp").value || price);
  const imageUrl = pendingEditProdDataUrl || document.getElementById("edit-prod-image").value.trim();

  try {
    const res = await fetch(`/api/admin/products/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        barcode,
        name,
        category,
        unit,
        price,
        mrp,
        stock_quantity: stockQty,
        is_available: stockQty > 0 ? 1 : 0,
        image_url: imageUrl
      })
    });
    if (res.ok) {
      pendingEditProdDataUrl = "";
      document.getElementById("edit-product-modal").classList.remove("open");
      const existing = adminProducts.find(item => item.id === id);
      if (existing) {
        Object.assign(existing, {
          barcode, name, category, unit,
          stock_quantity: stockQty,
          is_available: stockQty > 0 ? 1 : 0,
          price, mrp, image_url: imageUrl
        });
        renderInventoryTable();
      } else {
        await fetchProducts();
      }
      fetchCategories();
      fetchStats();
      alert("Product updated successfully!");
    } else {
      alert("Failed to update product.");
    }
  } catch (err) {
    alert("Error updating product: " + err.message);
  }
}

async function toggleStock(productId, btn) {
  if (btn) { btn.disabled = true; btn.innerText = "Updating..."; }
  try {
    const res = await fetch(`/api/admin/products/${productId}/toggle-stock`, { method: "POST" });
    if (res.ok) {
      const data = await res.json();
      const prod = adminProducts.find(p => p.id === productId);
      if (prod) {
        prod.is_available = data.is_available;
        if (prod.is_available === 1 && prod.stock_quantity <= 0) {
          prod.stock_quantity = 50;
        }
        renderInventoryTable();
      } else {
        await fetchProducts();
      }
      fetchCategories();
      fetchStats();
    } else {
      if (btn) btn.disabled = false;
      alert("Failed to toggle stock status");
    }
  } catch (err) {
    if (btn) btn.disabled = false;
    alert("Failed to toggle stock status");
  }
}

async function deleteProduct(productId, btn) {
  if (!confirm("Are you sure you want to remove this item?")) return;
  if (btn) { btn.disabled = true; btn.innerText = "..."; }
  try {
    const res = await fetch(`/api/admin/products/${productId}`, { method: "DELETE" });
    if (res.ok) {
      adminProducts = adminProducts.filter(p => p.id !== productId);
      renderInventoryTable();
      fetchCategories();
      fetchStats();
    } else {
      if (btn) { btn.disabled = false; btn.innerText = "🗑️"; }
      alert("Failed to delete product");
    }
  } catch (err) {
    if (btn) { btn.disabled = false; btn.innerText = "🗑️"; }
    alert("Failed to delete product");
  }
}

async function submitNewProduct(e) {
  e.preventDefault();
  await saveNewProduct(false);
}

async function saveNewProductAndScanNext() {
  const form = document.getElementById("new-product-form");
  if (form && !form.reportValidity()) return;
  await saveNewProduct(true);
}

async function saveNewProduct(scanNextAfter) {
  const barcode = document.getElementById("new-prod-barcode")?.value.trim() || "";
  const name = document.getElementById("new-prod-name").value.trim();
  const category = document.getElementById("new-prod-cat").value;
  const unit = document.getElementById("new-prod-unit").value.trim();
  const stockQty = parseInt(document.getElementById("new-prod-stock")?.value || "50", 10);
  const price = parseFloat(document.getElementById("new-prod-price").value);
  const mrp = parseFloat(document.getElementById("new-prod-mrp").value || price);
  const imageUrl = pendingNewProdDataUrl || document.getElementById("new-prod-image").value.trim();

  try {
    const res = await fetch("/api/admin/products", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        barcode,
        name,
        category,
        unit,
        price,
        mrp,
        image_url: imageUrl,
        is_available: stockQty > 0 ? 1 : 0,
        stock_quantity: stockQty
      })
    });

    if (res.ok) {
      pendingNewProdDataUrl = "";
      document.getElementById("new-product-modal").classList.remove("open");
      document.getElementById("new-product-form").reset();
      updateProductPreview("new");
      await Promise.all([fetchProducts(), fetchCategories(), fetchStats()]);
      if (scanNextAfter) {
        openBarcodeScanner();
      } else {
        alert("Product added successfully!");
      }
    } else {
      const errData = await res.json();
      alert("Error: " + (errData.detail || "Failed to save product"));
    }
  } catch (err) {
    alert("Error: " + err.message);
  }
}

// ======================================================
// Camera Barcode Scanner & Product Auto-Fill
// ======================================================
let html5QrScanner = null;
let isHandlingScan = false;
let torchOn = false;

function openBarcodeScannerFromModal() {
  document.getElementById("new-product-modal").classList.remove("open");
  openBarcodeScanner();
}

async function openBarcodeScanner() {
  isHandlingScan = false;
  torchOn = false;
  document.getElementById("manual-barcode-input").value = "";
  document.getElementById("scanner-torch-row").style.display = "none";
  const statusEl = document.getElementById("scanner-status-msg");
  statusEl.innerText = "📷 Starting camera... Allow camera permission when asked.";
  statusEl.style.background = "#eef4fc";
  statusEl.style.color = "#08254c";

  document.getElementById("barcode-scanner-modal").classList.add("open");

  if (typeof Html5Qrcode === "undefined") {
    statusEl.innerText = "Camera scanner library loading failed. Type barcode below to lookup.";
    statusEl.style.background = "#fef2f2";
    statusEl.style.color = "#b91c1c";
    return;
  }

  await stopBarcodeScanner();

  try {
    const formats = (typeof Html5QrcodeSupportedFormats !== "undefined") ? [
      Html5QrcodeSupportedFormats.EAN_13,
      Html5QrcodeSupportedFormats.EAN_8,
      Html5QrcodeSupportedFormats.UPC_A,
      Html5QrcodeSupportedFormats.UPC_E,
      Html5QrcodeSupportedFormats.CODE_128,
      Html5QrcodeSupportedFormats.QR_CODE
    ] : undefined;

    html5QrScanner = new Html5Qrcode("barcode-reader", {
      formatsToSupport: formats,
      useBarCodeDetectorIfSupported: true,
      verbose: false
    });

    await html5QrScanner.start(
      { facingMode: "environment" },
      {
        fps: 12,
        qrbox: { width: 260, height: 150 },
        aspectRatio: 1.4
      },
      (decodedText) => {
        if (!isHandlingScan) {
          handleDetectedBarcode(decodedText);
        }
      },
      () => {}
    );

    statusEl.innerText = "📦 Hold packet barcode inside the box";
    statusEl.style.background = "#ecfdf5";
    statusEl.style.color = "#166534";

    try {
      const caps = html5QrScanner.getRunningTrackCameraCapabilities();
      if (caps && caps.torchFeature && caps.torchFeature().isSupported()) {
        document.getElementById("scanner-torch-row").style.display = "block";
      }
    } catch (e) {}
  } catch (err) {
    console.warn("Camera start error:", err);
    statusEl.innerText = "⚠️ Camera unavailable/blocked. Check browser permission or enter barcode below.";
    statusEl.style.background = "#fef3c7";
    statusEl.style.color = "#92400e";
  }
}

async function stopBarcodeScanner() {
  if (html5QrScanner) {
    try {
      if (html5QrScanner.isScanning) {
        await html5QrScanner.stop();
      }
    } catch (e) {}
    try {
      html5QrScanner.clear();
    } catch (e) {}
    html5QrScanner = null;
  }
  torchOn = false;
}

async function closeBarcodeScanner() {
  await stopBarcodeScanner();
  document.getElementById("barcode-scanner-modal").classList.remove("open");
}

async function toggleScannerTorch() {
  if (!html5QrScanner) return;
  try {
    const caps = html5QrScanner.getRunningTrackCameraCapabilities();
    if (caps && caps.torchFeature && caps.torchFeature().isSupported()) {
      torchOn = !torchOn;
      await caps.torchFeature().apply(torchOn);
      const btn = document.getElementById("btn-toggle-torch");
      if (btn) btn.innerText = torchOn ? "🔦 Turn Flash OFF" : "🔦 Toggle Flash Light";
    }
  } catch (e) {
    console.warn("Torch toggle error:", e);
  }
}

function playScanBeep() {
  try {
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    if (!AudioContext) return;
    const ctx = new AudioContext();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(1150, ctx.currentTime);
    gain.gain.setValueAtTime(0.25, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.14);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start();
    osc.stop(ctx.currentTime + 0.15);
  } catch (e) {}
}

async function handleDetectedBarcode(rawCode) {
  const code = (rawCode || "").replace(/[^0-9A-Za-z]/g, "").trim();
  if (!code || code.length < 4) return;
  isHandlingScan = true;
  playScanBeep();

  const statusEl = document.getElementById("scanner-status-msg");
  if (statusEl) {
    statusEl.innerText = `🔍 Looking up barcode ${code}...`;
    statusEl.style.background = "#eef4fc";
    statusEl.style.color = "#08254c";
  }

  await stopBarcodeScanner();
  document.getElementById("barcode-scanner-modal").classList.remove("open");
  await fetchAndPopulateBarcode(code);
  isHandlingScan = false;
}

async function lookupManualBarcode(e) {
  e.preventDefault();
  const code = document.getElementById("manual-barcode-input").value.trim();
  if (!code) return;
  await handleDetectedBarcode(code);
}

async function lookupBarcodeFromField() {
  const code = document.getElementById("new-prod-barcode")?.value.trim();
  if (!code) {
    alert("Enter a barcode first or tap Scan.");
    return;
  }
  await fetchAndPopulateBarcode(code);
}

async function fetchAndPopulateBarcode(code) {
  try {
    const res = await fetch(`/api/admin/barcode/${encodeURIComponent(code)}`);
    const data = await res.json();
    if (!res.ok) {
      alert(data.detail || "Invalid barcode");
      return;
    }

    if (data.found_in_inventory && data.product) {
      document.getElementById("new-product-modal").classList.remove("open");
      openEditProductModal(data.product.id);
      setTimeout(() => alert(`Barcode ${data.barcode} is already on your shelf (${data.product.name})! You can edit its Price / MRP / Stock here.`), 120);
      return;
    }

    if (data.found_online && data.product) {
      openAddProductModal({
        barcode: data.barcode,
        name: data.product.name,
        category: data.product.category,
        unit: data.product.unit,
        image_url: data.product.image_url,
        price_hint: data.product.price_hint,
        badgeText: `✨ Auto-filled (${data.product.source}) for barcode ${data.barcode}! Enter printed MRP & Selling Price.`,
        isWarning: false
      });
    } else {
      openAddProductModal({
        barcode: data.barcode,
        badgeText: `Barcode ${data.barcode} not found online. Enter name & MRP once to save it to your store!`,
        isWarning: true
      });
    }
  } catch (err) {
    alert("Barcode lookup failed: " + err.message);
  }
}

// Coupons Management in Admin
async function fetchCoupons() {
  try {
    const res = await fetch("/api/admin/coupons");
    adminCoupons = await res.json();
    renderCouponsTable();
  } catch (err) {
    console.error("Failed to fetch coupons", err);
  }
}

function renderCouponsTable() {
  const container = document.getElementById("coupons-table-body");
  if (!container) return;

  if (adminCoupons.length === 0) {
    container.innerHTML = `<tr><td colspan="7" style="text-align: center; color: #64748b; padding: 24px;">No coupons created yet. Click "+ Create New Coupon" below.</td></tr>`;
    return;
  }

  container.innerHTML = adminCoupons.map(c => `
    <tr>
      <td>
        <strong style="color: #b45309; font-size: 14px; background: #fef3c7; padding: 4px 8px; border-radius: 6px; letter-spacing: 1px;">${c.code}</strong>
        <span style="display: block; font-size: 11px; color: #64748b; margin-top: 4px;">${c.title}</span>
      </td>
      <td>
        <strong style="color: #0c831f;">${c.discount_type === 'FLAT' ? '₹' + c.discount_val + ' Flat' : c.discount_val + '%'}</strong>
        ${c.max_discount > 0 ? `<span style="font-size: 10px; color: #64748b; display: block;">Cap: ₹${c.max_discount}</span>` : ''}
      </td>
      <td><strong>₹${c.min_order_amount}</strong></td>
      <td style="max-width: 200px; font-size: 11.5px; color: #475569;">
        ${c.terms || c.description || 'No conditions'}
      </td>
      <td>
        <button class="btn-micro" 
                style="background: ${c.is_active ? '#dcfce7' : '#fee2e2'}; color: ${c.is_active ? '#166534' : '#991b1b'}; font-weight: 700; cursor: pointer;"
                onclick="toggleCoupon(${c.id})">
          ${c.is_active ? '🟢 Active' : '🔴 Inactive'}
        </button>
      </td>
      <td>
        <button class="btn-micro" style="background: #fee2e2; color: #dc2626; cursor: pointer;" onclick="deleteCoupon(${c.id})">
          🗑️ Delete
        </button>
      </td>
    </tr>
  `).join("");
}

async function toggleCoupon(id) {
  try {
    await fetch(`/api/admin/coupons/${id}/toggle`, { method: "POST" });
    await fetchCoupons();
    await fetchStats();
  } catch (e) {
    alert("Failed to toggle coupon");
  }
}

async function deleteCoupon(id) {
  if (!confirm("Are you sure you want to delete this coupon?")) return;
  try {
    await fetch(`/api/admin/coupons/${id}`, { method: "DELETE" });
    await fetchCoupons();
    await fetchStats();
  } catch (e) {
    alert("Failed to delete coupon");
  }
}

async function submitNewCoupon(e) {
  e.preventDefault();
  const code = document.getElementById("new-coupon-code").value.trim().toUpperCase();
  const title = document.getElementById("new-coupon-title").value.trim();
  const discountType = document.getElementById("new-coupon-type").value;
  const discountVal = parseFloat(document.getElementById("new-coupon-val").value);
  const minOrder = parseFloat(document.getElementById("new-coupon-min").value || 0);
  const maxDiscount = parseFloat(document.getElementById("new-coupon-max").value || 0);
  const terms = document.getElementById("new-coupon-terms").value.trim();

  if (!code || isNaN(discountVal)) {
    alert("Please fill code and discount amount");
    return;
  }

  try {
    const res = await fetch("/api/admin/coupons", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        code, title, discount_type: discountType, discount_val: discountVal,
        min_order_amount: minOrder, max_discount: maxDiscount, terms, is_active: 1
      })
    });
    const data = await res.json();
    if (res.ok) {
      document.getElementById("new-coupon-modal").classList.remove("open");
      document.getElementById("new-coupon-form").reset();
      await fetchCoupons();
      await fetchStats();
      alert("Coupon created successfully!");
    } else {
      alert("Error: " + data.detail);
    }
  } catch (err) {
    alert("Error: " + err.message);
  }
}

// Delivery Tiers Management
async function fetchDeliveryTiers() {
  try {
    const res = await fetch("/api/admin/delivery-tiers");
    adminDeliveryTiers = await res.json();
    renderDeliveryTiers();
  } catch (err) {
    console.error("Failed to fetch delivery tiers", err);
  }
}

function renderDeliveryTiers() {
  const container = document.getElementById("delivery-tiers-container");
  if (!container) return;

  container.innerHTML = adminDeliveryTiers.map((t, idx) => `
    <div style="background: white; border: 1.5px solid #e2e8f0; border-radius: 12px; padding: 14px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
      <div>
        <strong style="color: #0f172a; font-size: 14px;">Order Range: ₹${t.min_cart} – ${t.max_cart >= 99999 ? 'Above' : '₹' + t.max_cart}</strong>
        <p style="font-size: 12px; color: #64748b; margin-top: 2px;">${t.label || (t.fee === 0 ? 'FREE Delivery' : 'Standard Delivery')}</p>
      </div>
      <div>
        <span style="font-size: 16px; font-weight: 800; color: ${t.fee === 0 ? '#0c831f' : '#b45309'}; background: ${t.fee === 0 ? '#dcfce7' : '#fef3c7'}; padding: 6px 12px; border-radius: 8px;">
          ${t.fee === 0 ? 'FREE (₹0)' : '₹' + t.fee + ' Fee'}
        </span>
      </div>
    </div>
  `).join("");

  if (adminDeliveryTiers.length >= 3) {
    const t1 = document.getElementById("tier1-fee");
    const t2 = document.getElementById("tier2-fee");
    const t3 = document.getElementById("tier-free-threshold");
    if (t1) t1.value = adminDeliveryTiers[0].fee;
    if (t2) t2.value = adminDeliveryTiers[1].fee;
    if (t3) t3.value = adminDeliveryTiers[2].min_cart;
  }
}

async function saveCustomTiers(e) {
  e.preventDefault();
  const tier1Fee = parseFloat(document.getElementById("tier1-fee").value || 15);
  const tier2Fee = parseFloat(document.getElementById("tier2-fee").value || 10);
  const freeThreshold = parseFloat(document.getElementById("tier-free-threshold").value || 200);

  const newTiers = [
    { min_cart: 0, max_cart: 99, fee: tier1Fee, label: `₹${tier1Fee} Delivery Fee (Cart < ₹100)` },
    { min_cart: 100, max_cart: freeThreshold - 1, fee: tier2Fee, label: `₹${tier2Fee} Delivery Fee` },
    { min_cart: freeThreshold, max_cart: 999999, fee: 0.0, label: `FREE Delivery (Orders above ₹${freeThreshold})` }
  ];

  try {
    const res = await fetch("/api/admin/delivery-tiers", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(newTiers)
    });
    if (res.ok) {
      await fetchDeliveryTiers();
      alert("Delivery fee tier pricing updated successfully!");
    }
  } catch (err) {
    alert("Failed to update delivery tiers: " + err.message);
  }
}

// Societies
async function fetchSocieties() {
  try {
    const res = await fetch("/api/admin/societies");
    adminSocieties = await res.json();
    
    const select = document.getElementById("order-society-filter");
    if (select) {
      select.innerHTML = `<option value="ALL">All Societies</option>` + 
        adminSocieties.map(s => `<option value="${s.name}">${s.name}</option>`).join("");
    }

    const socList = document.getElementById("admin-societies-list");
    if (socList) {
      socList.innerHTML = adminSocieties.map(s => `
        <div style="display: flex; justify-content: space-between; align-items: center; padding: 12px 14px; background: white; border: 1.5px solid #e2e8f0; border-radius: 12px; margin-bottom: 8px;">
          <div>
            <strong style="font-size: 14px; color: #0f172a;">📍 ${s.name}</strong>
            <span style="display: block; font-size: 11px; color: #0c831f; font-weight: 700; margin-top: 2px;">⚡ Instant Delivery</span>
          </div>
          ${adminSocieties.length > 1 ? `
            <button class="btn-micro" style="background: #fee2e2; color: #dc2626; cursor: pointer;" onclick="deleteSociety(${s.id})">
              🗑️ Remove
            </button>
          ` : `<span style="font-size: 11px; color: #64748b; font-weight: 600;">(Home Society)</span>`}
        </div>
      `).join("");
    }
  } catch (err) {
    console.error("Failed to fetch societies", err);
  }
}

// Running Promotional Banners Management
let pendingBannerDataUrl = "";

function previewBannerUrl() {
  const url = document.getElementById("new-banner-url")?.value.trim();
  const preview = document.getElementById("new-banner-preview");
  if (url && preview) {
    pendingBannerDataUrl = "";
    preview.src = url;
    preview.style.display = "block";
  }
}

async function handleBannerFileSelect(e) {
  const file = e.target.files?.[0];
  if (!file) return;
  try {
    pendingBannerDataUrl = await compressImageFileToDataUrl(file, 1200, 0.86);
    const preview = document.getElementById("new-banner-preview");
    if (preview) {
      preview.src = pendingBannerDataUrl;
      preview.style.display = "block";
    }
  } catch (err) {
    alert("Could not process banner image: " + err.message);
  }
}

async function fetchBanners() {
  try {
    const res = await fetch("/api/admin/banners");
    adminBanners = await res.json();
    renderBannersList();
  } catch (err) {
    console.error("Failed to fetch banners", err);
  }
}

function renderBannersList() {
  const container = document.getElementById("admin-banners-list");
  if (!container) return;

  if (!adminBanners || adminBanners.length === 0) {
    container.innerHTML = `<div style="text-align:center; padding: 24px; color: #64748b; border: 1px dashed #cbd5e1; border-radius: 12px;">No banners yet. Upload or add a banner above to display at the top of your storefront!</div>`;
    return;
  }

  container.innerHTML = adminBanners.map(b => {
    const active = b.is_active === 1;
    return `
      <div style="display: flex; gap: 14px; align-items: center; padding: 12px; background: white; border: 1.5px solid ${active ? '#bbf7d0' : '#e2e8f0'}; border-radius: 12px; margin-bottom: 10px; flex-wrap: wrap;">
        <img src="${b.image_url}" alt="${b.title}" style="width: 180px; height: 60px; object-fit: cover; border-radius: 8px; border: 1px solid #e2e8f0; flex-shrink: 0;">
        <div style="flex: 1; min-width: 180px;">
          <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 3px;">
            <strong style="font-size: 14px; color: #0f172a;">${b.title}</strong>
            <span style="font-size: 10px; font-weight: 800; padding: 2px 8px; border-radius: 10px; background: ${active ? '#dcfce7' : '#f1f5f9'}; color: ${active ? '#166534' : '#64748b'};">
              ${active ? 'ACTIVE ON STORE' : 'PAUSED'}
            </span>
          </div>
          ${b.link_url ? `<span style="font-size: 11px; color: #64748b;">Link: ${b.link_url}</span>` : `<span style="font-size: 11px; color: #94a3b8;">Displays in top carousel</span>`}
        </div>
        <div style="display: flex; gap: 6px;">
          <button class="btn-micro" style="background: ${active ? '#fef3c7' : '#dcfce7'}; color: ${active ? '#92400e' : '#166534'}; cursor: pointer;" onclick="toggleBanner(${b.id})">
            ${active ? '⏸ Pause' : '▶ Activate'}
          </button>
          <button class="btn-micro" style="background: #fee2e2; color: #dc2626; cursor: pointer;" onclick="deleteBanner(${b.id})">
            🗑️ Delete
          </button>
        </div>
      </div>
    `;
  }).join("");
}

async function submitNewBanner(e) {
  e.preventDefault();
  const urlInput = document.getElementById("new-banner-url")?.value.trim();
  const title = document.getElementById("new-banner-title")?.value.trim();
  const linkUrl = document.getElementById("new-banner-link")?.value.trim() || "#products-grid";
  const imageUrl = pendingBannerDataUrl || urlInput;

  if (!imageUrl) {
    alert("Please upload a banner image file or paste an image URL first.");
    return;
  }

  try {
    const res = await fetch("/api/admin/banners", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: title || "Store Offer",
        subtitle: "",
        image_url: imageUrl,
        link_url: linkUrl,
        is_active: 1
      })
    });
    const data = await res.json();
    if (res.ok) {
      pendingBannerDataUrl = "";
      document.getElementById("add-banner-form")?.reset();
      const preview = document.getElementById("new-banner-preview");
      if (preview) preview.style.display = "none";
      await fetchBanners();
      alert("Banner published to the top carousel!");
    } else {
      alert("Error saving banner: " + (data.detail || "Failed"));
    }
  } catch (err) {
    alert("Error: " + err.message);
  }
}

async function toggleBanner(id) {
  try {
    await fetch(`/api/admin/banners/${id}/toggle`, { method: "POST" });
    await fetchBanners();
  } catch (err) {
    alert("Failed to toggle banner");
  }
}

async function deleteBanner(id) {
  if (!confirm("Delete this promotional banner permanently?")) return;
  try {
    await fetch(`/api/admin/banners/${id}`, { method: "DELETE" });
    await fetchBanners();
  } catch (err) {
    alert("Failed to delete banner");
  }
}

async function addSocietySubmit(e) {
  e.preventDefault();
  const name = document.getElementById("new-soc-name").value.trim();
  const mins = parseInt(document.getElementById("new-soc-mins")?.value || "0", 10) || 0;
  if (!name) return;

  try {
    const res = await fetch(`/api/admin/societies?name=${encodeURIComponent(name)}&delivery_mins=${mins}`, { method: "POST" });
    if (res.ok) {
      document.getElementById("new-soc-name").value = "";
      await fetchSocieties();
      alert(`Society '${name}' added!`);
    } else {
      alert("Society already exists or invalid");
    }
  } catch (err) {
    alert("Error: " + err.message);
  }
}

async function deleteSociety(id) {
  if (!confirm("Are you sure you want to remove this society?")) return;
  try {
    await fetch(`/api/admin/societies/${id}`, { method: "DELETE" });
    await fetchSocieties();
  } catch (e) {
    alert("Failed to delete society");
  }
}

// Store Settings
async function fetchSettings() {
  try {
    const res = await fetch("/api/settings");
    const settings = await res.json();
    adminSettings = settings;

    const openToggle = document.getElementById("toggle-store-open");
    if (openToggle) {
      openToggle.checked = settings.store_open === "1";
      document.getElementById("store-open-label").innerText = settings.store_open === "1" ? "Store OPEN (Taking Orders)" : "Store CLOSED (Not Taking Orders)";
    }

    if (document.getElementById("setting-store-name")) {
      document.getElementById("setting-store-name").value = settings.store_name || "Guruji Superstore";
      document.getElementById("setting-store-phone").value = settings.store_phone || "+91-7835872248";
      document.getElementById("setting-store-whatsapp").value = settings.whatsapp_number || "917835872248";
      document.getElementById("setting-min-order").value = settings.min_order_value || "0";
    }
  } catch (err) {
    console.error("Failed to fetch settings", err);
  }
}

async function toggleStoreOpenState(e) {
  const isOpen = e.target.checked ? "1" : "0";
  try {
    await fetch("/api/admin/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ key: "store_open", value: isOpen })
    });
    document.getElementById("store-open-label").innerText = isOpen === "1" ? "Store OPEN (Taking Orders)" : "Store CLOSED (Not Taking Orders)";
  } catch (err) {
    alert("Failed to update store open state: " + err.message);
  }
}

async function saveGeneralSettings(e) {
  e.preventDefault();
  const storeName = document.getElementById("setting-store-name").value.trim();
  const storePhone = document.getElementById("setting-store-phone").value.trim();
  const whatsapp = document.getElementById("setting-store-whatsapp").value.trim();
  const minOrder = document.getElementById("setting-min-order").value.trim();

  try {
    await Promise.all([
      fetch("/api/admin/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: "store_name", value: storeName }) }),
      fetch("/api/admin/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: "store_phone", value: storePhone }) }),
      fetch("/api/admin/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: "whatsapp_number", value: whatsapp }) }),
      fetch("/api/admin/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: "min_order_value", value: minOrder }) })
    ]);
    alert("Settings saved successfully!");
  } catch (err) {
    alert("Failed to save settings: " + err.message);
  }
}

// Buckets
async function fetchBuckets() {
  try {
    const res = await fetch("/api/admin/buckets");
    const buckets = await res.json();
    const container = document.getElementById("bucket-presets-container");
    if (!container) return;

    container.innerHTML = Object.entries(buckets).map(([key, b]) => `
      <div style="background: white; border: 1.5px solid #e2e8f0; border-radius: 14px; padding: 16px; display: flex; flex-direction: column; justify-content: space-between;">
        <div>
          <h4 style="font-size: 15px; font-weight: 800; color: #0f172a; margin-bottom: 4px;">${b.title}</h4>
          <p style="font-size: 12px; color: #64748b; margin-bottom: 12px;">${b.description}</p>
          <div style="font-size: 11px; color: #475569; background: #f8fafc; padding: 8px; border-radius: 8px; margin-bottom: 14px;">
            ${b.items.map(i => `• ${i.name} (₹${i.price})`).slice(0, 4).join("<br>")}
            ${b.items.length > 4 ? `<br><em>+ ${b.items.length - 4} more items...</em>` : ''}
          </div>
        </div>
        <button class="btn-primary-action" style="padding: 10px; font-size: 13px;" onclick="loadPresetBucket('${key}')">
          ⚡ Add Bucket to Inventory (${b.items.length} Items)
        </button>
      </div>
    `).join("");
  } catch (err) {
    console.error("Failed to load buckets", err);
  }
}

async function loadPresetBucket(bucketKey) {
  if (!confirm(`Add this bucket of items to inventory?`)) return;
  try {
    const res = await fetch("/api/admin/buckets/load", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ bucket_key: bucketKey })
    });
    const data = await res.json();
    if (res.ok) {
      alert(data.message);
      await Promise.all([fetchProducts(), fetchCategories(), fetchStats()]);
    }
  } catch (err) {
    alert("Error: " + err.message);
  }
}

async function submitBulkText(e) {
  e.preventDefault();
  const rawText = document.getElementById("bulk-raw-text").value.trim();
  if (!rawText) return;

  try {
    const res = await fetch("/api/admin/buckets/load", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ raw_text: rawText })
    });
    const data = await res.json();
    if (res.ok) {
      alert(data.message);
      document.getElementById("bulk-raw-text").value = "";
      await fetchProducts();
      await fetchStats();
    }
  } catch (err) {
    alert("Error: " + err.message);
  }
}

// WebSocket Live Order Alerts & Sound Chime
function setupWebSocket() {
  if (adminWebSocket && (adminWebSocket.readyState === WebSocket.OPEN || adminWebSocket.readyState === WebSocket.CONNECTING)) {
    return;
  }

  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const wsUrl = `${protocol}//${window.location.host}/ws/orders`;

  try {
    adminWebSocket = new WebSocket(wsUrl);

    const handshakeTimeout = setTimeout(() => {
      if (adminWebSocket && adminWebSocket.readyState !== WebSocket.OPEN) {
        updateConnectionBadge();
      }
    }, 3500);

    adminWebSocket.onopen = () => {
      clearTimeout(handshakeTimeout);
      updateConnectionBadge();
      if (wsKeepAliveTimer) clearInterval(wsKeepAliveTimer);
      wsKeepAliveTimer = setInterval(() => {
        if (adminWebSocket && adminWebSocket.readyState === WebSocket.OPEN) {
          adminWebSocket.send("ping");
        }
      }, 25000);
    };

    adminWebSocket.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.event === "pong") return;
        if (msg.event === "new_order") {
          if (msg.order && !knownOrderIds.has(msg.order.id)) {
            knownOrderIds.add(msg.order.id);
            playOrderChime(msg.order);
            showNewOrderToast(msg.order);
            triggerBrowserOrderNotification(msg.order);
          }
          fetchOrders();
          fetchStats();
          fetchProducts();
        } else if (msg.event === "order_status_updated") {
          if (msg.order) {
            triggerBrowserOrderNotification(msg.order, `Order #${msg.order_id} -> ${String(msg.new_status || "").replace(/_/g, " ")}`);
          }
          fetchOrders();
          fetchStats();
        } else if (msg.event === "inventory_updated") {
          fetchProducts();
          fetchCategories();
          fetchStats();
          fetchGoogleSheetStatus();
        }
      } catch (e) {
        console.error("WS error", e);
      }
    };

    adminWebSocket.onerror = () => {
      clearTimeout(handshakeTimeout);
      updateConnectionBadge();
    };

    adminWebSocket.onclose = () => {
      clearTimeout(handshakeTimeout);
      if (wsKeepAliveTimer) {
        clearInterval(wsKeepAliveTimer);
        wsKeepAliveTimer = null;
      }
      adminWebSocket = null;
      updateConnectionBadge();
      setTimeout(setupWebSocket, 10000);
    };
  } catch (err) {
    console.warn("WebSocket not supported", err);
    updateConnectionBadge();
  }
}

function showNewOrderToast(order) {
  const toast = document.getElementById("admin-live-toast");
  const textEl = document.getElementById("admin-live-toast-text");
  if (!toast || !textEl) return;

  if (order) {
    textEl.innerText = `🔔 NEW ORDER #${order.id} — ${order.customer_name} (Flat ${order.flat_no}, ${order.tower}) • ₹${order.total_amount}`;
  } else {
    textEl.innerText = "🔔 New order received!";
  }
  toast.style.display = "flex";
}

function playOrderChime(order) {
  try {
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    if (AudioContext) {
      const ctx = new AudioContext();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();

      osc.type = "sine";
      osc.frequency.setValueAtTime(587.33, ctx.currentTime);
      osc.frequency.setValueAtTime(880, ctx.currentTime + 0.15);

      gain.gain.setValueAtTime(0.3, ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.8);

      osc.connect(gain);
      gain.connect(ctx.destination);

      osc.start();
      osc.stop(ctx.currentTime + 0.8);
    }
  } catch (e) {}

  try {
    if ('speechSynthesis' in window && order) {
      const utterance = new SpeechSynthesisUtterance(`New order! Flat ${order.flat_no}, ${order.tower}, ${order.society_name}.`);
      utterance.rate = 1.0;
      window.speechSynthesis.speak(utterance);
    }
  } catch (e) {}
}

// ======================================================
// Category Management (Add, Customize, Reorder, Hide, Delete)
// ======================================================
async function fetchCategories() {
  try {
    const res = await fetch("/api/admin/categories");
    if (!res.ok) return;
    adminCategories = await res.json();
    renderCategoryDropdowns();
    renderCategoriesAdmin();
  } catch (err) {
    console.error("Failed to fetch categories", err);
  }
}

function renderCategoryDropdowns() {
  const filterSelect = document.getElementById("inventory-cat-filter");
  const newSelect = document.getElementById("new-prod-cat");
  const editSelect = document.getElementById("edit-prod-cat");

  if (filterSelect) {
    const rawPrev = filterSelect.value || "ALL";
    const prev = rawPrev === "All" ? "ALL" : rawPrev;
    const opts = [`<option value="ALL">All Categories</option>`]
      .concat(adminCategories.map(c => `<option value="${escAdminHtml(c.name)}">${escAdminHtml(c.icon || "🛍️")} ${escAdminHtml(c.name)}${c.is_active === 0 ? " (Hidden)" : ""}</option>`));
    filterSelect.innerHTML = opts.join("");
    if (prev === "ALL" || adminCategories.some(c => c.name === prev)) {
      filterSelect.value = prev;
    } else {
      filterSelect.value = "ALL";
    }
  }

  [newSelect, editSelect].forEach(sel => {
    if (!sel) return;
    const prev = sel.value;
    const opts = adminCategories.map(c =>
      `<option value="${escAdminHtml(c.name)}">${escAdminHtml(c.icon || "🛍️")} ${escAdminHtml(c.name)}${c.is_active === 0 ? " (Hidden)" : ""}</option>`
    );
    if (prev && !adminCategories.some(c => c.name === prev)) {
      opts.push(`<option value="${escAdminHtml(prev)}">${escAdminHtml(prev)}</option>`);
    }
    if (opts.length === 0) {
      opts.push(`<option value="" disabled selected>-- Add a Category in 📂 Categories tab first --</option>`);
    }
    sel.innerHTML = opts.join("");
    if (prev) sel.value = prev;
  });
}

function pickCategoryEmoji(emoji) {
  const input = document.getElementById("new-cat-icon");
  if (input) input.value = emoji;
}

function renderCategoriesAdmin() {
  const container = document.getElementById("admin-categories-list");
  if (!container) return;

  if (!adminCategories.length) {
    container.innerHTML = `<div style="padding: 18px; background: #f8fafc; border-radius: 10px; color: #64748b; text-align: center;">No categories created yet. Add your first category on the left!</div>`;
    return;
  }

  container.innerHTML = adminCategories.map(cat => {
    const isVisible = cat.is_active !== 0;
    return `
      <div class="admin-category-row" data-cat-row-id="${cat.id}" style="border: 1.5px solid ${isVisible ? '#e2e8f0' : '#fecaca'}; background: ${isVisible ? '#ffffff' : '#fef2f2'}; border-radius: 12px; padding: 12px; margin-bottom: 10px;">
        <div style="display: grid; grid-template-columns: 62px 1fr 82px; gap: 8px; align-items: end; margin-bottom: 8px;">
          <div>
            <label style="display: block; font-size: 11px; color: #64748b; margin-bottom: 3px;">Icon</label>
            <input type="text" class="form-control cat-edit-icon" value="${escAdminHtml(cat.icon || '🛍️')}" maxlength="8" style="text-align: center; font-size: 18px; padding: 6px;">
          </div>
          <div>
            <label style="display: block; font-size: 11px; color: #64748b; margin-bottom: 3px;">Category Name</label>
            <input type="text" class="form-control cat-edit-name" value="${escAdminHtml(cat.name)}" style="font-weight: 700; padding: 8px 10px;">
          </div>
          <div>
            <label style="display: block; font-size: 11px; color: #64748b; margin-bottom: 3px;">Order</label>
            <input type="number" class="form-control cat-edit-order" value="${cat.sort_order ?? 100}" style="padding: 8px 10px;">
          </div>
        </div>
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
          <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 12px;">
            <span style="background: #eef4fc; color: #08254c; padding: 3px 8px; border-radius: 12px; font-weight: 700;">
              ${cat.active_count || 0} active / ${cat.total_count || 0} packs
            </span>
            <span style="background: ${isVisible ? '#ecfdf5' : '#fee2e2'}; color: ${isVisible ? '#166534' : '#991b1b'}; padding: 3px 8px; border-radius: 12px; font-weight: 700;">
              ${isVisible ? '👁️ Visible on Store' : '🙈 Hidden from Store'}
            </span>
          </div>
          <div style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap;">
            <button type="button" class="btn-sm" style="background: #08254c; color: white; border-color: #08254c;" onclick="saveCategoryRow(${cat.id}, this)">💾 Save</button>
            <button type="button" class="btn-sm" onclick="toggleCategoryVisibility(${cat.id})">${isVisible ? '🙈 Hide' : '👁️ Show'}</button>
            <button type="button" class="btn-sm" style="color: #dc2626; border-color: #fecaca;" onclick="deleteCategoryAdmin(${cat.id})">🗑️ Delete</button>
          </div>
        </div>
      </div>
    `;
  }).join("");
}

async function submitNewCategory(e) {
  e.preventDefault();
  const name = document.getElementById("new-cat-name").value.trim();
  const icon = (document.getElementById("new-cat-icon").value.trim() || "🛍️");
  const sortOrder = parseInt(document.getElementById("new-cat-order").value || "100", 10);
  if (!name) return;

  try {
    const res = await fetch("/api/admin/categories", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, icon, sort_order: isNaN(sortOrder) ? 100 : sortOrder, is_active: 1 })
    });
    const data = await res.json();
    if (!res.ok) {
      alert("Error: " + (data.detail || "Could not create category"));
      return;
    }
    document.getElementById("new-cat-name").value = "";
    document.getElementById("new-cat-order").value = "100";
    await fetchCategories();
    alert(`Category "${name}" added! You can now add items to it from Inventory.`);
  } catch (err) {
    alert("Failed to create category: " + err.message);
  }
}

async function saveCategoryRow(catId, btn) {
  const row = document.querySelector(`[data-cat-row-id="${catId}"]`);
  if (!row) return;
  const icon = row.querySelector(".cat-edit-icon").value.trim() || "🛍️";
  const name = row.querySelector(".cat-edit-name").value.trim();
  const sortOrder = parseInt(row.querySelector(".cat-edit-order").value || "100", 10);
  const existing = adminCategories.find(c => c.id === catId);
  if (!name) {
    alert("Category name cannot be empty.");
    return;
  }

  const origText = btn ? btn.innerText : "";
  if (btn) { btn.disabled = true; btn.innerText = "Saving..."; }
  try {
    const res = await fetch(`/api/admin/categories/${catId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name,
        icon,
        sort_order: isNaN(sortOrder) ? 100 : sortOrder,
        is_active: existing ? existing.is_active : 1
      })
    });
    const data = await res.json();
    if (!res.ok) {
      alert("Error: " + (data.detail || "Failed to update category"));
      if (btn) { btn.disabled = false; btn.innerText = origText; }
      return;
    }
    await Promise.all([fetchCategories(), fetchProducts()]);
  } catch (err) {
    alert("Error saving category: " + err.message);
    if (btn) { btn.disabled = false; btn.innerText = origText; }
  }
}

async function toggleCategoryVisibility(catId) {
  const cat = adminCategories.find(c => c.id === catId);
  if (!cat) return;
  const nextActive = cat.is_active === 0 ? 1 : 0;
  try {
    const res = await fetch(`/api/admin/categories/${catId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: cat.name,
        icon: cat.icon || "🛍️",
        sort_order: cat.sort_order ?? 100,
        is_active: nextActive
      })
    });
    if (res.ok) {
      await fetchCategories();
    } else {
      const data = await res.json();
      alert("Error: " + (data.detail || "Failed to toggle visibility"));
    }
  } catch (err) {
    alert("Error toggling category visibility: " + err.message);
  }
}

async function deleteCategoryAdmin(catId) {
  const cat = adminCategories.find(c => c.id === catId);
  if (!cat) return;

  let reassignTo = "General Items";
  if ((cat.total_count || 0) > 0) {
    const fallbackCat = adminCategories.find(c => c.id !== catId && c.is_active !== 0) || adminCategories.find(c => c.id !== catId);
    const defaultTarget = fallbackCat ? fallbackCat.name : "General Items";
    const typed = prompt(
      `"${cat.name}" currently has ${cat.total_count} product(s).\nEnter the category name to move those products to before deleting:`,
      defaultTarget
    );
    if (typed === null) return;
    reassignTo = typed.trim() || defaultTarget;
  } else {
    if (!confirm(`Delete empty category "${cat.name}"?`)) return;
  }

  try {
    const res = await fetch(`/api/admin/categories/${catId}?reassign_to=${encodeURIComponent(reassignTo)}`, {
      method: "DELETE"
    });
    const data = await res.json();
    if (res.ok) {
      await Promise.all([fetchCategories(), fetchProducts()]);
    } else {
      alert("Error: " + (data.detail || "Failed to delete category"));
    }
  } catch (err) {
    alert("Error deleting category: " + err.message);
  }
}

async function fetchGoogleSheetStatus() {
  try {
    const res = await fetch("/api/admin/google-sheet");
    if (!res.ok) return;
    const data = await res.json();
    const urlInput = document.getElementById("gsheet-url-input");
    const openLink = document.getElementById("gsheet-open-link");
    const badge = document.getElementById("gsheet-sync-status");
    if (urlInput && !urlInput.matches(":focus") && data.sheet_url) {
      urlInput.value = data.sheet_url;
    }
    if (openLink && data.sheet_url) openLink.href = data.sheet_url;
    if (badge) {
      if (data.last_status === "synced") {
        badge.innerText = `✅ Synced (${data.rows_synced} items • ${data.last_synced_at})`;
        badge.style.color = "#15803d";
      } else if (data.last_status === "error") {
        badge.innerText = `⚠️ ${data.last_error || "Sync error"}`;
        badge.style.color = "#dc2626";
      } else {
        badge.innerText = "⏳ Auto-Sync Ready";
        badge.style.color = "#08254c";
      }
    }
  } catch (err) {
    console.error("Failed to fetch Google Sheet status", err);
  }
}

async function syncGoogleSheetNow(btn) {
  const urlInput = document.getElementById("gsheet-url-input");
  const sheetUrl = urlInput ? urlInput.value.trim() : "";
  const orig = btn ? btn.innerText : "";
  if (btn) { btn.disabled = true; btn.innerText = "Syncing..."; }
  try {
    const res = await fetch("/api/admin/google-sheet/sync", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sheet_url: sheetUrl || null })
    });
    const data = await res.json();
    if (!res.ok) {
      alert("Google Sheet Sync Error: " + (data.detail || "Could not sync sheet"));
    } else {
      await Promise.all([fetchProducts(), fetchCategories(), fetchStats(), fetchGoogleSheetStatus()]);
    }
  } catch (err) {
    alert("Sync failed: " + err.message);
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = orig; }
  }
}

function onWaProviderChange() {
  const prov = document.getElementById("alert-wa-provider")?.value || "textmebot";
  const tmb = document.getElementById("wa-fields-textmebot");
  const ga = document.getElementById("wa-fields-greenapi");
  const cmb = document.getElementById("wa-fields-callmebot");
  if (tmb) tmb.style.display = prov === "textmebot" ? "block" : "none";
  if (ga) ga.style.display = prov === "greenapi" ? "block" : "none";
  if (cmb) cmb.style.display = prov === "callmebot" ? "block" : "none";
}

function _buildAlertPayload() {
  return {
    ntfy_topic: document.getElementById("alert-ntfy-topic")?.value.trim() || "",
    whatsapp_provider: document.getElementById("alert-wa-provider")?.value || "textmebot",
    callmebot_phone: document.getElementById("alert-wa-phone")?.value.trim() || "",
    callmebot_apikey: document.getElementById("alert-wa-apikey")?.value.trim() || "",
    textmebot_apikey: document.getElementById("alert-tmb-apikey")?.value.trim() || "",
    greenapi_instance_id: document.getElementById("alert-ga-instance")?.value.trim() || "",
    greenapi_token: document.getElementById("alert-ga-token")?.value.trim() || "",
    telegram_bot_token: document.getElementById("alert-tg-token")?.value.trim() || "",
    telegram_chat_id: document.getElementById("alert-tg-chat-id")?.value.trim() || ""
  };
}

async function fetchAlertSettings() {
  try {
    const res = await fetch("/api/admin/alert-settings");
    if (!res.ok) return;
    const cfg = await res.json();
    const topic = cfg.ntfy_topic || "";
    if (document.getElementById("alert-ntfy-topic")) document.getElementById("alert-ntfy-topic").value = topic;
    const ntfyLink = document.getElementById("ntfy-web-open");
    if (ntfyLink && topic) ntfyLink.href = `https://ntfy.sh/${encodeURIComponent(topic)}`;
    if (document.getElementById("alert-wa-provider")) document.getElementById("alert-wa-provider").value = cfg.whatsapp_provider || "textmebot";
    if (document.getElementById("alert-wa-phone")) document.getElementById("alert-wa-phone").value = cfg.callmebot_phone || "917835872248";
    if (document.getElementById("alert-wa-apikey")) document.getElementById("alert-wa-apikey").value = cfg.callmebot_apikey || "";
    if (document.getElementById("alert-tmb-apikey")) document.getElementById("alert-tmb-apikey").value = cfg.textmebot_apikey || "";
    if (document.getElementById("alert-ga-instance")) document.getElementById("alert-ga-instance").value = cfg.greenapi_instance_id || "";
    if (document.getElementById("alert-ga-token")) document.getElementById("alert-ga-token").value = cfg.greenapi_token || "";
    if (document.getElementById("alert-tg-token")) document.getElementById("alert-tg-token").value = cfg.telegram_bot_token || "";
    if (document.getElementById("alert-tg-chat-id")) document.getElementById("alert-tg-chat-id").value = cfg.telegram_chat_id || "";
    onWaProviderChange();
  } catch (err) {
    console.error("Failed to fetch alert settings", err);
  }
}

async function saveAlertSettings(e) {
  e.preventDefault();
  const payload = _buildAlertPayload();
  try {
    const res = await fetch("/api/admin/alert-settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      const ntfyLink = document.getElementById("ntfy-web-open");
      if (ntfyLink && payload.ntfy_topic) ntfyLink.href = `https://ntfy.sh/${encodeURIComponent(payload.ntfy_topic)}`;
      alert("Alert settings saved!");
    } else {
      alert("Failed to save alert settings");
    }
  } catch (err) {
    alert("Error saving alert settings: " + err.message);
  }
}

async function sendTestOrderAlert(btn) {
  const resultEl = document.getElementById("alert-test-result");
  const orig = btn ? btn.innerText : "";
  if (btn) { btn.disabled = true; btn.innerText = "Sending..."; }
  try {
    await fetch("/api/admin/alert-settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(_buildAlertPayload())
    });
    const res = await fetch("/api/admin/test-alerts", { method: "POST" });
    const data = await res.json();
    if (resultEl && data.results) {
      const r = data.results;
      const waRes = r.whatsapp || r.whatsapp_callmebot || {};
      resultEl.style.display = "block";
      resultEl.innerHTML = `
        <strong>Test Alert Results:</strong><br>
        • Mobile App (ntfy): <strong>${escAdminHtml(r.ntfy?.status || '')}</strong> — ${escAdminHtml(r.ntfy?.detail || '')}<br>
        • Telegram Bot: <strong>${escAdminHtml(r.telegram?.status || '')}</strong> — ${escAdminHtml(r.telegram?.detail || '')}<br>
        • WhatsApp Gateway: <strong>${escAdminHtml(waRes.status || '')}</strong> — ${escAdminHtml(waRes.detail || '')}
      `;
    }
  } catch (err) {
    alert("Failed to send test alert: " + err.message);
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = orig; }
  }
}

// Event Listeners setup
function setupEventListeners() {
  document.getElementById("pin-form")?.addEventListener("submit", verifyPin);
  document.getElementById("new-product-form")?.addEventListener("submit", submitNewProduct);
  document.getElementById("edit-product-form")?.addEventListener("submit", submitEditProduct);
  document.getElementById("new-prod-file")?.addEventListener("change", (e) => handleProductFileSelect("new", e));
  document.getElementById("edit-prod-file")?.addEventListener("change", (e) => handleProductFileSelect("edit", e));
  document.getElementById("manual-barcode-form")?.addEventListener("submit", lookupManualBarcode);
  document.getElementById("add-category-form")?.addEventListener("submit", submitNewCategory);
  document.getElementById("new-coupon-form")?.addEventListener("submit", submitNewCoupon);
  document.getElementById("tier-pricing-form")?.addEventListener("submit", saveCustomTiers);
  document.getElementById("bulk-text-form")?.addEventListener("submit", submitBulkText);
  document.getElementById("add-society-form")?.addEventListener("submit", addSocietySubmit);
  document.getElementById("add-banner-form")?.addEventListener("submit", submitNewBanner);
  document.getElementById("new-banner-file")?.addEventListener("change", handleBannerFileSelect);
  document.getElementById("general-settings-form")?.addEventListener("submit", saveGeneralSettings);
  document.getElementById("alert-settings-form")?.addEventListener("submit", saveAlertSettings);
  document.getElementById("toggle-store-open")?.addEventListener("change", toggleStoreOpenState);

  document.querySelectorAll(".order-filter-pill").forEach(pill => {
    pill.addEventListener("click", () => {
      document.querySelectorAll(".order-filter-pill").forEach(p => p.classList.remove("active"));
      pill.classList.add("active");
      currentStatusFilter = pill.dataset.status;
      renderOrders();
    });
  });

  document.getElementById("order-society-filter")?.addEventListener("change", (e) => {
    currentSocietyFilter = e.target.value;
    renderOrders();
  });

  document.getElementById("inventory-search")?.addEventListener("input", renderInventoryTable);
  document.getElementById("inventory-cat-filter")?.addEventListener("change", renderInventoryTable);
}

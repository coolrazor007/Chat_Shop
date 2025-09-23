/**
 * Demo Marketplace Frontend (vanilla JS)
 * Targets ChatShop API under /v1
 * - Configure API base in the header (default http://127.0.0.1:8000/v1)
 * - Supports welcome, login/logout, categories, products, user cart, checkout, and admin category CRUD
 */

const state = {
  apiBase: localStorage.getItem("apiBase") || null,
  sessionId: null,
  role: "guest", // "guest" | "user" | "admin"
};

// Elements
const els = {};
function $(id) { return document.getElementById(id); }

function cacheElements() {
  els.welcomeMessage = $("welcomeMessage");

  // Config
  els.apiBaseInput = $("apiBaseInput");
  els.saveApiBaseBtn = $("saveApiBaseBtn");
  els.apiBaseStatus = $("apiBaseStatus");

  // Auth
  els.usernameInput = $("usernameInput");
  els.passwordInput = $("passwordInput");
  els.loginBtn = $("loginBtn");
  els.logoutBtn = $("logoutBtn");
  els.roleLabel = $("roleLabel");
  els.sessionIdLabel = $("sessionIdLabel");

  // Catalog
  els.categoryList = $("categoryList");
  els.categoryFilter = $("categoryFilter");
  els.reloadProductsBtn = $("reloadProductsBtn");
  els.productList = $("productList");

  // Admin - categories
  els.newCategoryName = $("newCategoryName");
  els.addCategoryBtn = $("addCategoryBtn");

  // Cart
  els.cartContainer = $("cartContainer");
  els.paymentMethod = $("paymentMethod");
  els.checkoutBtn = $("checkoutBtn");

  // Messages
  els.messages = $("messages");
}

function setApiBase(base) {
  state.apiBase = base.replace(/\/+$/, ""); // trim trailing slashes
  localStorage.setItem("apiBase", state.apiBase);
  els.apiBaseInput.value = state.apiBase;
  els.apiBaseStatus.textContent = "Saved";
  setTimeout(() => (els.apiBaseStatus.textContent = ""), 1500);
}

/**
 * Parse dotenv-style text into a simple object.
 * Supports lines like KEY=value, ignores comments and blanks.
 */
function parseEnvText(text) {
  const out = {};
  text.split("\n").forEach((line) => {
    const l = line.trim();
    if (!l || l.startsWith("#")) return;
    const idx = l.indexOf("=");
    if (idx === -1) return;
    const key = l.slice(0, idx).trim();
    let val = l.slice(idx + 1).trim();
    // Strip surrounding quotes
    if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
      val = val.slice(1, -1);
    }
    out[key] = val;
  });
  return out;
}

// Currency formatting (USD)
const usdFormatter = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });
function formatUSD(value) {
  const n = Number(value || 0);
  return usdFormatter.format(n);
}

/**
 * Load API_BASE from a local .env file in the frontend directory (if present).
 * Precedence:
 *  - If apiBase already in localStorage, keep it.
 *  - Else, use .env: API_BASE=...
 *  - Else, fall back to http://127.0.0.1:8000/v1
 */
async function loadEnvConfig() {
  if (state.apiBase) return; // user previously saved a value
  try {
    const resp = await fetch("./.env", { cache: "no-store" });
    if (resp.ok) {
      const text = await resp.text();
      const cfg = parseEnvText(text);
      if (cfg.API_BASE) {
        setApiBase(cfg.API_BASE.trim());
        showMessage("info", "Loaded API base from frontend .env");
        return;
      }
    }
  } catch (e) {
    // ignore, will use fallback
  }
  // Final fallback
  if (!state.apiBase) {
    setApiBase("http://127.0.0.1:8000/v1");
  }
}

function authHeaders() {
  const headers = { "Accept": "application/json" };
  // Only set content-type if we send a body
  if (state._sendingJson) headers["Content-Type"] = "application/json";
  if (state.sessionId) headers["X-Session-Id"] = state.sessionId;
  return headers;
}

async function apiFetch(path, opts = {}) {
  const url = `${state.apiBase}${path}`;
  const options = { method: "GET", ...opts };
  // Track if body is JSON to set header
  state._sendingJson = options.body != null;
  options.headers = { ...authHeaders(), ...(options.headers || {}) };

  let resp;
  try {
    resp = await fetch(url, options);
  } catch (e) {
    showMessage("error", `Network error: ${e.message || e}`);
    throw e;
  } finally {
    state._sendingJson = false;
  }

  let data = null;
  const text = await resp.text();
  try { data = text ? JSON.parse(text) : null; } catch { data = text; }

  if (!resp.ok) {
    const detail = data?.detail || data?.message || resp.statusText || "Request failed";
    showMessage("error", `${options.method} ${path} -> ${resp.status} ${detail}`);
    throw new Error(detail);
  }
  return data;
}

function showMessage(kind, msg) {
  const div = document.createElement("div");
  div.className = `msg ${kind}`;
  const time = new Date().toLocaleTimeString();
  div.textContent = `[${time}] ${msg}`;
  els.messages.prepend(div);
  // Keep last 100 messages
  while (els.messages.children.length > 100) els.messages.removeChild(els.messages.lastChild);
}

function updateAuthUI() {
  els.roleLabel.textContent = state.role || "guest";
  els.sessionIdLabel.textContent = state.sessionId || "—";

  // Buttons enable/disable
  els.logoutBtn.disabled = !state.sessionId;

  // Role-based visibility
  document.querySelectorAll(".admin-only").forEach((el) => {
    el.style.display = state.role === "admin" ? "" : "none";
  });
  // User-only: cart section and add-to-cart buttons (handled during render too)
  const cartSection = document.getElementById("cartSection");
  if (cartSection) cartSection.style.display = state.role === "user" ? "" : "none";

  // Admin control availability
  els.addCategoryBtn.disabled = state.role !== "admin" || !state.sessionId;

  // Checkout button availability
  els.checkoutBtn.disabled = state.role !== "user" || !state.sessionId;
}

async function loadWelcome() {
  try {
    const data = await apiFetch("/welcome");
    els.welcomeMessage.textContent = data?.message || "Welcome to the Demo Marketplace";
  } catch {
    els.welcomeMessage.textContent = "Welcome to the Demo Marketplace";
  }
}

async function loadCategories() {
  const cats = await apiFetch("/catalog/categories");
  renderCategories(cats);
  populateCategoryFilter(cats);
}

function renderCategories(categories) {
  els.categoryList.innerHTML = "";
  categories.forEach((c) => {
    const li = document.createElement("li");
    li.className = "category-item";
    const label = document.createElement("span");
    label.textContent = `${c.name} (${c.id})`;
    li.appendChild(label);

    if (state.role === "admin") {
      // Edit button
      const editBtn = document.createElement("button");
      editBtn.textContent = "Edit";
      editBtn.className = "small";

      // Delete button
      const delBtn = document.createElement("button");
      delBtn.textContent = "Delete";
      delBtn.className = "danger small";

      editBtn.addEventListener("click", () => {
        // Inline editor
        const editor = document.createElement("span");
        editor.className = "row";
        const input = document.createElement("input");
        input.type = "text";
        input.value = c.name;
        input.placeholder = "New name";
        const saveBtn = document.createElement("button");
        saveBtn.className = "small";
        saveBtn.textContent = "Save";
        const cancelBtn = document.createElement("button");
        cancelBtn.className = "small";
        cancelBtn.textContent = "Cancel";

        // Toggle visibility
        label.style.display = "none";
        editBtn.style.display = "none";
        delBtn.style.display = "none";

        editor.appendChild(input);
        editor.appendChild(saveBtn);
        editor.appendChild(cancelBtn);
        li.appendChild(editor);

        cancelBtn.addEventListener("click", () => {
          editor.remove();
          label.style.display = "";
          editBtn.style.display = "";
          delBtn.style.display = "";
        });

        saveBtn.addEventListener("click", async () => {
          const newName = input.value.trim();
          if (!newName) {
            showMessage("error", "Category name required");
            return;
          }
          try {
            const updated = await apiFetch(`/admin/categories/${encodeURIComponent(c.id)}`, {
              method: "PATCH",
              body: JSON.stringify({ name: newName }),
            });
            showMessage("success", `Renamed category ${c.id} -> ${updated.name}`);
            await loadCategories();
          } catch (e) {
            // error already reported
          }
        });
      });

      delBtn.addEventListener("click", async () => {
        try {
          await apiFetch(`/admin/categories/${encodeURIComponent(c.id)}`, { method: "DELETE" });
          showMessage("success", `Deleted category ${c.id}`);
          await loadCategories();
          await loadProducts(); // refresh products since cascade delete may remove products
        } catch (e) {
          // error already reported
        }
      });

      li.appendChild(editBtn);
      li.appendChild(delBtn);
    }
    els.categoryList.appendChild(li);
  });
}

function populateCategoryFilter(categories) {
  // preserve current selection
  const current = els.categoryFilter.value;
  els.categoryFilter.innerHTML = "";
  const all = document.createElement("option");
  all.value = "";
  all.textContent = "All";
  els.categoryFilter.appendChild(all);
  categories.forEach((c) => {
    const opt = document.createElement("option");
    opt.value = c.id;
    opt.textContent = c.name;
    els.categoryFilter.appendChild(opt);
  });
  // restore if still exists
  const exists = Array.from(els.categoryFilter.options).some((o) => o.value === current);
  els.categoryFilter.value = exists ? current : "";
}

async function loadProducts() {
  const cid = els.categoryFilter.value;
  const q = cid ? `?category_id=${encodeURIComponent(cid)}` : "";
  const prods = await apiFetch(`/catalog/products${q}`);
  renderProducts(prods);
}

function renderProducts(products) {
  els.productList.innerHTML = "";
  if (!products.length) {
    els.productList.textContent = "No products found.";
    return;
  }
  products.forEach((p) => {
    const card = document.createElement("div");
    card.className = "card product";
    const title = document.createElement("h4");
    title.textContent = p.name;
    const price = document.createElement("div");
    price.className = "price";
    price.textContent = formatUSD(p.price);
    const meta = document.createElement("div");
    meta.className = "muted small";
    meta.textContent = `#${p.id} • category: ${p.category_id}`;
    card.appendChild(title);
    card.appendChild(price);
    card.appendChild(meta);

    // User-only: add-to-cart controls
    const controls = document.createElement("div");
    controls.className = "row";
    const qty = document.createElement("input");
    qty.type = "number";
    qty.min = "1";
    qty.value = "1";
    qty.className = "qty";
    const btn = document.createElement("button");
    btn.textContent = "Add to Cart";
    btn.addEventListener("click", async () => {
      const n = parseInt(qty.value, 10) || 1;
      try {
        await apiFetch("/cart/items", {
          method: "POST",
          body: JSON.stringify({ product_id: p.id, quantity: n }),
        });
        showMessage("success", `Added ${n} x ${p.name} to cart`);
        await loadCart();
      } catch (e) {
        // error already shown
      }
    });

    if (state.role !== "user") {
      btn.disabled = true;
      btn.title = "Login as user to add to cart";
    }

    controls.appendChild(qty);
    controls.appendChild(btn);
    card.appendChild(controls);

    els.productList.appendChild(card);
  });
}

async function loadCart() {
  if (state.role !== "user" || !state.sessionId) {
    els.cartContainer.innerHTML = "<p class='muted'>Login as a user to view and manage your cart.</p>";
    return;
  }
  try {
    const cart = await apiFetch("/cart");
    renderCart(cart);
  } catch (e) {
    // For 401/403, show muted state
    els.cartContainer.innerHTML = "<p class='muted'>Cart unavailable.</p>";
  }
}

function renderCart(cart) {
  const container = document.createElement("div");
  container.className = "cart";
  if (!cart.items || !cart.items.length) {
    container.innerHTML = "<p>No items in cart.</p>";
  } else {
    const list = document.createElement("div");
    list.className = "cart-items";
    cart.items.forEach((it) => {
      const row = document.createElement("div");
      row.className = "cart-row";
      const left = document.createElement("div");
      left.textContent = `${it.name} (x${it.quantity})`;
      const mid = document.createElement("div");
      mid.className = "muted";
      mid.textContent = `${formatUSD(it.unit_price)} • Subtotal: ${formatUSD(it.subtotal)}`;
      const right = document.createElement("div");
      const rm = document.createElement("button");
      rm.className = "danger small";
      rm.textContent = "Remove";
      rm.addEventListener("click", async () => {
        try {
          await apiFetch(`/cart/items/${encodeURIComponent(it.product_id)}`, { method: "DELETE" });
          showMessage("success", `Removed ${it.name} from cart`);
          await loadCart();
        } catch (e) { /* shown */ }
      });
      right.appendChild(rm);

      row.appendChild(left);
      row.appendChild(mid);
      row.appendChild(right);
      list.appendChild(row);
    });
    container.appendChild(list);
  }
  const total = document.createElement("div");
  total.className = "cart-total";
  total.textContent = `Total: ${formatUSD(cart.total || 0)}`;
  container.appendChild(total);

  els.cartContainer.innerHTML = "";
  els.cartContainer.appendChild(container);
}

// Event handlers
async function handleLogin() {
  const username = els.usernameInput.value.trim();
  const password = els.passwordInput.value;
  if (!username || !password) {
    showMessage("error", "Enter username and password");
    return;
  }
  try {
    const data = await apiFetch("/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    state.sessionId = data.session_id;
    state.role = data.role || "guest";
    updateAuthUI();
    showMessage("success", `Logged in as ${data.username} (${state.role})`);
    // Reload role-dependent UI so admin controls appear
    await loadCategories();
    await loadProducts();
    await loadCart();
  } catch (e) {
    // error already shown
  }
}

async function handleLogout() {
  if (!state.sessionId) return;
  try {
    await apiFetch("/logout", { method: "POST" });
    showMessage("success", "Logged out");
  } catch (e) {
    // ignore errors on logout
  } finally {
    state.sessionId = null;
    state.role = "guest";
    updateAuthUI();
    // Reload role-dependent UI so admin controls are removed
    await loadCategories();
    await loadProducts();
    await loadCart();
  }
}

async function handleAddCategory() {
  const name = els.newCategoryName.value.trim();
  if (!name) {
    showMessage("error", "Category name required");
    return;
  }
  try {
    const created = await apiFetch("/admin/categories", {
      method: "POST",
      body: JSON.stringify({ name }),
    });
    showMessage("success", `Category created: ${created.name} (${created.id})`);
    els.newCategoryName.value = "";
    await loadCategories();
  } catch (e) {
    // error already shown
  }
}

async function handleCheckout() {
  if (state.role !== "user" || !state.sessionId) return;
  const method = els.paymentMethod.value;
  try {
    const res = await apiFetch("/checkout", {
      method: "POST",
      body: JSON.stringify({ payment_method: method }),
    });
    const total = typeof res?.total === "number" ? res.total : null;
    const methodLabel = method.replace(/_/g, " ");
    const msg = total != null
      ? `Checkout complete via ${methodLabel}. Total: ${formatUSD(total)}`
      : "Checkout complete";
    showMessage("success", msg);
    await loadCart(); // cart clears on successful checkout
  } catch (e) {
    // shown already
  }
}

function bindEvents() {
  els.saveApiBaseBtn.addEventListener("click", async () => {
    setApiBase(els.apiBaseInput.value);
    await loadWelcome();
    await loadCategories();
    await loadProducts();
    await loadCart();
  });

  els.loginBtn.addEventListener("click", handleLogin);
  els.logoutBtn.addEventListener("click", handleLogout);
  els.addCategoryBtn.addEventListener("click", handleAddCategory);

  els.reloadProductsBtn.addEventListener("click", loadProducts);
  els.categoryFilter.addEventListener("change", loadProducts);

  els.checkoutBtn.addEventListener("click", handleCheckout);
}

async function init() {
  cacheElements();
  await loadEnvConfig();
  els.apiBaseInput.value = state.apiBase;
  updateAuthUI();
  bindEvents();

  await loadWelcome();
  await loadCategories();
  await loadProducts();
  await loadCart();

  // Helpful starting message
  showMessage("info", "Tip: default demo users are user/userpass (user) and admin/adminpass (admin).");
  showMessage("info", `Using API Base: ${state.apiBase}`);
}

// Run
document.addEventListener("DOMContentLoaded", () => {
  init().catch((e) => console.error(e));
});
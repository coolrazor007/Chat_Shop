# Demo Marketplace Frontend

A minimal, static frontend that showcases the backend features implemented in the Chat Shop API:
- Welcome screen
- Demo user and admin login
- Public catalog browsing (categories and products)
- User cart (add/remove items)
- Demo checkout with multiple payment options
- Admin-only category management (add/delete)

This frontend calls the FastAPI backend endpoints mounted under `/v1` created by [create_app()](packages/chatshop_api/src/chatshop/api/app.py:13).

Note: The current backend implements admin category management (add/delete). Product admin CRUD is not implemented in the backend; this frontend focuses on showcasing the existing features.


## Prerequisites

- Python 3.8+ (for a simple static file server) or Node.js (for an alternative static server)
- Backend running locally at `http://127.0.0.1:8000`


## Start the Backend

From repo root, start the API (see also the root README):
```bash
uvicorn chatshop.api.main:app --reload --host 127.0.0.1 --port 8000
```

The backend mounts v1 routes at `/v1`, including:
- [welcome](packages/chatshop_api/src/chatshop/api/routers/v1/health.py:17) → GET `/v1/welcome`
- Catalog:
  - [list_categories](packages/chatshop_api/src/chatshop/api/routers/v1/shop.py:91) → GET `/v1/catalog/categories`
  - [list_products](packages/chatshop_api/src/chatshop/api/routers/v1/shop.py:96) → GET `/v1/catalog/products?category_id=...`
- Auth:
  - [login](packages/chatshop_api/src/chatshop/api/routers/v1/shop.py:68) → POST `/v1/login`
  - [logout](packages/chatshop_api/src/chatshop/api/routers/v1/shop.py:81) → POST `/v1/logout`
- User cart:
  - [get_cart](packages/chatshop_api/src/chatshop/api/routers/v1/shop.py:103) → GET `/v1/cart`
  - [add_cart_item](packages/chatshop_api/src/chatshop/api/routers/v1/shop.py:126) → POST `/v1/cart/items`
  - [remove_cart_item](packages/chatshop_api/src/chatshop/api/routers/v1/shop.py:143) → DELETE `/v1/cart/items/{product_id}`
  - [checkout](packages/chatshop_api/src/chatshop/api/routers/v1/shop.py:160) → POST `/v1/checkout`
- Admin (categories):
  - [add_category](packages/chatshop_api/src/chatshop/api/routers/v1/shop.py:196) → POST `/v1/admin/categories`
  - [delete_category](packages/chatshop_api/src/chatshop/api/routers/v1/shop.py:210) → DELETE `/v1/admin/categories/{category_id}`

CORS is enabled via [install_middleware()](packages/chatshop_api/src/chatshop/api/middleware.py:6). Ensure your frontend origin is allowed in `.env` (CORS_ORIGINS).


## Start the Frontend

Serve the static files from the `frontend/` directory at port 3000 (matches default CORS origins in `.env`).

Option A: Python
```bash
cd frontend
python3 -m http.server 3000
# Open http://127.0.0.1:3000
```

Option B: Node (serve)
```bash
npm i -g serve
cd frontend
serve -l 3000
# Open http://127.0.0.1:3000
```

In the page header, set the API Base URL to `http://127.0.0.1:8000/v1` and click Save.


## Using the App

- Welcome
  - The top heading shows the message from `/v1/welcome`.

- Login
  - Demo users:
    - User: `user` / `userpass`
    - Admin: `admin` / `adminpass`
  - After logging in, your role and session id are shown. Logout is available.

- Catalog
  - Browse categories and products. Filter products by category.

- User cart (user role only)
  - Add products to the cart with quantity.
  - View cart contents, remove items.
  - Checkout using UPI, Debit Card, Net Banking, or PayPal. On success, you will see a demo confirmation message and the cart is cleared.

- Admin (admin role only)
  - Add a new category by name (id is auto-slugged).
  - Delete an existing category (products in that category are removed; carts are purged of removed products).

Role enforcement is handled server-side by [require_user_session](packages/chatshop_api/src/chatshop/api/dependencies.py:32) and [require_admin_session](packages/chatshop_api/src/chatshop/api/dependencies.py:40). The frontend also hides irrelevant controls per role.


## Files

- Frontend entry: [index.html](frontend/index.html)
- Frontend script: [app.js](frontend/app.js)
- Styles: [styles.css](frontend/styles.css)


## Configuration and CORS

The backend reads allowed CORS origins from `.env` via `CORS_ORIGINS` (comma-separated). Defaults include:
```
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

If you serve the frontend on a different port (e.g., Live Server at 5500), add it:
```
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,http://127.0.0.1:5500
```
Restart the backend for changes to take effect.

If you open the frontend as `file://.../index.html`, the browser’s Origin will be `null` and CORS will likely block requests. Prefer serving via HTTP at an allowed origin (e.g., port 3000).


## Optional: Same-origin Dev (avoid CORS)

If you prefer to serve the frontend from the FastAPI app (so the origin is the same as the API), you can mount a static route:

```python
# Example snippet (do not commit unless you want this wiring in your app)
from fastapi.staticfiles import StaticFiles
from chatshop.api.app import create_app

app = create_app()
app.mount("/frontend", StaticFiles(directory="frontend", html=True), name="frontend")
# Navigate to http://127.0.0.1:8000/frontend
```

Alternatively, you can mount inside [create_app()](packages/chatshop_api/src/chatshop/api/app.py:13) before returning the app.

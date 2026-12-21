import os
import re
import json
import asyncio
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import database as db
import seed_data
import sheet_sync
import order_alerts

# Ensure DB is initialized
db.init_db()
seed_data.seed()

app = FastAPI(title="Guruji Superstore - Instant Delivery")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_cache_control_headers(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path in ["/", "/admin", "/track", "/sw.js", "/manifest.webmanifest", "/admin-manifest.webmanifest"] or path.endswith((".js", ".css", ".html")):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(os.path.join(STATIC_DIR, "css"), exist_ok=True)
os.makedirs(os.path.join(STATIC_DIR, "js"), exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# WebSocket Connection Manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in list(self.active_connections):
            try:
                await connection.send_text(json.dumps(message))
            except Exception:
                self.disconnect(connection)

manager = ConnectionManager()

# Pydantic Request Models
class OrderItemModel(BaseModel):
    product_id: Optional[int] = None
    product_name: str
    unit: Optional[str] = "1 unit"
    price: float
    quantity: int = Field(gt=0)

class CreateOrderRequest(BaseModel):
    customer_name: str
    phone_number: str
    society_name: str
    tower: str
    flat_no: str
    items: List[OrderItemModel]
    payment_method: Optional[str] = "COD"
    notes: Optional[str] = ""
    coupon_code: Optional[str] = ""

class CouponValidateRequest(BaseModel):
    code: str
    cart_total: float

class CouponCreateModel(BaseModel):
    code: str
    title: str
    description: Optional[str] = ""
    discount_type: str = "FLAT" # FLAT or PERCENT
    discount_val: float
    min_order_amount: Optional[float] = 0.0
    max_discount: Optional[float] = 0.0
    terms: Optional[str] = ""
    is_active: Optional[int] = 1
    expiry_date: Optional[str] = ""

class DeliveryTierModel(BaseModel):
    min_cart: float
    max_cart: float
    fee: float
    label: Optional[str] = ""

class ProductCreateModel(BaseModel):
    name: str
    category: str
    unit: str
    price: float
    mrp: float
    image_url: Optional[str] = ""
    is_available: Optional[int] = 1
    stock_quantity: Optional[int] = 50
    featured: Optional[int] = 0
    barcode: Optional[str] = ""

class ProductUpdateModel(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    unit: Optional[str] = None
    price: Optional[float] = None
    mrp: Optional[float] = None
    image_url: Optional[str] = None
    is_available: Optional[int] = None
    stock_quantity: Optional[int] = None
    featured: Optional[int] = None
    barcode: Optional[str] = None

class StatusUpdateRequest(BaseModel):
    status: str

class PinVerifyRequest(BaseModel):
    pin: str

class SettingUpdateRequest(BaseModel):
    key: str
    value: str

class BulkAddRequest(BaseModel):
    bucket_key: Optional[str] = None
    raw_text: Optional[str] = None

class BannerCreateModel(BaseModel):
    title: str
    subtitle: Optional[str] = ""
    image_url: str
    badge_text: Optional[str] = ""
    link_url: Optional[str] = ""
    sort_order: Optional[int] = 0
    is_active: Optional[int] = 1

class CategoryCreateModel(BaseModel):
    name: str
    icon: Optional[str] = "🛍️"
    sort_order: Optional[int] = None
    is_active: Optional[int] = 1

class CategoryUpdateModel(BaseModel):
    name: Optional[str] = None
    icon: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[int] = None

class GoogleSheetSyncRequest(BaseModel):
    sheet_url: Optional[str] = None

class AlertSettingsRequest(BaseModel):
    ntfy_topic: Optional[str] = ""
    whatsapp_provider: Optional[str] = "textmebot"
    callmebot_phone: Optional[str] = ""
    callmebot_apikey: Optional[str] = ""
    textmebot_apikey: Optional[str] = ""
    greenapi_instance_id: Optional[str] = ""
    greenapi_token: Optional[str] = ""
    telegram_bot_token: Optional[str] = ""
    telegram_chat_id: Optional[str] = ""

# HTML Page Routes
@app.get("/", response_class=HTMLResponse)
async def serve_storefront():
    index_path = os.path.join(TEMPLATES_DIR, "index.html")
    with open(index_path, "r", encoding="utf-8") as f:
        return f.read()

@app.get("/admin", response_class=HTMLResponse)
async def serve_admin():
    admin_path = os.path.join(TEMPLATES_DIR, "admin.html")
    with open(admin_path, "r", encoding="utf-8") as f:
        return f.read()

@app.get("/track", response_class=HTMLResponse)
async def serve_track():
    track_path = os.path.join(TEMPLATES_DIR, "track.html")
    with open(track_path, "r", encoding="utf-8") as f:
        return f.read()

@app.get("/manifest.webmanifest")
async def serve_manifest():
    return FileResponse(
        os.path.join(STATIC_DIR, "manifest.webmanifest"),
        media_type="application/manifest+json"
    )

@app.get("/admin-manifest.webmanifest")
async def serve_admin_manifest():
    return FileResponse(
        os.path.join(STATIC_DIR, "admin-manifest.webmanifest"),
        media_type="application/manifest+json"
    )

@app.get("/sw.js")
async def serve_service_worker():
    return FileResponse(
        os.path.join(STATIC_DIR, "sw.js"),
        media_type="application/javascript",
        headers={"Service-Worker-Allowed": "/"}
    )

@app.get("/favicon.ico")
async def serve_favicon():
    return FileResponse(os.path.join(STATIC_DIR, "images", "favicon.png"), media_type="image/png")

# Public APIs
@app.get("/health")
async def health_check():
    return {"status": "ok", "store": "Guruji Superstore"}

@app.get("/api/settings")
async def get_settings():
    settings = db.get_settings()
    for private_key in ("admin_pin", "ntfy_topic", "callmebot_apikey", "callmebot_phone", "telegram_bot_token", "telegram_chat_id"):
        settings.pop(private_key, None)
    return settings

@app.get("/api/societies")
async def get_societies():
    return db.get_societies(active_only=True)

@app.get("/api/banners")
async def get_public_banners():
    return db.get_banners(active_only=True)

@app.get("/api/categories")
async def get_categories():
    if sheet_sync._last_csv_hash == "":
        res = await asyncio.to_thread(sheet_sync.maybe_sync_if_stale, 15)
        if res and res.get("changed"):
            await manager.broadcast({"event": "inventory_updated", "sync": res})
    else:
        asyncio.create_task(_background_stale_sheet_sync())
    rows = db.get_categories(active_only=True)
    return [
        {
            "id": r["id"],
            "category": r["name"],
            "icon": r["icon"] or "🛍️",
            "sort_order": r["sort_order"],
            "count": r["count"]
        }
        for r in rows
    ]

@app.get("/api/products")
async def list_products(
    category: Optional[str] = None, 
    search: Optional[str] = None,
    available_only: bool = False
):
    if sheet_sync._last_csv_hash == "":
        res = await asyncio.to_thread(sheet_sync.maybe_sync_if_stale, 15)
        if res and res.get("changed"):
            await manager.broadcast({"event": "inventory_updated", "sync": res})
    else:
        asyncio.create_task(_background_stale_sheet_sync())
    return db.get_all_products(category=category, search=search, available_only=available_only)

@app.get("/api/products/{product_id}")
async def get_product_detail(product_id: int):
    prod = db.get_product(product_id)
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    return prod

@app.get("/api/coupons")
async def list_active_coupons():
    return db.get_all_coupons(active_only=True)

@app.post("/api/coupons/validate")
async def validate_coupon_code(payload: CouponValidateRequest):
    return db.validate_coupon(payload.code, payload.cart_total)

@app.get("/api/delivery-fee")
async def get_delivery_fee(cart_total: float = Query(0.0)):
    return db.calculate_delivery_fee(cart_total)

@app.post("/api/orders")
async def place_order(order_req: CreateOrderRequest):
    if not order_req.customer_name.strip():
        raise HTTPException(status_code=400, detail="Customer name is required")
    phone_digits = re.sub(r"\D", "", order_req.phone_number or "")
    if len(phone_digits) < 10:
        raise HTTPException(status_code=400, detail="A valid 10-digit mobile number is required")
    if not order_req.society_name.strip():
        raise HTTPException(status_code=400, detail="Society name is required")
    if not order_req.tower.strip():
        raise HTTPException(status_code=400, detail="Tower / Block is required")
    if not order_req.flat_no.strip():
        raise HTTPException(status_code=400, detail="Flat No. is required")
    if not order_req.items:
        raise HTTPException(status_code=400, detail="Cart cannot be empty")

    settings = db.get_settings()
    if settings.get("store_open", "1") != "1":
        raise HTTPException(status_code=400, detail="Store is currently closed and not accepting new orders")

    items_data = [item.dict() for item in order_req.items]
    try:
        order_id = db.create_order(
            customer_name=order_req.customer_name,
            phone_number=phone_digits[-10:],
            society_name=order_req.society_name,
            tower=order_req.tower,
            flat_no=order_req.flat_no,
            items=items_data,
            payment_method=order_req.payment_method or "COD",
            notes=order_req.notes or "",
            coupon_code=order_req.coupon_code or ""
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    full_order = db.get_order(order_id)
    
    # Broadcast to admin dispatch feed and fire mobile/WhatsApp alerts in background!
    await manager.broadcast({
        "event": "new_order",
        "order": full_order
    })
    asyncio.create_task(asyncio.to_thread(order_alerts.notify_order_placed, full_order))

    return {
        "success": True,
        "order_id": order_id,
        "order": full_order,
        "message": f"Order {order_id} placed successfully! Fast delivery to Flat {order_req.flat_no}, {order_req.tower}, {order_req.society_name}."
    }

@app.get("/api/orders/{order_id}")
async def get_order_tracking(order_id: str):
    order = db.get_order(order_id.strip().upper())
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/api/orders/by-phone/{phone_number}")
async def get_orders_by_phone(phone_number: str):
    clean_phone = re.sub(r"\D", "", phone_number or "")
    if len(clean_phone) < 10:
        return []
    conn = db.get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM orders 
        WHERE REPLACE(REPLACE(REPLACE(phone_number, ' ', ''), '-', ''), '+', '') LIKE ? 
        ORDER BY created_at DESC LIMIT 10
    """, (f"%{clean_phone[-10:]}%",))
    rows = cursor.fetchall()
    orders = [dict(r) for r in rows]
    for o in orders:
        cursor.execute("SELECT * FROM order_items WHERE order_id = ?", (o['id'],))
        o['items'] = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return orders

# Admin APIs
@app.post("/api/admin/verify-pin")
async def verify_admin_pin(payload: PinVerifyRequest):
    settings = db.get_settings()
    stored_pin = settings.get("admin_pin", "2607")
    if payload.pin.strip() == stored_pin:
        return {"success": True, "token": "admin-session-ok"}
    raise HTTPException(status_code=401, detail="Invalid Admin PIN")

@app.get("/api/admin/stats")
async def get_admin_stats():
    return db.get_store_stats()

@app.get("/api/admin/orders")
async def list_admin_orders(status: Optional[str] = "ALL", limit: int = 100):
    return db.get_all_orders(status=status, limit=limit)

@app.post("/api/admin/orders/{order_id}/status")
async def set_order_status(order_id: str, payload: StatusUpdateRequest):
    valid_statuses = ["RECEIVED", "PACKING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"]
    if payload.status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Invalid order status")
    
    ok = db.update_order_status(order_id, payload.status)
    if not ok:
        raise HTTPException(status_code=404, detail="Order not found")
    updated_order = db.get_order(order_id)

    await manager.broadcast({
        "event": "order_status_updated",
        "order_id": order_id,
        "new_status": payload.status,
        "order": updated_order
    })
    asyncio.create_task(asyncio.to_thread(order_alerts.notify_order_status_changed, updated_order, payload.status))

    return {"success": True, "order": updated_order}

@app.delete("/api/admin/orders/{order_id}")
async def remove_admin_order(order_id: str):
    ok = db.delete_order(order_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Order not found")
    await manager.broadcast({
        "event": "order_status_updated",
        "order_id": order_id,
        "new_status": "DELETED"
    })
    return {"success": True, "message": f"Order {order_id} deleted"}

def _map_store_category(text_blob: str) -> str:
    t = (text_blob or "").lower()
    if "haldiram" in t or any(k in t for k in ["bhujia", "namkeen", "moong dal", "khatta meetha", "navrattan", "chiwda", "bhel"]):
        return "Haldiram's Namkeen"
    if any(k in t for k in ["cola", "soda", "soft drink", "juice", "water", "beverage", "drink", "thums", "sprite", "pepsi", "coke", "frooti", "maaza", "limca", "fanta", "mirinda", "7up", "dew", "sting", "red bull"]):
        return "Cold Drinks & Juices"
    if any(k in t for k in ["milk", "dairy", "butter", "cheese", "paneer", "curd", "dahi", "yogurt", "bread", "egg", "bun", "pav"]):
        return "Dairy & Bread"
    if any(k in t for k in ["biscuit", "cookie", "chip", "snack", "noodle", "maggi", "pasta", "chocolate", "wafer", "kurkure", "munch", "cracker", "rusk", "oreo", "parle", "lays"]):
        return "Biscuits, Chips & Noodles"
    if any(k in t for k in ["soap", "shampoo", "toothpaste", "toothbrush", "diaper", "baby", "lotion", "face wash", "cream", "deodorant", "sanitary", "cosmetic", "oral", "hair", "detergent", "dishwash", "cleaner", "harpic", "surf", "vim", "mop", "garbage", "phenyl", "wash", "laundry", "household", "dettol", "lizol", "colgate", "lifebuoy"]):
        return "Cleaning & Personal Care"
    if any(k in t for k in ["pooja", "agarbatti", "incense", "camphor", "kapoor", "diya", "matchbox", "masala", "spice", "turmeric", "chilli", "cumin"]):
        return "Pooja Needs & Spices"
    if any(k in t for k in ["atta", "flour", "wheat", "rice", "basmati", "dal", "lentil", "oil", "ghee", "salt", "sugar", "poha", "suji", "besan", "tea", "coffee", "nescafe"]):
        return "Daily Staples, Oil & Tea"
    return "Daily Staples, Oil & Tea"

def _fetch_json_url(url: str, timeout: float = 5.0) -> Optional[Dict[str, Any]]:
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "GurujiSuperstore/1.0 (+https://guruji-superstore.onrender.com)"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8", errors="ignore"))
    except Exception:
        return None
    return None

def _parse_openfacts(url: str, source_name: str) -> Optional[Dict[str, Any]]:
    data = _fetch_json_url(url)
    if not data or data.get("status") != 1:
        return None
    p = data.get("product") or {}
    name = (p.get("product_name") or p.get("product_name_en") or p.get("generic_name") or "").strip()
    brand = (p.get("brands") or "").split(",")[0].strip()
    brand_norm = re.sub(r"[^a-z0-9]", "", brand.lower())
    name_norm = re.sub(r"[^a-z0-9]", "", name.lower())
    if brand and name and brand_norm and brand_norm not in name_norm:
        full_name = f"{brand} {name.title() if name.islower() else name}"
    elif name:
        full_name = name.title() if name.islower() else name
    else:
        full_name = brand

    qty = (p.get("quantity") or "").strip()
    if qty:
        if qty.replace(".", "", 1).isdigit():
            unit_u = (p.get("product_quantity_unit") or "g").strip()
            qty = f"{qty} {unit_u}"
    elif p.get("product_quantity"):
        unit_u = (p.get("product_quantity_unit") or "g").strip()
        qty = f"{p.get('product_quantity')} {unit_u}"

    img = (
        p.get("image_front_url")
        or p.get("image_front_small_url")
        or p.get("image_url")
        or ""
    ).strip()

    cats_text = " ".join([
        full_name,
        p.get("categories") or "",
        " ".join(p.get("categories_tags") or [])
    ])
    return {
        "source": source_name,
        "name": full_name.strip(),
        "unit": qty.strip(),
        "category": _map_store_category(cats_text),
        "image_url": img,
    }

def _parse_upcitemdb(code: str) -> Optional[Dict[str, Any]]:
    data = _fetch_json_url(f"https://api.upcitemdb.com/prod/trial/lookup?upc={code}")
    items = (data or {}).get("items") or []
    if not items:
        return None
    it = items[0]
    title = (it.get("title") or "").strip()
    brand = (it.get("brand") or "").strip()
    if brand and title and brand.lower() not in title.lower():
        title = f"{brand} {title}"
    size = (it.get("size") or "").strip()
    if not size:
        m_unit = re.search(r"(\d+(?:\.\d+)?\s*(?:ml|l|litre|kg|g|gm|gms|pcs|pack))\b", title, re.IGNORECASE)
        if m_unit:
            size = m_unit.group(1)
    images = it.get("images") or []
    img = images[0] if images else ""
    cat_blob = f"{title} {it.get('category') or ''}"
    return {
        "source": "UPCitemdb",
        "name": title,
        "unit": size,
        "category": _map_store_category(cat_blob),
        "image_url": img,
    }

def lookup_barcode_online(code: str) -> Optional[Dict[str, Any]]:
    tasks = [
        lambda: _parse_openfacts(f"https://world.openfoodfacts.org/api/v2/product/{code}.json", "OpenFoodFacts"),
        lambda: _parse_openfacts(f"https://world.openbeautyfacts.org/api/v2/product/{code}.json", "OpenBeautyFacts"),
        lambda: _parse_openfacts(f"https://world.openproductsfacts.org/api/v2/product/{code}.json", "OpenProductsFacts"),
        lambda: _parse_upcitemdb(code),
    ]
    results = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futures = [ex.submit(fn) for fn in tasks]
        for f in futures:
            try:
                res = f.result(timeout=6)
                if res and res.get("name"):
                    results.append(res)
            except Exception:
                pass

    if not results:
        return None

    # Score candidate results: prefer ones with longer descriptive names + unit + image
    def _score(item: Dict[str, Any]) -> int:
        s = len(item.get("name") or "")
        if item.get("unit"):
            s += 25
        if item.get("image_url"):
            s += 30
        if item.get("source") == "OpenFoodFacts":
            s += 10
        return s

    best = max(results, key=_score)
    # Borrow missing unit or image_url from other candidates
    if not best.get("unit"):
        for r in results:
            if r.get("unit"):
                best["unit"] = r["unit"]
                break
    if not best.get("image_url"):
        for r in results:
            if r.get("image_url"):
                best["image_url"] = r["image_url"]
                break

    # Extract optional price hint like '20rs' or 'Rs.20'
    price_hint = None
    m_price = re.search(r"(?:rs\.?|₹)\s*(\d+(?:\.\d+)?)|(\d+)\s*rs\b", best["name"], re.IGNORECASE)
    if m_price:
        val = m_price.group(1) or m_price.group(2)
        if val:
            price_hint = float(val)
    best["price_hint"] = price_hint
    if not best.get("unit"):
        best["unit"] = "1 pack"
    return best

@app.get("/api/admin/barcode/{code}")
async def lookup_product_by_barcode(code: str):
    clean_code = re.sub(r"[^0-9A-Za-z]", "", code or "").strip()
    if len(clean_code) < 4:
        raise HTTPException(status_code=400, detail="Please enter or scan a valid barcode")

    existing = db.get_product_by_barcode(clean_code)
    if existing:
        return {
            "found_in_inventory": True,
            "found_online": True,
            "barcode": clean_code,
            "product": existing
        }

    online_data = await asyncio.to_thread(lookup_barcode_online, clean_code)
    if online_data:
        return {
            "found_in_inventory": False,
            "found_online": True,
            "barcode": clean_code,
            "product": online_data
        }

    return {
        "found_in_inventory": False,
        "found_online": False,
        "barcode": clean_code,
        "message": "Barcode not found in public databases. Fill name and MRP once to save it to your store!"
    }

@app.post("/api/admin/products")
async def create_new_product(payload: ProductCreateModel):
    new_id = db.add_product(payload.dict())
    return {"success": True, "product_id": new_id, "product": db.get_product(new_id)}

@app.put("/api/admin/products/{product_id}")
async def update_existing_product(product_id: int, payload: ProductUpdateModel):
    update_data = {k: v for k, v in payload.dict().items() if v is not None}
    db.update_product(product_id, update_data)
    return {"success": True, "product": db.get_product(product_id)}

@app.delete("/api/admin/products/{product_id}")
async def delete_existing_product(product_id: int):
    db.delete_product(product_id)
    return {"success": True, "message": "Product removed"}

@app.post("/api/admin/products/{product_id}/toggle-stock")
async def toggle_product_stock_status(product_id: int):
    new_status = db.toggle_product_stock(product_id)
    return {"success": True, "is_available": new_status}

# Admin Coupons Management
@app.get("/api/admin/coupons")
async def admin_get_coupons():
    return db.get_all_coupons(active_only=False)

@app.post("/api/admin/coupons")
async def admin_create_coupon(payload: CouponCreateModel):
    ok = db.add_coupon(payload.dict())
    if not ok:
        raise HTTPException(status_code=400, detail="Coupon code already exists or invalid")
    return {"success": True, "code": payload.code.upper()}

@app.delete("/api/admin/coupons/{coupon_id}")
async def admin_delete_coupon(coupon_id: int):
    db.delete_coupon(coupon_id)
    return {"success": True, "message": "Coupon deleted"}

@app.post("/api/admin/coupons/{coupon_id}/toggle")
async def admin_toggle_coupon(coupon_id: int):
    db.toggle_coupon_status(coupon_id)
    return {"success": True}

# Admin Delivery Tiers Management
@app.get("/api/admin/delivery-tiers")
async def admin_get_delivery_tiers():
    return db.get_delivery_tiers()

@app.post("/api/admin/delivery-tiers")
async def admin_set_delivery_tiers(tiers: List[DeliveryTierModel]):
    db.set_delivery_tiers([t.dict() for t in tiers])
    return {"success": True, "tiers": db.get_delivery_tiers()}

# Admin Buckets
@app.get("/api/admin/buckets")
async def get_bucket_presets():
    return seed_data.BUCKET_PRESETS

@app.post("/api/admin/buckets/load")
async def load_bucket(payload: BulkAddRequest):
    added_count = 0
    if payload.bucket_key and payload.bucket_key in seed_data.BUCKET_PRESETS:
        bucket = seed_data.BUCKET_PRESETS[payload.bucket_key]
        for item in bucket["items"]:
            item_data = dict(item)
            if "image_url" not in item_data:
                item_data["image_url"] = ""
            if "is_available" not in item_data:
                item_data["is_available"] = 1
            if "featured" not in item_data:
                item_data["featured"] = 0
            db.add_product(item_data)
            added_count += 1
        return {"success": True, "message": f"Added {added_count} items from '{bucket['title']}'!"}

    if payload.raw_text:
        lines = payload.raw_text.strip().split("\n")
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 3:
                name = parts[0]
                unit = parts[1]
                try:
                    price = float(parts[2])
                except ValueError:
                    continue
                mrp = float(parts[3]) if len(parts) >= 4 and parts[3] else price
                cat = parts[4] if len(parts) >= 5 and parts[4] else "Daily Staples & Atta"
                
                db.add_product({
                    "name": name,
                    "unit": unit,
                    "price": price,
                    "mrp": mrp,
                    "category": cat,
                    "stock_quantity": 50,
                    "is_available": 1
                })
                added_count += 1
        return {"success": True, "message": f"Successfully added {added_count} items in bulk!"}

    raise HTTPException(status_code=400, detail="Provide either bucket_key or raw_text")

@app.post("/api/admin/settings")
async def update_store_setting(payload: SettingUpdateRequest):
    db.update_setting(payload.key, payload.value)
    return {"success": True, "key": payload.key, "value": payload.value}

@app.get("/api/admin/societies")
async def admin_get_societies():
    return db.get_societies(active_only=False)

@app.post("/api/admin/societies")
async def add_new_society(name: str = Query(...), delivery_mins: int = Query(0)):
    ok = db.add_society(name, delivery_mins)
    if not ok:
        raise HTTPException(status_code=400, detail="Society already exists or invalid")
    return {"success": True, "name": name}

@app.delete("/api/admin/societies/{society_id}")
async def remove_society(society_id: int):
    db.delete_society(society_id)
    return {"success": True}

@app.get("/api/admin/banners")
async def admin_get_banners():
    return db.get_banners(active_only=False)

@app.post("/api/admin/banners")
async def create_admin_banner(payload: BannerCreateModel):
    if not payload.image_url or not payload.image_url.strip():
        raise HTTPException(status_code=400, detail="Banner image URL or file is required")
    banner_id = db.add_banner(payload.dict())
    return {"success": True, "id": banner_id}

@app.post("/api/admin/banners/{banner_id}/toggle")
async def toggle_admin_banner(banner_id: int):
    ok = db.toggle_banner_status(banner_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Banner not found")
    return {"success": True}

@app.delete("/api/admin/banners/{banner_id}")
async def delete_admin_banner(banner_id: int):
    ok = db.delete_banner(banner_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Banner not found")
    return {"success": True}

@app.get("/api/admin/categories")
async def admin_get_categories():
    return db.get_categories(active_only=False)

@app.post("/api/admin/categories")
async def create_admin_category(payload: CategoryCreateModel):
    new_id, err = db.add_category(payload.name, payload.icon or "🛍️", payload.sort_order, payload.is_active if payload.is_active is not None else 1)
    if err:
        raise HTTPException(status_code=400, detail=err)
    return {"success": True, "id": new_id}

@app.put("/api/admin/categories/{cat_id}")
async def update_admin_category(cat_id: int, payload: CategoryUpdateModel):
    ok, err = db.update_category(cat_id, payload.name, payload.icon, payload.sort_order, payload.is_active)
    if not ok:
        raise HTTPException(status_code=400 if err != "Category not found" else 404, detail=err)
    return {"success": True}

@app.delete("/api/admin/categories/{cat_id}")
async def delete_admin_category(cat_id: int, reassign_to: Optional[str] = Query(None)):
    ok, err = db.delete_category(cat_id, reassign_to)
    if not ok:
        raise HTTPException(status_code=404, detail=err)
    return {"success": True}

@app.get("/api/admin/google-sheet")
async def get_google_sheet_status():
    return {
        **sheet_sync.get_sync_status(),
        "sheet_url": sheet_sync.get_configured_sheet_url(),
    }

@app.post("/api/admin/google-sheet/sync")
async def trigger_google_sheet_sync(payload: Optional[GoogleSheetSyncRequest] = None):
    if payload and payload.sheet_url and payload.sheet_url.strip():
        db.update_setting("google_sheet_url", payload.sheet_url.strip())
    res = await asyncio.to_thread(sheet_sync.sync_from_google_sheet, True)
    if res.get("last_status") == "error":
        raise HTTPException(status_code=400, detail=res.get("last_error") or "Google Sheet sync failed")
    await manager.broadcast({"event": "inventory_updated", "sync": res})
    return {"success": True, **res}

@app.post("/api/webhook/google-sheet")
async def webhook_google_sheet_sync():
    res = await asyncio.to_thread(sheet_sync.sync_from_google_sheet, True)
    await manager.broadcast({"event": "inventory_updated", "sync": res})
    return {"success": True, **res}

@app.get("/api/admin/alert-settings")
async def get_admin_alert_settings():
    return order_alerts.get_alert_config()

@app.post("/api/admin/alert-settings")
async def save_admin_alert_settings(payload: AlertSettingsRequest):
    db.update_setting("ntfy_topic", (payload.ntfy_topic or "").strip())
    db.update_setting("whatsapp_provider", (payload.whatsapp_provider or "textmebot").strip().lower())
    db.update_setting("callmebot_phone", (payload.callmebot_phone or "").strip())
    db.update_setting("callmebot_apikey", (payload.callmebot_apikey or "").strip())
    db.update_setting("textmebot_apikey", (payload.textmebot_apikey or "").strip())
    db.update_setting("greenapi_instance_id", (payload.greenapi_instance_id or "").strip())
    db.update_setting("greenapi_token", (payload.greenapi_token or "").strip())
    db.update_setting("telegram_bot_token", (payload.telegram_bot_token or "").strip())
    db.update_setting("telegram_chat_id", (payload.telegram_chat_id or "").strip())
    return {"success": True, **order_alerts.get_alert_config()}

@app.post("/api/admin/test-alerts")
async def test_admin_alerts():
    res = await asyncio.to_thread(order_alerts.send_test_alert)
    return {"success": True, "results": res}

async def _background_stale_sheet_sync():
    try:
        res = await asyncio.to_thread(sheet_sync.maybe_sync_if_stale, 15)
        if res and res.get("changed"):
            await manager.broadcast({"event": "inventory_updated", "sync": res})
    except Exception:
        pass

async def _google_sheet_sync_loop():
    await asyncio.sleep(1)
    while True:
        try:
            res = await asyncio.to_thread(sheet_sync.sync_from_google_sheet, False)
            if res and res.get("changed"):
                await manager.broadcast({"event": "inventory_updated", "sync": res})
        except Exception as exc:
            print("Google Sheet sync loop error:", exc)
        await asyncio.sleep(15)

@app.on_event("startup")
async def start_background_tasks():
    asyncio.create_task(_google_sheet_sync_loop())

# WebSocket Endpoint
@app.websocket("/ws/orders")
async def websocket_orders_feed(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text(json.dumps({"event": "pong"}))
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

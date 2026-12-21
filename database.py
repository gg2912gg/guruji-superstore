import sqlite3
import os
import json
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE_DIR, ".env.local"), override=False)
    load_dotenv(os.path.join(BASE_DIR, ".env"), override=False)
except ImportError:
    pass

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
USE_POSTGRES = DATABASE_URL.startswith(("postgres://", "postgresql://"))

import threading
import atexit

if USE_POSTGRES:
    import psycopg
    from psycopg import errors as pg_errors
    from psycopg.rows import dict_row
    try:
        from psycopg_pool import ConnectionPool
    except ImportError:
        ConnectionPool = None
    INTEGRITY_ERRORS = (sqlite3.IntegrityError, pg_errors.IntegrityError)
else:
    psycopg = None
    ConnectionPool = None
    INTEGRITY_ERRORS = (sqlite3.IntegrityError,)

_pg_pool = None
_pg_pool_lock = threading.Lock()

DB_PATH = os.path.join(BASE_DIR, "store.db")
IST = timezone(timedelta(hours=5, minutes=30))

def now_ist() -> datetime:
    return datetime.now(IST)

class _PgCursor:
    """Thin wrapper making psycopg cursors accept '?' placeholders cleanly."""
    def __init__(self, cur):
        self._cur = cur
        self.lastrowid = None

    @property
    def rowcount(self):
        return self._cur.rowcount

    def execute(self, sql: str, params=None):
        pg_sql = sql.replace("?", "%s")
        if params is None:
            self._cur.execute(pg_sql)
        else:
            self._cur.execute(pg_sql, params)
        return self

    def executemany(self, sql: str, seq_of_params):
        pg_sql = sql.replace("?", "%s")
        self._cur.executemany(pg_sql, seq_of_params)
        return self

    def fetchone(self):
        return self._cur.fetchone()

    def fetchall(self):
        return self._cur.fetchall()

class _PgConn:
    """Thin wrapper around a psycopg connection (pooled when psycopg_pool is available)."""
    def __init__(self, raw_conn, pool=None):
        self._conn = raw_conn
        self._pool = pool

    def cursor(self):
        return _PgCursor(self._conn.cursor())

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        if self._pool is not None:
            try:
                if psycopg is not None and self._conn.info.transaction_status != psycopg.pq.TransactionStatus.IDLE:
                    self._conn.rollback()
            except Exception:
                pass
            self._pool.putconn(self._conn)
        else:
            self._conn.close()

def _close_pg_pool():
    global _pg_pool
    if _pg_pool is not None:
        try:
            _pg_pool.close()
        except Exception:
            pass
        _pg_pool = None

atexit.register(_close_pg_pool)

def _get_pg_pool():
    global _pg_pool
    if _pg_pool is None and ConnectionPool is not None:
        with _pg_pool_lock:
            if _pg_pool is None:
                _pg_pool = ConnectionPool(
                    DATABASE_URL,
                    min_size=1,
                    max_size=6,
                    max_idle=240.0,
                    kwargs={"row_factory": dict_row, "connect_timeout": 15},
                    check=ConnectionPool.check_connection,
                    open=True,
                )
    return _pg_pool

def get_db():
    if USE_POSTGRES:
        pool = _get_pg_pool()
        if pool is not None:
            return _PgConn(pool.getconn(), pool=pool)
        conn = psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=15)
        return _PgConn(conn)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    return conn

def _ensure_category_sql(cursor, name: str):
    if USE_POSTGRES:
        cursor.execute("""
            INSERT INTO categories (name, icon, sort_order, is_active)
            VALUES (?, '🛍️', COALESCE((SELECT MAX(sort_order) + 1 FROM categories), 1), 1)
            ON CONFLICT (name) DO NOTHING
        """, (name,))
    else:
        cursor.execute("""
            INSERT OR IGNORE INTO categories (name, icon, sort_order, is_active)
            VALUES (?, '🛍️', COALESCE((SELECT MAX(sort_order) + 1 FROM categories), 1), 1)
        """, (name,))

def ensure_category_exists(name: str):
    clean = (name or "").strip()
    if not clean:
        return
    conn = get_db()
    cursor = conn.cursor()
    _ensure_category_sql(cursor, clean)
    conn.commit()
    conn.close()

def _insert_returning_id(cursor, sql: str, params) -> int:
    if USE_POSTGRES:
        cursor.execute(sql.rstrip().rstrip(";") + " RETURNING id", params)
        row = cursor.fetchone()
        return int(row["id"]) if row else 0
    cursor.execute(sql, params)
    return int(cursor.lastrowid or 0)

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    pk = "SERIAL PRIMARY KEY" if USE_POSTGRES else "INTEGER PRIMARY KEY AUTOINCREMENT"
    num = "DOUBLE PRECISION" if USE_POSTGRES else "REAL"

    # 1. Products Table
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS products (
        id {pk},
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        unit TEXT NOT NULL,
        price {num} NOT NULL,
        mrp {num} NOT NULL,
        image_url TEXT,
        is_available INTEGER DEFAULT 1,
        stock_quantity INTEGER DEFAULT 50,
        featured INTEGER DEFAULT 0,
        barcode TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 2. Societies Table (Fortune Residency only initially, merchant can add more)
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS societies (
        id {pk},
        name TEXT UNIQUE NOT NULL,
        is_active INTEGER DEFAULT 1,
        estimated_delivery_mins INTEGER DEFAULT 8
    );
    """)

    # 3. Store Settings Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS store_settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );
    """)

    # 4. Delivery Tiers Table
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS delivery_tiers (
        id {pk},
        min_cart {num} NOT NULL,
        max_cart {num} NOT NULL,
        fee {num} NOT NULL,
        label TEXT
    );
    """)

    # 5. Coupons Table (with terms and conditions)
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS coupons (
        id {pk},
        code TEXT UNIQUE NOT NULL,
        title TEXT NOT NULL,
        description TEXT,
        discount_type TEXT NOT NULL,
        discount_val {num} NOT NULL,
        min_order_amount {num} DEFAULT 0,
        max_discount {num} DEFAULT 0,
        terms TEXT,
        is_active INTEGER DEFAULT 1,
        expiry_date TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 6. Orders Table (with coupon and delivery fee tracking)
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS orders (
        id TEXT PRIMARY KEY,
        customer_name TEXT NOT NULL,
        phone_number TEXT NOT NULL,
        society_name TEXT NOT NULL,
        tower TEXT NOT NULL,
        flat_no TEXT NOT NULL,
        subtotal {num} NOT NULL DEFAULT 0.0,
        delivery_fee {num} DEFAULT 0.0,
        coupon_code TEXT DEFAULT '',
        discount_amount {num} DEFAULT 0.0,
        total_amount {num} NOT NULL,
        payment_method TEXT DEFAULT 'COD',
        payment_status TEXT DEFAULT 'PENDING',
        order_status TEXT DEFAULT 'RECEIVED',
        notes TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 7. Order Items Table
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS order_items (
        id {pk},
        order_id TEXT NOT NULL,
        product_id INTEGER NOT NULL,
        product_name TEXT NOT NULL,
        unit TEXT NOT NULL,
        price {num} NOT NULL,
        quantity INTEGER NOT NULL,
        total {num} NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE
    );
    """)

    # 8. Running Promotional Banners Table
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS banners (
        id {pk},
        title TEXT NOT NULL,
        subtitle TEXT DEFAULT '',
        image_url TEXT NOT NULL,
        badge_text TEXT DEFAULT '',
        link_url TEXT DEFAULT '',
        sort_order INTEGER DEFAULT 0,
        is_active INTEGER DEFAULT 1,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 9. Custom Store Categories Table
    cursor.execute(f"""
    CREATE TABLE IF NOT EXISTS categories (
        id {pk},
        name TEXT UNIQUE NOT NULL,
        icon TEXT DEFAULT '🛍️',
        sort_order INTEGER DEFAULT 0,
        is_active INTEGER DEFAULT 1,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Column migrations for existing databases
    if USE_POSTGRES:
        cursor.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS subtotal DOUBLE PRECISION NOT NULL DEFAULT 0.0")
        cursor.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS coupon_code TEXT DEFAULT ''")
        cursor.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS discount_amount DOUBLE PRECISION DEFAULT 0.0")
        cursor.execute("ALTER TABLE products ADD COLUMN IF NOT EXISTS barcode TEXT DEFAULT ''")
    else:
        cursor.execute("PRAGMA table_info(orders)")
        existing_cols = [r["name"] for r in cursor.fetchall()]
        if "subtotal" not in existing_cols:
            cursor.execute("ALTER TABLE orders ADD COLUMN subtotal REAL NOT NULL DEFAULT 0.0")
        if "coupon_code" not in existing_cols:
            cursor.execute("ALTER TABLE orders ADD COLUMN coupon_code TEXT DEFAULT ''")
        if "discount_amount" not in existing_cols:
            cursor.execute("ALTER TABLE orders ADD COLUMN discount_amount REAL DEFAULT 0.0")

        cursor.execute("PRAGMA table_info(products)")
        prod_cols = [r["name"] for r in cursor.fetchall()]
        if "barcode" not in prod_cols:
            cursor.execute("ALTER TABLE products ADD COLUMN barcode TEXT DEFAULT ''")

    # Migrate legacy store phone number to +91-7835872248 across persisted settings & banners
    cursor.execute("UPDATE store_settings SET value = REPLACE(value, '9717812829', '7835872248') WHERE value LIKE '%9717812829%'")
    cursor.execute("UPDATE banners SET subtitle = REPLACE(subtitle, '9717812829', '7835872248'), link_url = REPLACE(link_url, '9717812829', '7835872248') WHERE subtitle LIKE '%9717812829%' OR link_url LIKE '%9717812829%'")
    cursor.execute(
        "UPDATE banners SET image_url = ? WHERE image_url = ? OR image_url LIKE ?",
        (
            "/static/images/banners/banner-3.png?v=20261221_2",
            "/static/images/banners/banner-3.png",
            "%banner-3.png%sv=%",
        ),
    )

    conn.commit()
    conn.close()

# Product Operations
def get_all_products(category: Optional[str] = None, search: Optional[str] = None, available_only: bool = False):
    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT * FROM products WHERE 1=1"
    params = []
    
    if available_only:
        query += " AND is_available = 1"
    if category and category != "All":
        query += " AND category = ?"
        params.append(category)
    if search:
        query += " AND (LOWER(name) LIKE LOWER(?) OR LOWER(category) LIKE LOWER(?) OR LOWER(barcode) LIKE LOWER(?))"
        term = f"%{search}%"
        params.extend([term, term, term])
        
    query += " ORDER BY featured DESC, category ASC, name ASC"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_product(product_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_product_by_barcode(barcode: str):
    clean = (barcode or "").strip()
    if not clean:
        return None
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE barcode = ? LIMIT 1", (clean,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def add_product(data: Dict[str, Any]):
    conn = get_db()
    cursor = conn.cursor()
    cat_name = (data.get('category') or 'Daily Staples, Oil & Tea').strip()
    _ensure_category_sql(cursor, cat_name)
    new_id = _insert_returning_id(cursor, """
        INSERT INTO products (name, category, unit, price, mrp, image_url, is_available, stock_quantity, featured, barcode)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data['name'],
        cat_name,
        data.get('unit', '1 unit'),
        float(data['price']),
        float(data.get('mrp', data['price'])),
        data.get('image_url', ''),
        int(data.get('is_available', 1)),
        int(data.get('stock_quantity', 50)),
        int(data.get('featured', 0)),
        (data.get('barcode') or '').strip()
    ))
    conn.commit()
    conn.close()
    return new_id

def update_product(product_id: int, data: Dict[str, Any]):
    conn = get_db()
    cursor = conn.cursor()
    payload = dict(data)
    if "stock_quantity" in payload and payload["stock_quantity"] is not None:
        qty = max(0, int(payload["stock_quantity"]))
        payload["stock_quantity"] = qty
        if qty == 0:
            payload["is_available"] = 0
        elif "is_available" not in payload:
            payload["is_available"] = 1
    if "barcode" in payload and payload["barcode"] is not None:
        payload["barcode"] = str(payload["barcode"]).strip()

    fields = []
    values = []
    for k, v in payload.items():
        if k in ['name', 'category', 'unit', 'price', 'mrp', 'image_url', 'is_available', 'stock_quantity', 'featured', 'barcode']:
            fields.append(f"{k} = ?")
            values.append(v)
    if not fields:
        conn.close()
        return False
    values.append(product_id)
    query = f"UPDATE products SET {', '.join(fields)} WHERE id = ?"
    cursor.execute(query, values)
    updated = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return updated

def delete_product(product_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()
    return True

def toggle_product_stock(product_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT is_available, stock_quantity FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    new_avail = 0 if row['is_available'] == 1 else 1
    new_qty = row['stock_quantity']
    if new_avail == 1 and new_qty <= 0:
        new_qty = 50
    cursor.execute(
        "UPDATE products SET is_available = ?, stock_quantity = ? WHERE id = ?",
        (new_avail, new_qty, product_id)
    )
    conn.commit()
    conn.close()
    return new_avail

# Delivery Tiers Operations
def get_delivery_tiers():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM delivery_tiers ORDER BY min_cart ASC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def calculate_delivery_fee(cart_total: float) -> Dict[str, Any]:
    tiers = get_delivery_tiers()
    if not tiers:
        return {"fee": 0.0, "label": "Free Delivery", "free_threshold": 0.0, "amount_needed_for_free": 0.0}
    
    fee = 0.0
    matched_label = "Standard Delivery"
    free_threshold = None
    
    for t in tiers:
        if t['fee'] == 0.0 and (free_threshold is None or t['min_cart'] < free_threshold):
            free_threshold = t['min_cart']
        if t['min_cart'] <= cart_total <= t['max_cart']:
            fee = t['fee']
            matched_label = t.get('label') or ("Free Delivery" if fee == 0 else f"₹{fee} Delivery Fee")
            
    amount_needed = max(0.0, (free_threshold - cart_total)) if free_threshold is not None else 0.0
    return {
        "fee": fee,
        "label": matched_label,
        "free_threshold": free_threshold or 0.0,
        "amount_needed_for_free": round(amount_needed, 2)
    }

def set_delivery_tiers(tiers: List[Dict[str, Any]]):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM delivery_tiers")
    for t in tiers:
        cursor.execute("""
            INSERT INTO delivery_tiers (min_cart, max_cart, fee, label)
            VALUES (?, ?, ?, ?)
        """, (float(t['min_cart']), float(t['max_cart']), float(t['fee']), t.get('label', '')))
    conn.commit()
    conn.close()
    return True

# Coupons Operations
def get_all_coupons(active_only: bool = False):
    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT * FROM coupons"
    if active_only:
        query += " WHERE is_active = 1"
    query += " ORDER BY min_order_amount ASC"
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_coupon(data: Dict[str, Any]):
    conn = get_db()
    cursor = conn.cursor()
    code = data['code'].strip().upper()
    try:
        cursor.execute("""
            INSERT INTO coupons (code, title, description, discount_type, discount_val, min_order_amount, max_discount, terms, is_active, expiry_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            code,
            data.get('title', f"Discount {code}"),
            data.get('description', ''),
            data.get('discount_type', 'FLAT'),
            float(data.get('discount_val', 0)),
            float(data.get('min_order_amount', 0)),
            float(data.get('max_discount', 0)),
            data.get('terms', ''),
            int(data.get('is_active', 1)),
            data.get('expiry_date', '')
        ))
        conn.commit()
        success = True
    except INTEGRITY_ERRORS:
        conn.rollback()
        success = False
    conn.close()
    return success

def delete_coupon(coupon_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM coupons WHERE id = ?", (coupon_id,))
    conn.commit()
    conn.close()
    return True

def toggle_coupon_status(coupon_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE coupons SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END WHERE id = ?", (coupon_id,))
    conn.commit()
    conn.close()
    return True

def validate_coupon(code: str, cart_total: float) -> Dict[str, Any]:
    code = code.strip().upper()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM coupons WHERE code = ? AND is_active = 1", (code,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return {"valid": False, "discount": 0.0, "message": "Invalid or inactive coupon code"}

    coupon = dict(row)
    min_order = float(coupon['min_order_amount'])
    if cart_total < min_order:
        needed = round(min_order - cart_total, 2)
        return {
            "valid": False,
            "discount": 0.0,
            "message": f"Coupon requires a minimum order of ₹{min_order}. Add ₹{needed} more to your cart!",
            "coupon": coupon
        }

    # Calculate discount
    discount = 0.0
    if coupon['discount_type'] == 'FLAT':
        discount = float(coupon['discount_val'])
    elif coupon['discount_type'] == 'PERCENT':
        discount = (float(coupon['discount_val']) / 100.0) * cart_total
        if coupon['max_discount'] > 0:
            discount = min(discount, float(coupon['max_discount']))

    # Cannot discount more than cart total
    discount = min(discount, cart_total)
    discount = round(discount, 2)

    return {
        "valid": True,
        "discount": discount,
        "message": f"🎉 Coupon {coupon['code']} applied! You saved ₹{discount}.",
        "coupon": coupon
    }

# Order Operations
def create_order(customer_name: str, phone_number: str, society_name: str, tower: str, flat_no: str, 
                 items: List[Dict[str, Any]], payment_method: str = "COD", notes: str = "",
                 coupon_code: str = ""):
    conn = get_db()
    cursor = conn.cursor()

    validated_items = []
    subtotal = 0.0
    for item in items:
        qty = int(item.get('quantity', 0))
        if qty <= 0:
            conn.close()
            raise ValueError("Item quantity must be at least 1")

        pid = item.get('product_id')
        if pid:
            cursor.execute("SELECT * FROM products WHERE id = ?", (pid,))
            prod_row = cursor.fetchone()
            if not prod_row:
                conn.close()
                raise ValueError(f"Product '{item.get('product_name', pid)}' is no longer available")
            prod = dict(prod_row)
            if prod['is_available'] == 0 or prod['stock_quantity'] <= 0:
                conn.close()
                raise ValueError(f"'{prod['name']}' is currently out of stock. Please remove it from your cart.")
            if qty > prod['stock_quantity']:
                conn.close()
                raise ValueError(f"Only {prod['stock_quantity']} unit(s) left for '{prod['name']}'.")

            unit_price = float(prod['price'])
            prod_name = prod['name']
            unit_label = prod['unit']
        else:
            unit_price = float(item['price'])
            prod_name = item['product_name']
            unit_label = item.get('unit', '')

        line_total = round(unit_price * qty, 2)
        subtotal += line_total
        validated_items.append({
            "product_id": pid or 0,
            "product_name": prod_name,
            "unit": unit_label,
            "price": unit_price,
            "quantity": qty,
            "total": line_total
        })

    subtotal = round(subtotal, 2)

    # Check store min_order_value setting
    cursor.execute("SELECT value FROM store_settings WHERE key = 'min_order_value'")
    min_row = cursor.fetchone()
    min_order_val = float(min_row['value']) if min_row and min_row['value'] else 0.0
    if min_order_val > 0 and subtotal < min_order_val:
        needed = round(min_order_val - subtotal, 2)
        conn.close()
        raise ValueError(f"Minimum order value is ₹{min_order_val:g}. Please add ₹{needed:g} more to place your order.")

    # Generate collision-safe Order ID using IST date
    ist_now = now_ist()
    date_str = ist_now.strftime("%y%m%d")
    cursor.execute("SELECT id FROM orders WHERE id LIKE ?", (f"GSS-{date_str}-%",))
    max_seq = 0
    for r in cursor.fetchall():
        parts = r['id'].split("-")
        if len(parts) == 3 and parts[2].isdigit():
            max_seq = max(max_seq, int(parts[2]))
    order_id = f"GSS-{date_str}-{max_seq + 1:03d}"

    # Delivery fee tier calculation
    tier_info = calculate_delivery_fee(subtotal)
    delivery_fee = round(float(tier_info['fee']), 2)

    # Coupon validation
    discount_amount = 0.0
    applied_coupon = ""
    if coupon_code and coupon_code.strip():
        val_result = validate_coupon(coupon_code.strip(), subtotal)
        if val_result['valid']:
            discount_amount = round(float(val_result['discount']), 2)
            applied_coupon = coupon_code.strip().upper()

    total_amount = round(max(0.0, (subtotal + delivery_fee - discount_amount)), 2)

    now_str = ist_now.strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT INTO orders (id, customer_name, phone_number, society_name, tower, flat_no, 
                            subtotal, delivery_fee, coupon_code, discount_amount, total_amount, 
                            payment_method, payment_status, order_status, notes, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING', 'RECEIVED', ?, ?, ?)
    """, (
        order_id, customer_name.strip(), phone_number.strip(), society_name.strip(), 
        tower.strip(), flat_no.strip(), subtotal, delivery_fee, applied_coupon, discount_amount, total_amount, 
        payment_method, notes.strip() if notes else "", now_str, now_str
    ))

    for item in validated_items:
        cursor.execute("""
            INSERT INTO order_items (order_id, product_id, product_name, unit, price, quantity, total)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            order_id, item['product_id'], item['product_name'], 
            item['unit'], item['price'], item['quantity'], item['total']
        ))

        # Decrement stock and mark out of stock if quantity reaches 0
        if item['product_id']:
            clamp_fn = "GREATEST" if USE_POSTGRES else "MAX"
            cursor.execute(f"""
                UPDATE products 
                SET stock_quantity = {clamp_fn}(0, stock_quantity - ?),
                    is_available = CASE WHEN {clamp_fn}(0, stock_quantity - ?) <= 0 THEN 0 ELSE is_available END
                WHERE id = ?
            """, (item['quantity'], item['quantity'], item['product_id']))

    conn.commit()
    conn.close()
    return order_id

def get_order(order_id: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    order_row = cursor.fetchone()
    if not order_row:
        conn.close()
        return None
    order = dict(order_row)
    
    cursor.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,))
    order['items'] = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return order

def get_all_orders(status: Optional[str] = None, limit: int = 100):
    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT * FROM orders WHERE 1=1"
    params = []
    if status and status != "ALL":
        query += " AND order_status = ?"
        params.append(status)
    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)
    
    cursor.execute(query, params)
    orders = [dict(r) for r in cursor.fetchall()]
    
    for o in orders:
        cursor.execute("SELECT * FROM order_items WHERE order_id = ?", (o['id'],))
        o['items'] = [dict(r) for r in cursor.fetchall()]
        
    conn.close()
    return orders

def update_order_status(order_id: str, new_status: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT order_status FROM orders WHERE id = ?", (order_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return False

    old_status = row['order_status']
    now_str = now_ist().strftime("%Y-%m-%d %H:%M:%S")

    # Restore stock when cancelling an active order
    if new_status == "CANCELLED" and old_status != "CANCELLED":
        cursor.execute("SELECT product_id, quantity FROM order_items WHERE order_id = ?", (order_id,))
        for item_row in cursor.fetchall():
            if item_row['product_id']:
                cursor.execute("""
                    UPDATE products
                    SET stock_quantity = stock_quantity + ?,
                        is_available = 1
                    WHERE id = ?
                """, (int(item_row['quantity']), item_row['product_id']))

    payment_status_clause = ", payment_status = 'PAID'" if new_status == "DELIVERED" else ""
    cursor.execute(f"""
        UPDATE orders 
        SET order_status = ?, updated_at = ? {payment_status_clause}
        WHERE id = ?
    """, (new_status, now_str, order_id))
    conn.commit()
    conn.close()
    return True

def delete_order(order_id: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT order_status FROM orders WHERE id = ?", (order_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return False
    cursor.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
    cursor.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    conn.commit()
    conn.close()
    return True

# Societies (Fortune Residency only as base)
def get_societies(active_only: bool = True):
    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT * FROM societies"
    if active_only:
        query += " WHERE is_active = 1"
    query += " ORDER BY name ASC"
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_society(name: str, delivery_mins: int = 0):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO societies (name, estimated_delivery_mins) VALUES (?, ?)", (name.strip(), delivery_mins))
        conn.commit()
        success = True
    except INTEGRITY_ERRORS:
        conn.rollback()
        success = False
    conn.close()
    return success

def delete_society(society_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM societies WHERE id = ?", (society_id,))
    conn.commit()
    conn.close()
    return True

# Running Promotional Banners
def get_banners(active_only: bool = True):
    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT * FROM banners"
    if active_only:
        query += " WHERE is_active = 1"
    query += " ORDER BY sort_order ASC, id ASC"
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_banner(data: dict):
    conn = get_db()
    cursor = conn.cursor()
    new_id = _insert_returning_id(cursor, """
        INSERT INTO banners (title, subtitle, image_url, badge_text, link_url, sort_order, is_active, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("title", "").strip() or "Store Offer",
        data.get("subtitle", "").strip(),
        data.get("image_url", "").strip(),
        data.get("badge_text", "").strip(),
        data.get("link_url", "").strip(),
        int(data.get("sort_order", 0) or 0),
        int(data.get("is_active", 1) if data.get("is_active") is not None else 1),
        now_ist().strftime("%Y-%m-%d %H:%M:%S")
    ))
    conn.commit()
    conn.close()
    return new_id

def toggle_banner_status(banner_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE banners SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END WHERE id = ?", (banner_id,))
    changed = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return changed

def delete_banner(banner_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM banners WHERE id = ?", (banner_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

# Custom Categories Management
def get_categories(active_only: bool = True):
    conn = get_db()
    cursor = conn.cursor()
    where_clause = "WHERE c.is_active = 1" if active_only else ""
    cursor.execute(f"""
        SELECT c.id, c.name, c.icon, c.sort_order, c.is_active,
               COALESCE(SUM(CASE WHEN p.is_available = 1 AND p.stock_quantity > 0 THEN 1 ELSE 0 END), 0) AS count,
               COUNT(p.id) AS total_count
        FROM categories c
        LEFT JOIN products p ON p.category = c.name
        {where_clause}
        GROUP BY c.id, c.name, c.icon, c.sort_order, c.is_active
        ORDER BY c.sort_order ASC, c.id ASC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_category(name: str, icon: str = "🛍️", sort_order: Optional[int] = None, is_active: int = 1):
    clean_name = (name or "").strip()
    if not clean_name:
        return None, "Category name cannot be empty"
    conn = get_db()
    cursor = conn.cursor()
    if sort_order is None:
        cursor.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 AS nxt FROM categories")
        sort_order = cursor.fetchone()["nxt"]
    try:
        new_id = _insert_returning_id(cursor, """
            INSERT INTO categories (name, icon, sort_order, is_active, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            clean_name,
            (icon or "🛍️").strip() or "🛍️",
            int(sort_order),
            int(is_active if is_active is not None else 1),
            now_ist().strftime("%Y-%m-%d %H:%M:%S")
        ))
        conn.commit()
        conn.close()
        return new_id, None
    except INTEGRITY_ERRORS:
        conn.rollback()
        conn.close()
        return None, "A category with this name already exists"

def update_category(cat_id: int, name: Optional[str] = None, icon: Optional[str] = None, sort_order: Optional[int] = None, is_active: Optional[int] = None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM categories WHERE id = ?", (cat_id,))
    existing = cursor.fetchone()
    if not existing:
        conn.close()
        return False, "Category not found"

    old_name = existing["name"]
    new_name = name.strip() if (name is not None and name.strip()) else old_name
    new_icon = (icon.strip() or "🛍️") if icon is not None else existing["icon"]
    new_order = int(sort_order) if sort_order is not None else existing["sort_order"]
    new_active = int(is_active) if is_active is not None else existing["is_active"]

    try:
        cursor.execute("""
            UPDATE categories
            SET name = ?, icon = ?, sort_order = ?, is_active = ?
            WHERE id = ?
        """, (new_name, new_icon, new_order, new_active, cat_id))
        if new_name != old_name:
            cursor.execute("UPDATE products SET category = ? WHERE category = ?", (new_name, old_name))
        conn.commit()
        conn.close()
        return True, None
    except INTEGRITY_ERRORS:
        conn.rollback()
        conn.close()
        return False, f"Category '{new_name}' already exists"

def delete_category(cat_id: int, reassign_to: Optional[str] = None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM categories WHERE id = ?", (cat_id,))
    existing = cursor.fetchone()
    if not existing:
        conn.close()
        return False, "Category not found"

    cat_name = existing["name"]
    cursor.execute("SELECT COUNT(*) as cnt FROM products WHERE category = ?", (cat_name,))
    prod_cnt = cursor.fetchone()["cnt"]

    if prod_cnt > 0:
        target = (reassign_to or "").strip()
        if not target or target == cat_name:
            target = "Other Essentials"
        _ensure_category_sql(cursor, target)
        cursor.execute("UPDATE products SET category = ? WHERE category = ?", (target, cat_name))

    cursor.execute("DELETE FROM categories WHERE id = ?", (cat_id,))
    conn.commit()
    conn.close()
    return True, None

# Settings
def get_settings():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM store_settings")
    rows = cursor.fetchall()
    conn.close()
    return {r['key']: r['value'] for r in rows}

def update_setting(key: str, value: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO store_settings (key, value) VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
    """, (key, str(value)))
    conn.commit()
    conn.close()
    return True

def insert_setting_if_missing(key: str, value: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO store_settings (key, value) VALUES (?, ?)
        ON CONFLICT(key) DO NOTHING
    """, (key, str(value)))
    conn.commit()
    conn.close()
    return True

# Analytics / Stats
def get_store_stats():
    conn = get_db()
    cursor = conn.cursor()
    today_str = now_ist().strftime("%Y-%m-%d")
    
    cursor.execute("""
        SELECT COUNT(*) as total_orders, 
               COALESCE(SUM(CASE WHEN order_status != 'CANCELLED' THEN total_amount ELSE 0 END), 0) as total_sales 
        FROM orders WHERE created_at LIKE ?
    """, (f"{today_str}%",))
    today_data = cursor.fetchone()
    
    cursor.execute("SELECT COUNT(*) as pending_orders FROM orders WHERE order_status IN ('RECEIVED', 'PACKING', 'OUT_FOR_DELIVERY')")
    pending = cursor.fetchone()['pending_orders']
    
    cursor.execute("SELECT COUNT(*) as total_products, COALESCE(SUM(CASE WHEN is_available = 1 AND stock_quantity > 0 THEN 1 ELSE 0 END), 0) as in_stock_products FROM products")
    prod_data = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) as active_coupons FROM coupons WHERE is_active = 1")
    coupons_count = cursor.fetchone()['active_coupons']
    
    conn.close()
    return {
        "today_orders": today_data['total_orders'],
        "today_sales": round(today_data['total_sales'], 2),
        "pending_orders": pending,
        "total_products": prod_data['total_products'] or 0,
        "in_stock_products": prod_data['in_stock_products'] or 0,
        "active_coupons": coupons_count,
        "storage_backend": "neon-postgres" if USE_POSTGRES else "local-sqlite"
    }

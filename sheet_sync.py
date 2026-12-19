import asyncio
import csv
import hashlib
import io
import os
import re
import threading
import time
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple

import requests

import database as db

DEFAULT_GOOGLE_SHEET_URL = (
    "https://docs.google.com/spreadsheets/d/"
    "10LJEhHJc1agKPYHP5uJgPkxEA4NGIvf8Z5a80Eh0Jjg/edit?usp=sharing"
)

# Maps lowercase product/keyword fragments to local studio-backdrop product photos
LOCAL_STUDIO_IMAGE_RULES: List[Tuple[Tuple[str, ...], str]] = [
    # Milk & Dairy
    (("amul", "cow", "milk"), "/static/images/products/amul_cow_milk.jpg"),
    (("mother dairy", "cow", "milk"), "/static/images/products/mother_dairy_cow_milk.jpg"),
    (("mother dairy", "full cream"), "/static/images/products/mother_dairy_full_cream.jpg"),
    (("mother dairy", "toned"), "/static/images/products/mother_dairy_toned.jpg"),
    (("yakult",), "/static/images/products/yakult_probiotic.jpg"),
    (("amul", "gold"), "/static/images/products/amul_gold.jpg?v=20261217_6"),
    (("amul", "taaza"), "/static/images/products/amul_taaza.jpg?v=20261217_6"),
    (("amul", "butter"), "/static/images/products/amul_butter.jpg?v=20261217_6"),
    (("amul", "cheese"), "/static/images/products/amul_cheese.jpg?v=20261217_6"),
    (("amul", "dahi"), "/static/images/products/amul_dahi.jpg?v=20261217_6"),
    (("amul", "paneer"), "/static/images/products/amul_paneer.jpg?v=20261217_6"),
    # Bread & Pav
    (("english oven", "brown"), "/static/images/products/english_oven_brown_bread.jpg"),
    (("english oven", "atta"), "/static/images/products/english_oven_atta_bread.jpg"),
    (("english oven", "multigrain"), "/static/images/products/english_oven_multigrain.jpg"),
    (("english oven", "milk bread"), "/static/images/products/english_oven_milk_bread.jpg"),
    (("english oven", "sandwich"), "/static/images/products/english_oven_sandwich_white.jpg"),
    (("english oven", "premium white"), "/static/images/products/english_oven_premium_white.jpg"),
    (("english oven", "burger bun"), "/static/images/products/english_oven_burger_bun.jpg"),
    (("english oven", "fruit bun"), "/static/images/products/english_oven_fruit_bun.jpg"),
    (("english oven", "pizza base"), "/static/images/products/english_oven_pizza_base.jpg"),
    (("english oven", "kulcha"), "/static/images/products/english_oven_kulcha.jpg"),
    (("english oven", "pav"), "/static/images/products/english_oven_pav.jpg"),
    (("britannia", "breakfast", "bread"), "/static/images/products/britannia_breakfast_bread.jpg"),
    (("harvest", "brown"), "/static/images/products/harvest_brown.jpg?v=20261218_1"),
    (("harvest", "white", "bread"), "/static/images/products/harvest_bread.jpg?v=20261218_1"),
    (("harvest", "bread"), "/static/images/products/harvest_bread.jpg?v=20261218_1"),
    # Cold Drinks & Juices
    (("coca cola", "can"), "/static/images/products/coca_cola_can.jpg?v=20261217_6"),
    (("diet coke",), "/static/images/products/diet_coke_can.jpg"),
    (("coca cola",), "/static/images/products/coca_cola.jpg?v=20261217_6"),
    (("coca-cola",), "/static/images/products/coca_cola.jpg?v=20261217_6"),
    (("lahori",), "/static/images/products/lahori_zeera.jpg"),
    (("kesar badam",), "/static/images/products/creambell_kesar_badam.jpg"),
    (("pepsi", "can"), "/static/images/products/pepsi_can.jpg?v=20261217_6"),
    (("pepsi",), "/static/images/products/pepsi.jpg?v=20261217_6"),
    (("sprite", "can"), "/static/images/products/sprite_can.jpg?v=20261217_6"),
    (("sprite",), "/static/images/products/sprite.jpg?v=20261217_6"),
    (("thums up",), "/static/images/products/thums_up.jpg?v=20261217_6"),
    (("7up", "can"), "/static/images/products/7up_can.jpg?v=20261217_6"),
    (("7up",), "/static/images/products/7up.jpg?v=20261217_6"),
    (("fanta",), "/static/images/products/fanta.jpg?v=20261217_6"),
    (("limca",), "/static/images/products/limca.jpg?v=20261217_6"),
    (("mirinda",), "/static/images/products/mirinda.jpg?v=20261217_6"),
    (("mountain dew",), "/static/images/products/mountain_dew.jpg?v=20261217_6"),
    (("maaza", "tetra"), "/static/images/products/maaza_tetra.jpg?v=20261217_6"),
    (("maaza",), "/static/images/products/maaza.jpg?v=20261217_6"),
    (("frooti", "tetra"), "/static/images/products/frooti_tetra.jpg?v=20261217_6"),
    (("frooti",), "/static/images/products/frooti.jpg?v=20261217_6"),
    (("appy fizz",), "/static/images/products/appy_fizz.jpg?v=20261217_6"),
    (("red bull",), "/static/images/products/red_bull.jpg?v=20261217_6"),
    (("sting",), "/static/images/products/sting.jpg?v=20261217_6"),
    (("bisleri", "jar"), "/static/images/products/bisleri_jar.jpg?v=20261217_6"),
    (("bisleri",), "/static/images/products/bisleri.jpg?v=20261217_6"),
    (("kinley",), "/static/images/products/kinley.jpg?v=20261217_6"),
    # Haldiram & Snacks
    (("all in one",), "/static/images/products/haldiram_all_in_one.jpg?v=20261217_6"),
    (("aloo bhujia",), "/static/images/products/haldiram_aloo_bhujia.jpg?v=20261217_6"),
    (("bikaneri bhujia",), "/static/images/products/haldiram_bikaneri_bhujia.jpg?v=20261217_6"),
    (("bhujia sev",), "/static/images/products/haldiram_bhujia_sev.jpg?v=20261217_6"),
    (("moong dal",), "/static/images/products/haldiram_moong_dal.jpg?v=20261217_6"),
    (("navrattan",), "/static/images/products/haldiram_navrattan.jpg?v=20261217_6"),
    (("nut cracker",), "/static/images/products/haldiram_nut_cracker.jpg?v=20261217_6"),
    (("punjabi tadka",), "/static/images/products/haldiram_punjabi_tadka.jpg?v=20261217_6"),
    (("khatta meetha",), "/static/images/products/haldiram_khatta_meetha.jpg?v=20261217_6"),
    (("corn flakes mixture",), "/static/images/products/haldiram_corn_flakes_mixture.jpg?v=20261217_6"),
    (("dal biji",), "/static/images/products/haldiram_dal_biji.jpg?v=20261217_6"),
    (("dry fruit mix",), "/static/images/products/haldiram_dry_fruit_mix.jpg?v=20261217_6"),
    (("salted peanuts",), "/static/images/products/haldiram_salted_peanuts.jpg?v=20261217_6"),
    (("tasty nuts",), "/static/images/products/haldiram_tasty_nuts.jpg?v=20261217_6"),
    (("maggi",), "/static/images/products/maggi.jpg?v=20261217_6"),
    (("kurkure",), "/static/images/products/kurkure.jpg?v=20261217_6"),
    (("lays", "magic"), "/static/images/products/lays_magic.jpg?v=20261217_6"),
    (("lay's", "magic"), "/static/images/products/lays_magic.jpg?v=20261217_6"),
    (("lays", "classic"), "/static/images/products/lays_classic.jpg?v=20261217_6"),
    (("lay's", "classic"), "/static/images/products/lays_classic.jpg?v=20261217_6"),
    (("parle-g",), "/static/images/products/parle_g.jpg?v=20261217_6"),
    (("parle g",), "/static/images/products/parle_g.jpg?v=20261217_6"),
    (("good day",), "/static/images/products/good_day.jpg?v=20261217_6"),
    (("marie gold",), "/static/images/products/marie_gold.jpg?v=20261217_6"),
    (("oreo",), "/static/images/products/oreo.jpg?v=20261217_6"),
    (("bourbon",), "/static/images/products/bourbon.jpg?v=20261217_6"),
    (("dairy milk",), "/static/images/products/dairy_milk.jpg?v=20261217_6"),
    # Staples & Household
    (("aashirvaad",), "/static/images/products/aashirvaad_atta.jpg?v=20261217_6"),
    (("fortune", "mustard"), "/static/images/products/fortune_mustard.jpg?v=20261217_6"),
    (("fortune", "sunlite"), "/static/images/products/fortune_sunlite.jpg?v=20261217_6"),
    (("india gate",), "/static/images/products/india_gate.jpg?v=20261217_6"),
    (("tata salt",), "/static/images/products/tata_salt.jpg?v=20261217_6"),
    (("tata tea",), "/static/images/products/tata_tea.jpg?v=20261217_6"),
    (("nescafe",), "/static/images/products/nescafe.jpg?v=20261217_6"),
    (("toor dal",), "/static/images/products/toor_dal.jpg?v=20261217_6"),
    (("surf excel",), "/static/images/products/surf_excel.jpg?v=20261217_6"),
    (("vim",), "/static/images/products/vim_liquid.jpg?v=20261217_6"),
    (("harpic",), "/static/images/products/harpic.jpg?v=20261217_6"),
    (("lizol",), "/static/images/products/lizol.jpg?v=20261217_6"),
    (("dettol", "liquid"), "/static/images/products/dettol_liquid.jpg?v=20261217_6"),
    (("dettol",), "/static/images/products/dettol_soap.jpg?v=20261217_6"),
    (("lifebuoy",), "/static/images/products/lifebuoy.jpg?v=20261217_6"),
    (("colgate",), "/static/images/products/colgate.jpg?v=20261217_6"),
]

CATEGORY_ICON_HINTS: List[Tuple[Tuple[str, ...], str]] = [
    (("milk", "dairy", "curd", "paneer", "butter", "cheese"), "🥛"),
    (("bread", "pav", "bun", "bakery"), "🍞"),
    (("namkeen", "haldiram", "bhujia", "snack", "chips"), "🥨"),
    (("drink", "juice", "soda", "water", "cold", "beverage"), "🥤"),
    (("biscuit", "cookie", "noodle", "maggi"), "🍪"),
    (("chocolate", "sweet", "candy", "mithai"), "🍫"),
    (("staple", "atta", "rice", "dal", "oil", "tea", "coffee", "masala", "spice"), "🌾"),
    (("clean", "soap", "detergent", "bath", "care", "personal", "household"), "🧼"),
    (("pooja", "agarbatti", "diya"), "🪔"),
    (("fruit", "veg", "fresh"), "🥬"),
    (("egg",), "🥚"),
]

STATIC_PRODUCTS_DIR = os.path.join(db.BASE_DIR, "static", "images", "products")

_sync_lock = threading.Lock()
_last_csv_hash: str = ""
_last_check_ts: float = 0.0
_last_sync_status: Dict[str, Any] = {
    "sheet_url": DEFAULT_GOOGLE_SHEET_URL,
    "last_synced_at": "",
    "last_checked_at": "",
    "last_status": "idle",
    "rows_synced": 0,
    "categories_synced": 0,
    "last_error": "",
}
_online_image_cache: Dict[str, str] = {}


def suggest_category_icon(category_name: str, explicit_icon: str = "") -> str:
    if explicit_icon and explicit_icon.strip():
        return explicit_icon.strip()
    low = (category_name or "").lower()
    for keys, emoji in CATEGORY_ICON_HINTS:
        if any(k in low for k in keys):
            return emoji
    return "🛍️"


def extract_sheet_id_and_gid(sheet_url: str) -> Tuple[Optional[str], str]:
    raw = (sheet_url or "").strip()
    if not raw:
        raw = DEFAULT_GOOGLE_SHEET_URL
    m_id = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", raw)
    sheet_id = m_id.group(1) if m_id else (raw if re.fullmatch(r"[a-zA-Z0-9-_]{20,}", raw) else None)
    m_gid = re.search(r"[?&#]gid=(\d+)", raw)
    gid = m_gid.group(1) if m_gid else "0"
    return sheet_id, gid


def match_local_studio_image(product_name: str, unit: str = "") -> str:
    hay = f"{product_name} {unit}".lower()
    for tokens, rel_url in LOCAL_STUDIO_IMAGE_RULES:
        if all(t in hay for t in tokens):
            # Strip query param to check local file existence cleanly
            rel_path = rel_url.split("?")[0].lstrip("/")
            abs_path = os.path.join(db.BASE_DIR, *rel_path.split("/"))
            if os.path.exists(abs_path):
                return rel_url
    return ""


def _clean_search_name(product_name: str) -> str:
    s = re.sub(r"\([^)]*\)", " ", product_name or "")
    s = re.sub(r"[-–]\s*\d+\s*pcs?\b", " ", s, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", s).strip()


def _auto_fetch_online_packshot(product_name: str, unit: str = "") -> str:
    """Fallback online product packshot finder for newly added sheet items."""
    clean_name = _clean_search_name(product_name)
    cache_key = clean_name.lower()
    if cache_key in _online_image_cache and _online_image_cache[cache_key]:
        return _online_image_cache[cache_key]

    headers = {
        "User-Agent": "GurujiSuperstore/1.0 (+https://gurujisuperstore.onrender.com)"
    }

    # 1. OpenFoodFacts product search (always clean front packshots, never hand-held)
    for host in ("world.openfoodfacts.org", "in.openfoodfacts.org"):
        try:
            off_url = (
                f"https://{host}/cgi/search.pl?"
                + urllib.parse.urlencode(
                    {
                        "search_terms": clean_name,
                        "search_simple": 1,
                        "action": "process",
                        "json": 1,
                        "page_size": 5,
                    }
                )
            )
            r = requests.get(off_url, headers=headers, timeout=6)
            if r.status_code == 200 and r.text.lstrip().startswith("{"):
                prods = r.json().get("products") or []
                for p in prods:
                    img = (
                        p.get("image_front_url")
                        or p.get("image_front_small_url")
                        or p.get("image_url")
                    )
                    if img and img.startswith("http"):
                        _online_image_cache[cache_key] = img
                        return img
        except Exception:
            pass

    # 2. Clean Indian grocery CDN search fallback (BigBasket / Blinkit / Zepto / Amazon / Flipkart / JioMart)
    try:
        q_str = f"{clean_name} bigbasket OR blinkit".strip()
        bing_url = f"https://www.bing.com/images/async?q={urllib.parse.quote_plus(q_str)}&mkt=en-IN&cc=IN"
        r2 = requests.get(
            bing_url,
            headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en-IN,en;q=0.9"},
            timeout=6,
        )
        if r2.status_code == 200:
            trusted_cdns = (
                "bbassets.com",
                "cdn.grofers.com",
                "zeptonow.com",
                "jiomart.com",
                "m.media-amazon.com",
                "rukminim",
                "bigbasket.com",
            )
            for candidate in re.findall(r'murl&quot;:&quot;(https?://[^&]+?)&quot;', r2.text):
                if any(cdn in candidate.lower() for cdn in trusted_cdns):
                    _online_image_cache[cache_key] = candidate
                    return candidate
    except Exception:
        pass

    return ""


def _parse_float(val: Any, default: float = 0.0) -> float:
    raw = str(val or "").strip()
    if not raw:
        return default
    cleaned = re.sub(r"[^\d.]", "", raw)
    if not cleaned:
        return default
    try:
        return float(cleaned)
    except ValueError:
        return default


def _parse_int(val: Any, default: int = 50) -> int:
    raw = str(val or "").strip()
    if not raw:
        return default
    cleaned = re.sub(r"[^\d]", "", raw)
    if not cleaned:
        return default
    try:
        return int(cleaned)
    except ValueError:
        return default


def _parse_stock_and_availability(row_map: Dict[str, str]) -> Tuple[int, int]:
    """Determines (stock_quantity, is_available) from sheet stock/status columns."""
    stock_raw = None
    for k, val in row_map.items():
        if "out of stock" in k or "in stock" in k:
            continue
        if any(tok in k for tok in ("quantity in stock", "stock", "qty", "quantity")):
            stock_raw = val
            break

    stock_qty = _parse_int(stock_raw, 50) if stock_raw is not None and str(stock_raw).strip() != "" else 50
    is_available = 1 if stock_qty > 0 else 0

    for k, val in row_map.items():
        if "out of stock" in k or k == "oos":
            v = str(val or "").strip().lower()
            if v in ("yes", "true", "1", "y", "oos", "out", "out of stock"):
                is_available = 0
                stock_qty = 0
            elif v in ("no", "false", "0", "n", "in stock", "available") and stock_qty == 0:
                stock_qty = 50
                is_available = 1
            break

    for k, val in row_map.items():
        if "out of stock" in k:
            continue
        if any(tok in k for tok in ("status", "in stock", "availability", "available")) and str(val or "").strip() != "":
            v = str(val).strip().lower()
            if v in ("out of stock", "oos", "no", "false", "0", "unavailable", "inactive", "off"):
                is_available = 0
                stock_qty = 0
            elif v in ("in stock", "yes", "true", "1", "available", "active", "on"):
                is_available = 1
                if stock_qty <= 0:
                    stock_qty = 50
            break

    return max(0, stock_qty), is_available


def _norm_header(h: str) -> str:
    return re.sub(r"\s+", " ", (h or "").strip().lower())


def parse_sheet_csv(csv_text: str) -> Tuple[List[Dict[str, Any]], List[Tuple[str, str, int]]]:
    reader = csv.reader(io.StringIO(csv_text))
    raw_rows = list(reader)
    if not raw_rows:
        return [], []

    headers = [_norm_header(h) for h in raw_rows[0]]
    products: List[Dict[str, Any]] = []
    seen_cats: Dict[str, Tuple[str, int]] = {}
    cat_seq = 1

    for raw in raw_rows[1:]:
        if not any(str(cell or "").strip() for cell in raw):
            continue
        row_map: Dict[str, str] = {}
        for idx, h in enumerate(headers):
            if h and idx < len(raw):
                row_map[h] = str(raw[idx] or "").strip()

        name = (
            row_map.get("product name")
            or row_map.get("name")
            or row_map.get("product")
            or row_map.get("item")
            or row_map.get("item name")
            or ""
        ).strip()
        if not name:
            continue

        category = (row_map.get("category") or row_map.get("cat") or "General").strip()
        cat_icon_explicit = (row_map.get("category icon") or row_map.get("icon") or "").strip()
        if category not in seen_cats:
            seen_cats[category] = (suggest_category_icon(category, cat_icon_explicit), cat_seq)
            cat_seq += 1

        unit = (
            row_map.get("weight")
            or row_map.get("unit")
            or row_map.get("pack size")
            or row_map.get("pack")
            or row_map.get("size")
            or "1 unit"
        ).strip()

        sp_raw = (
            row_map.get("selling price")
            or row_map.get("price")
            or row_map.get("sale price")
            or row_map.get("our price")
            or row_map.get("sp")
            or ""
        )
        mrp_raw = row_map.get("mrp") or row_map.get("printed mrp") or ""

        selling_price = _parse_float(sp_raw, -1.0)
        mrp_val = _parse_float(mrp_raw, -1.0)
        if selling_price < 0 and mrp_val >= 0:
            selling_price = mrp_val
        if mrp_val < 0 and selling_price >= 0:
            mrp_val = selling_price
        if selling_price < 0:
            continue

        stock_qty, is_available = _parse_stock_and_availability(row_map)
        explicit_img = (
            row_map.get("image url")
            or row_map.get("image_url")
            or row_map.get("image")
            or row_map.get("photo")
            or row_map.get("photo url")
            or ""
        ).strip()
        barcode = (row_map.get("barcode") or row_map.get("ean") or "").strip()
        featured_raw = str(row_map.get("featured") or "").strip().lower()
        featured = 1 if featured_raw in ("1", "yes", "true", "y") else 0

        products.append(
            {
                "name": name,
                "category": category,
                "unit": unit,
                "price": selling_price,
                "mrp": mrp_val,
                "stock_quantity": stock_qty,
                "is_available": is_available,
                "explicit_image_url": explicit_img,
                "barcode": barcode,
                "featured": featured,
            }
        )

    categories_list = [(cname, icon, order) for cname, (icon, order) in seen_cats.items()]
    return products, categories_list


def get_configured_sheet_url() -> str:
    try:
        settings = db.get_settings()
        val = (settings.get("google_sheet_url") or "").strip()
        return val or DEFAULT_GOOGLE_SHEET_URL
    except Exception:
        return DEFAULT_GOOGLE_SHEET_URL


def get_sync_status() -> Dict[str, Any]:
    return dict(_last_sync_status)


def sync_from_google_sheet(force: bool = False) -> Dict[str, Any]:
    global _last_csv_hash, _last_check_ts
    with _sync_lock:
        now_ts = time.time()
        _last_check_ts = now_ts
        now_str = db.now_ist().strftime("%Y-%m-%d %H:%M:%S")
        _last_sync_status["last_checked_at"] = now_str

        sheet_url = get_configured_sheet_url()
        _last_sync_status["sheet_url"] = sheet_url
        sheet_id, gid = extract_sheet_id_and_gid(sheet_url)
        if not sheet_id:
            _last_sync_status["last_status"] = "error"
            _last_sync_status["last_error"] = "Invalid Google Sheet URL"
            return get_sync_status()

        export_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
        try:
            resp = requests.get(
                export_url,
                headers={"Cache-Control": "no-cache", "Pragma": "no-cache"},
                timeout=15,
            )
            if resp.status_code != 200:
                raise RuntimeError(f"Google Sheets returned HTTP {resp.status_code}")
            csv_text = resp.content.decode("utf-8", errors="replace")
        except Exception as exc:
            _last_sync_status["last_status"] = "error"
            _last_sync_status["last_error"] = str(exc)
            return get_sync_status()

        new_hash = hashlib.sha256(csv_text.encode("utf-8")).hexdigest()
        if not force and new_hash == _last_csv_hash:
            return get_sync_status()

        parsed_products, parsed_categories = parse_sheet_csv(csv_text)
        if not parsed_products:
            _last_csv_hash = new_hash
            _last_sync_status["last_status"] = "empty"
            _last_sync_status["last_error"] = ""
            return get_sync_status()

        # Resolve images outside the DB transaction so external lookups don't hold DB locks
        conn_existing = db.get_db()
        cur_existing = conn_existing.cursor()
        cur_existing.execute("SELECT id, name, unit, image_url FROM products")
        existing_rows = cur_existing.fetchall()
        cur_existing.execute("SELECT id, name, icon, is_active FROM categories")
        existing_cats = {r["name"]: dict(r) for r in cur_existing.fetchall()}
        conn_existing.close()

        existing_by_key: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
        for r in existing_rows:
            k = (r["name"].strip().lower(), r["unit"].strip().lower())
            existing_by_key.setdefault(k, []).append(dict(r))

        resolved_imgs: Dict[Tuple[str, str], str] = {}
        for p in parsed_products:
            k = (p["name"].strip().lower(), p["unit"].strip().lower())
            if k in resolved_imgs:
                continue
            if p["explicit_image_url"]:
                resolved_imgs[k] = p["explicit_image_url"]
                continue
            local_img = match_local_studio_image(p["name"], p["unit"])
            if local_img:
                resolved_imgs[k] = local_img
                continue
            prev_list = existing_by_key.get(k) or []
            prev_img = next(((item.get("image_url") or "").strip() for item in prev_list if (item.get("image_url") or "").strip()), "")
            if prev_img:
                resolved_imgs[k] = prev_img
                continue
            resolved_imgs[k] = _auto_fetch_online_packshot(p["name"], p["unit"])

        # Apply atomic diff into active database (Neon Postgres / SQLite)
        conn = db.get_db()
        cur = conn.cursor()
        try:
            sheet_cat_names = set()
            for cname, default_icon, sort_order in parsed_categories:
                sheet_cat_names.add(cname)
                if cname in existing_cats:
                    cur.execute(
                        "UPDATE categories SET sort_order = ?, is_active = 1 WHERE id = ?",
                        (sort_order, existing_cats[cname]["id"]),
                    )
                else:
                    cur.execute(
                        """
                        INSERT INTO categories (name, icon, sort_order, is_active, created_at)
                        VALUES (?, ?, ?, 1, ?)
                        """,
                        (cname, default_icon, sort_order, now_str),
                    )

            for old_cname, old_cat in existing_cats.items():
                if old_cname not in sheet_cat_names:
                    cur.execute("DELETE FROM categories WHERE id = ?", (old_cat["id"],))

            keep_ids = set()
            for p in parsed_products:
                k = (p["name"].strip().lower(), p["unit"].strip().lower())
                img_url = p["explicit_image_url"] or resolved_imgs.get(k, "")
                existing_list = existing_by_key.get(k) or []
                existing = existing_list.pop(0) if existing_list else None
                if existing:
                    pid = existing["id"]
                    keep_ids.add(pid)
                    cur.execute(
                        """
                        UPDATE products
                        SET name = ?, category = ?, unit = ?, price = ?, mrp = ?,
                            image_url = ?, is_available = ?, stock_quantity = ?,
                            featured = ?, barcode = ?
                        WHERE id = ?
                        """,
                        (
                            p["name"],
                            p["category"],
                            p["unit"],
                            p["price"],
                            p["mrp"],
                            img_url,
                            p["is_available"],
                            p["stock_quantity"],
                            p["featured"],
                            p["barcode"],
                            pid,
                        ),
                    )
                else:
                    pid = db._insert_returning_id(
                        cur,
                        """
                        INSERT INTO products (name, category, unit, price, mrp, image_url, is_available, stock_quantity, featured, barcode)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            p["name"],
                            p["category"],
                            p["unit"],
                            p["price"],
                            p["mrp"],
                            img_url,
                            p["is_available"],
                            p["stock_quantity"],
                            p["featured"],
                            p["barcode"],
                        ),
                    )
                    keep_ids.add(pid)

            for r in existing_rows:
                if r["id"] not in keep_ids:
                    cur.execute("DELETE FROM products WHERE id = ?", (r["id"],))

            conn.commit()
        except Exception as exc:
            conn.rollback()
            _last_sync_status["last_status"] = "error"
            _last_sync_status["last_error"] = str(exc)
            conn.close()
            return get_sync_status()

        conn.close()
        _last_csv_hash = new_hash
        _last_sync_status.update(
            {
                "last_synced_at": now_str,
                "last_status": "synced",
                "rows_synced": len(parsed_products),
                "categories_synced": len(parsed_categories),
                "last_error": "",
            }
        )
        return {**get_sync_status(), "changed": True}


def maybe_sync_if_stale(max_age_seconds: int = 12) -> Optional[Dict[str, Any]]:
    if time.time() - _last_check_ts < max_age_seconds:
        return None
    return sync_from_google_sheet(force=False)

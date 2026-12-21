import asyncio
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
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
    (("haldiram", "all in one"), "/static/images/products/haldiram_all_in_one.jpg?v=20261217_6"),
    (("haldiram", "aloo bhujia"), "/static/images/products/haldiram_aloo_bhujia.jpg?v=20261217_6"),
    (("haldiram", "bhelpuri"), "/static/images/products/haldiram_bhel_puri.jpg"),
    (("haldiram", "fatafat bhel"), "/static/images/products/haldiram_fatafat_bhel.jpg"),
    (("haldiram", "chana jor garam"), "/static/images/products/haldiram_chana_jor_garam.jpg"),
    (("haldiram", "chatpata dal"), "/static/images/products/haldiram_chatpata_dal_1.jpg"),
    (("haldiram", "lite chiwda"), "/static/images/products/haldiram_lite_chiwda.jpg"),
    (("haldiram", "chai puri"), "/static/images/products/haldiram_chai_puri.jpg"),
    (("haldiram", "boondi"), "/static/images/products/haldiram_boondi.jpg"),
    (("bikaneri bhujia",), "/static/images/products/haldiram_bikaneri_bhujia.jpg?v=20261217_6"),
    (("bhujia sev",), "/static/images/products/haldiram_bhujia_sev.jpg?v=20261217_6"),
    (("haldiram", "moong dal"), "/static/images/products/haldiram_moong_dal.jpg?v=20261217_6"),
    (("haldiram", "navrattan"), "/static/images/products/haldiram_navrattan.jpg?v=20261217_6"),
    (("haldiram", "nut cracker"), "/static/images/products/haldiram_nut_cracker.jpg?v=20261217_6"),
    (("haldiram", "punjabi tadka"), "/static/images/products/haldiram_punjabi_tadka.jpg?v=20261217_6"),
    (("haldiram", "khatta meetha"), "/static/images/products/haldiram_khatta_meetha.jpg?v=20261217_6"),
    (("haldiram", "cornflakes mixture"), "/static/images/products/haldiram_corn_flakes_mixture.jpg?v=20261217_6"),
    (("haldiram", "corn flakes mixture"), "/static/images/products/haldiram_corn_flakes_mixture.jpg?v=20261217_6"),
    (("haldiram", "dal biji"), "/static/images/products/haldiram_dal_biji.jpg?v=20261217_6"),
    (("haldiram", "dry fruit mix"), "/static/images/products/haldiram_dry_fruit_mix.jpg?v=20261217_6"),
    (("haldiram", "salted peanuts"), "/static/images/products/haldiram_salted_peanuts.jpg?v=20261217_6"),
    (("haldiram", "tasty nuts"), "/static/images/products/haldiram_tasty_nuts.jpg?v=20261217_6"),
    (("maggi", "2 minutes"), "/static/images/products/maggi.jpg?v=20261217_6"),
    (("kurkure",), "/static/images/products/kurkure.jpg?v=20261217_6"),
    (("lays", "magic"), "/static/images/products/lays_magic.jpg?v=20261217_6"),
    (("lay's", "magic"), "/static/images/products/lays_magic.jpg?v=20261217_6"),
    (("lays", "classic"), "/static/images/products/lays_classic.jpg?v=20261217_6"),
    (("lay's", "classic"), "/static/images/products/lays_classic.jpg?v=20261217_6"),
    (("parle-g",), "/static/images/products/parle_g.jpg?v=20261217_6"),
    (("parle g", "gold"), "/static/images/products/parle_g.jpg?v=20261217_6"),
    (("good day", "butter cookies"), "/static/images/products/good_day.jpg?v=20261217_6"),
    (("marie gold",), "/static/images/products/marie_gold.jpg?v=20261217_6"),
    (("cadbury", "oreo"), "/static/images/products/oreo.jpg?v=20261217_6"),
    (("bourbon",), "/static/images/products/bourbon.jpg?v=20261217_6"),
    (("cadbury", "dairy milk", "chocolate"), "/static/images/products/dairy_milk.jpg?v=20261217_6"),
    # Staples & Household
    (("aashirvaad", "atta"), "/static/images/products/aashirvaad_atta.jpg?v=20261217_6"),
    (("fortune", "mustard"), "/static/images/products/fortune_mustard.jpg?v=20261217_6"),
    (("fortune", "sunlite"), "/static/images/products/fortune_sunlite.jpg?v=20261217_6"),
    (("india gate",), "/static/images/products/india_gate.jpg?v=20261217_6"),
    (("tata salt",), "/static/images/products/tata_salt.jpg?v=20261217_6"),
    (("tata tea", "premium"), "/static/images/products/tata_tea.jpg?v=20261217_6"),
    (("nescafe",), "/static/images/products/nescafe.jpg?v=20261217_6"),
    (("toor dal",), "/static/images/products/toor_dal.jpg?v=20261217_6"),
    (("surf excel",), "/static/images/products/surf_excel.jpg?v=20261217_6"),
    (("vim", "liquid"), "/static/images/products/vim_liquid.jpg?v=20261217_6"),
    (("vim", "gel"), "/static/images/products/vim_liquid.jpg?v=20261217_6"),
    (("harpic", "total clean"), "/static/images/products/harpic.jpg?v=20261217_6"),
    (("lizol", "citrus"), "/static/images/products/lizol.jpg?v=20261217_6"),
    (("dettol", "antiseptic"), "/static/images/products/dettol_liquid.jpg?v=20261217_6"),
    (("dettol", "original", "soap"), "/static/images/products/dettol_soap.jpg?v=20261217_6"),
    (("lifebuoy",), "/static/images/products/lifebuoy.jpg?v=20261217_6"),
    (("colgate",), "/static/images/products/colgate.jpg?v=20261217_6"),
]

CATEGORY_ICON_HINTS: List[Tuple[Tuple[str, ...], str]] = [
    (("milk", "dairy", "curd", "dahi", "paneer", "butter", "cheese"), "🥛"),
    (("bread", "pav", "bun", "bakery"), "🍞"),
    (("breakfast", "cereal", "oats", "cornflake", "muesli", "poha", "dalia"), "🥣"),
    (("tea", "coffee", "chai"), "☕"),
    (("oil", "ghee"), "🫒"),
    (("spice", "masala", "mirch", "haldi"), "🌶️"),
    (("sauce", "ketchup", "jam", "mayo", "vinegar", "syrup"), "🍅"),
    (("dry fruit", "nut", "cashew", "walnut", "dates", "anjeer"), "🥜"),
    (("noodle", "pasta", "soup", "vermicelli", "maggi"), "🍜"),
    (("biscuit", "cookie", "rusk", "cake", "khari"), "🍪"),
    (("namkeen", "haldiram", "bhujia", "snack", "chips"), "🥨"),
    (("chocolate", "sweet", "candy", "gum", "mithai"), "🍫"),
    (("drink", "juice", "soda", "water", "cold", "beverage"), "🥤"),
    (("personal care", "shampoo", "hair", "bath", "soap", "handwash"), "🧴"),
    (("clean", "laundry", "detergent", "dishwash", "household"), "🧼"),
    (("staple", "atta", "rice", "dal", "besan", "sugar", "salt"), "🌾"),
    (("pooja", "agarbatti", "diya"), "🪔"),
    (("fruit", "veg", "fresh"), "🥬"),
    (("egg",), "🥚"),
]

PREFERRED_CATEGORY_ORDER: Dict[str, int] = {
    "Milk & Dairy": 1,
    "Bread & Bakery": 2,
    "Breakfast & Cereals": 3,
    "Tea & Coffee": 4,
    "Atta, Dal & Daily Staples": 5,
    "Cooking Oil & Ghee": 6,
    "Spices & Masalas": 7,
    "Sauces, Ketchup & Jam": 8,
    "Dry Fruits & Nuts": 9,
    "Noodles, Pasta & Soups": 10,
    "Biscuits, Rusk & Cakes": 11,
    "Namkeen, Chips & Snacks": 12,
    "Chocolates, Candies & Gum": 13,
    "Cold Drinks & Juices": 14,
    "Soap, Shampoo & Personal Care": 15,
    "Home Cleaning & Laundry": 16,
}

LEGACY_RAW_CATEGORIES = {
    "",
    "general",
    "milk",
    "dairy products & eggs",
    "dairy products and eggs",
    "bread & pav",
    "soft drinks",
    "noodles",
    "namkeen & chips",
    "biscuits, cakes & cookies",
    "candies and chocolates",
    "daily staples",
}


def auto_categorize_product(name: str, raw_category: str = "") -> str:
    """Assign an intuitive, age-friendly grocery category when sheet Category is blank or legacy."""
    raw = (raw_category or "").strip()
    low_c = raw.lower()
    if raw and low_c not in LEGACY_RAW_CATEGORIES:
        return raw

    n = (name or "").strip().lower()

    def has(*words: str) -> bool:
        return any(re.search(r"\b" + re.escape(w) + r"\b", n) for w in words)

    # 1. Personal Care (before spices/haldi & milk cream)
    if (
        has(
            "soap", "hand wash", "handwash", "antiseptic", "body wash", "shampoo",
            "hair oil", "hair & care", "coconut oil", "almond drops", "dettol icy cool",
            "godrej no. 1", "cinthol", "pears", "dove syrum", "toothpaste", "colgate",
        )
        or "tresemm" in n
    ):
        return "Soap, Shampoo & Personal Care"

    # 2. Home Cleaning & Laundry
    if has(
        "lizol", "colin", "harpic", "swilo", "neo", "cleanzo", "gainda", "ezee",
        "godrej fab", "vim", "pitambari", "dishwash", "dish wash", "dishwal",
        "vanish", "comfort", "fena", "rin bar", "tide", "surf excel",
    ):
        return "Home Cleaning & Laundry"

    # 3. Cooking Oil & Ghee
    if has("ghee", "mustard oil", "cooking oil", "refined oil", "sunlite", "soya oil"):
        return "Cooking Oil & Ghee"

    # 4. Tea & Coffee (specific tea brands checked before milk 'taaza')
    if (
        has("nescafe", "coffee", "red label", "wagh bakri", "brooke bond taaza", "taj mahal", "tata tea", "tata agni", "city gold")
        or (has("tea") and "green tea" not in n)
    ):
        return "Tea & Coffee"

    # 5. Chocolates, Candies & Gum (before biscuits 'oreo' & dairy 'milk', after syrups)
    if has("syrup"):
        return "Sauces, Ketchup & Jam"
    if (
        "candies" in low_c
        or "chocolate" in low_c
        or has(
            "chocolate", "chocolates", "dairy milk", "milky bar", "kitkat", "snickers",
            "munch", "perk", "kinder", "gems", "celebrations", "skittles", "mentos",
            "orbit", "happydent", "centre fresh", "creme wafers",
        )
    ):
        return "Chocolates, Candies & Gum"

    # 6. Biscuits, Rusk & Cakes (before oats/butter/jam/atta/cashew)
    if (
        "biscuits" in low_c
        or "cakes" in low_c
        or "cookies" in low_c
        or has(
            "biscuit", "biscuits", "cookie", "cookies", "rusk", "khari", "chai puri",
            "fan puff", "chocopie", "crem-bite", "bourbon", "good day", "jim jam",
            "marie gold", "nice time", "nutri choice", "pure magic", "roll yo",
            "cadbury oreo", "50-50", "cheeze dipped", "20-20", "crackjack", "krackjack",
            "parle g", "monaco", "butterlite", "dark fantasy", "gobbles", "cake layerz",
            "donut cake", "teddy buddy", "choco star", "navjams",
        )
        or "britannia tiger" in n
    ):
        return "Biscuits, Rusk & Cakes"

    # 7. Noodles, Pasta & Soups (before haldiram/namkeen for Haldiram Delista Macaroni)
    if (
        "noodles" in low_c
        or has(
            "noodles", "top ramen", "wai wai", "yippee", "pasta", "pazzta", "macroni",
            "macaroni", "vermicelli", "seviyan", "soup", "lemon coriander",
        )
        or "maggi 2 min" in n
        or "maggi veg atta" in n
    ):
        return "Noodles, Pasta & Soups"

    # 8. Namkeen, Chips & Snacks
    if (
        "namkeen" in low_c
        or "chips" in low_c
        or has(
            "haldiram", "jabsons", "namkeen", "bhujia", "mixture", "sev", "boondi",
            "bhelpuri", "bhel", "gathiya", "chiwda", "soysticx", "punjabi tadka",
            "nut rushers", "nut cracker", "chana cracker", "chana jor garam", "kurkure",
            "lays", "lay's",
        )
    ):
        return "Namkeen, Chips & Snacks"

    # 9. Spices & Masalas (after atta check for Masala Missi Roti Atta, before Pav/Paneer)
    if not has("atta", "oats") and (
        has(
            "mdh", "everest", "chukde", "jmc", "masala", "mirch", "black pepper",
            "haldi", "chilli powder", "ginger powder", "white til", "peri peri",
            "sprinkler table salt",
        )
        or "maggi masala" in n
    ):
        return "Spices & Masalas"

    # 10. Bread & Bakery (before Milk so English Oven Milk Bread goes here)
    if "bread" in low_c or has("bread", "pav", "kulcha", "pizza base", "burger bun", "fruit bun"):
        return "Bread & Bakery"

    # 11. Milk & Dairy
    if "milk" == low_c or "dairy" in low_c or has("milk", "yakult", "dahi", "paneer", "butter", "cheese", "chach", "buttermilk"):
        return "Milk & Dairy"

    # 12. Breakfast & Cereals
    if has("cornflakes", "corn flakes", "muesli", "chocos", "oats", "poha", "dalia"):
        return "Breakfast & Cereals"

    # 13. Sauces, Ketchup & Jam
    if has("ketchup", "jam", "mayonnaise", "sauce", "vinegar", "tomato puree", "syrup"):
        return "Sauces, Ketchup & Jam"

    # 14. Dry Fruits & Nuts
    if has("anjeer", "dry figs", "walnuts", "cashew", "dates", "badam", "almond") or "moon feat peanuts" in n or "moon feast peanuts" in n:
        return "Dry Fruits & Nuts"

    # 15. Cold Drinks & Juices
    if "soft drinks" in low_c or has("coca-cola", "coke", "pepsi", "sprite", "fanta", "thums up", "frooti", "maaza", "limca", "mirinda", "lahori", "sting", "campa", "kesar badam", "bisleri", "kinley", "red bull"):
        return "Cold Drinks & Juices"

    # 16. Atta, Dal & Daily Staples
    if "daily staples" in low_c or has(
        "besan", "sooji", "maida", "atta", "tawa chilla", "soya", "dal", "chana",
        "rajma", "kabuli", "chola", "moong", "masoor", "urad", "sugar", "khaand",
        "nariyal boora", "salt", "baking powder", "custard", "corn starch", "rice",
    ):
        return "Atta, Dal & Daily Staples"

    return raw or "Atta, Dal & Daily Staples"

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


VERIFIED_IMAGES_FILE = os.path.join(db.BASE_DIR, "verified_product_images.json")
_VERIFIED_IMAGE_MAP: Optional[Dict[str, str]] = None

_BAD_IMAGE_SUBSTRS = (
    "81gansukp3l",
    "712b3y+jkql",
    "a1ocudrchil",
    "aplus-media",
    "encrypted-tbn",
    "logo",
    "banner",
    "placeholder",
    "sprite",
    "favicon",
)


def _get_verified_image_map() -> Dict[str, str]:
    global _VERIFIED_IMAGE_MAP
    if _VERIFIED_IMAGE_MAP is None:
        try:
            with open(VERIFIED_IMAGES_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
            _VERIFIED_IMAGE_MAP = {
                str(k).strip().lower(): str(v).strip()
                for k, v in raw.items()
                if str(v).strip()
            }
        except Exception:
            _VERIFIED_IMAGE_MAP = {}
    return _VERIFIED_IMAGE_MAP


def lookup_verified_image(product_name: str) -> str:
    return _get_verified_image_map().get((product_name or "").strip().lower(), "")


def _is_usable_image_url(url: str) -> bool:
    u = (url or "").strip().lower()
    if not u:
        return False
    return not any(b in u for b in _BAD_IMAGE_SUBSTRS)


def match_local_studio_image(product_name: str, unit: str = "") -> str:
    hay = f"{product_name} {unit}".lower()
    for tokens, rel_url in LOCAL_STUDIO_IMAGE_RULES:
        if all(re.search(r"\b" + re.escape(t) + r"\b", hay) for t in tokens):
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


def _token_overlap_ok(query_name: str, candidate_text: str) -> bool:
    stop = {"pack", "of", "pcs", "pc", "and", "with", "the", "for", "buy", "get", "free", "in", "n"}
    q_toks = {t for t in re.findall(r"[a-z0-9]+", query_name.lower()) if len(t) >= 2 and t not in stop}
    c_toks = set(re.findall(r"[a-z0-9]+", (candidate_text or "").lower()))
    if not q_toks:
        return False
    ov = len(q_toks & c_toks)
    needed = 1 if len(q_toks) == 1 else max(2, int(len(q_toks) * 0.5))
    return ov >= needed


def _auto_fetch_online_packshot(product_name: str, unit: str = "") -> str:
    """Fallback online product packshot finder for newly added sheet items."""
    clean_name = _clean_search_name(product_name)
    cache_key = clean_name.lower()
    if cache_key in _online_image_cache and _online_image_cache[cache_key]:
        return _online_image_cache[cache_key]

    headers = {
        "User-Agent": "GurujiSuperstore/1.0 (+https://gurujisuperstore.onrender.com)"
    }

    # 1. OpenFoodFacts product search with product-title overlap check
    for host in ("in.openfoodfacts.org", "world.openfoodfacts.org"):
        try:
            off_url = (
                f"https://{host}/cgi/search.pl?"
                + urllib.parse.urlencode(
                    {
                        "search_terms": clean_name,
                        "search_simple": 1,
                        "action": "process",
                        "json": 1,
                        "page_size": 8,
                    }
                )
            )
            r = requests.get(off_url, headers=headers, timeout=6)
            if r.status_code == 200 and r.text.lstrip().startswith("{"):
                prods = r.json().get("products") or []
                for p in prods:
                    cand_text = f"{p.get('brands', '')} {p.get('product_name', '')}"
                    if not _token_overlap_ok(clean_name, cand_text):
                        continue
                    img = (
                        p.get("image_front_url")
                        or p.get("image_front_small_url")
                        or p.get("image_url")
                    )
                    if img and img.startswith("http") and _is_usable_image_url(img):
                        _online_image_cache[cache_key] = img
                        return img
        except Exception:
            pass

    # 2. Clean Indian grocery CDN search fallback with title metadata verification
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
                "jiomartjcp.com",
                "m.media-amazon.com",
                "rukminim",
                "bigbasket.com",
            )
            import html as _html

            for raw_m in re.findall(r'\bm="(\{[^"]+\})"', r2.text):
                try:
                    meta = json.loads(_html.unescape(raw_m))
                except Exception:
                    continue
                candidate = (meta.get("murl") or "").strip()
                title = f"{meta.get('t', '')} {meta.get('purl', '')}"
                if (
                    candidate.startswith("http")
                    and any(cdn in candidate.lower() for cdn in trusted_cdns)
                    and _is_usable_image_url(candidate)
                    and _token_overlap_ok(clean_name, title)
                ):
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

        raw_category = (row_map.get("category") or row_map.get("cat") or "").strip()
        category = auto_categorize_product(name, raw_category)
        cat_icon_explicit = (row_map.get("category icon") or row_map.get("icon") or "").strip()
        if category not in seen_cats:
            sort_val = PREFERRED_CATEGORY_ORDER.get(category, 100 + cat_seq)
            seen_cats[category] = (suggest_category_icon(category, cat_icon_explicit), sort_val)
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


_backfill_lock = threading.Lock()
_backfill_active = False


def _schedule_image_backfill(missing_items: List[Tuple[str, str]]) -> None:
    """Resolve missing online product packshots in background without stalling sheet sync."""
    global _backfill_active
    if not missing_items:
        return
    with _backfill_lock:
        if _backfill_active:
            return
        _backfill_active = True

    unique_pairs: List[Tuple[str, str]] = []
    seen = set()
    for pname, punit in missing_items:
        key = (pname.strip().lower(), punit.strip().lower())
        if key not in seen:
            seen.add(key)
            unique_pairs.append((pname, punit))

    def _worker() -> None:
        global _backfill_active
        try:
            resolved: List[Tuple[str, str, str]] = []

            def _fetch_one(item: Tuple[str, str]) -> Optional[Tuple[str, str, str]]:
                pname, punit = item
                url = _auto_fetch_online_packshot(pname, punit)
                if url:
                    return (url, pname.strip().lower(), punit.strip().lower())
                return None

            with ThreadPoolExecutor(max_workers=8) as pool:
                for res in pool.map(_fetch_one, unique_pairs):
                    if res:
                        resolved.append(res)

            for idx in range(0, len(resolved), 25):
                batch = resolved[idx : idx + 25]
                conn_b = db.get_db()
                cur_b = conn_b.cursor()
                try:
                    cur_b.executemany(
                        """
                        UPDATE products
                        SET image_url = ?
                        WHERE LOWER(TRIM(name)) = ?
                          AND LOWER(TRIM(unit)) = ?
                          AND COALESCE(TRIM(image_url), '') = ''
                        """,
                        batch,
                    )
                    conn_b.commit()
                except Exception:
                    conn_b.rollback()
                finally:
                    conn_b.close()
        finally:
            with _backfill_lock:
                _backfill_active = False

    threading.Thread(target=_worker, daemon=True, name="sheet-img-backfill").start()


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

        # Resolve instant images outside the DB transaction; queue unpictured rows for background packshot fetch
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
        missing_image_items: List[Tuple[str, str]] = []
        for p in parsed_products:
            k = (p["name"].strip().lower(), p["unit"].strip().lower())
            if k in resolved_imgs:
                continue
            if p["explicit_image_url"] and _is_usable_image_url(p["explicit_image_url"]):
                resolved_imgs[k] = p["explicit_image_url"]
                continue
            verified_img = lookup_verified_image(p["name"])
            if verified_img:
                resolved_imgs[k] = verified_img
                continue
            local_img = match_local_studio_image(p["name"], p["unit"])
            if local_img:
                resolved_imgs[k] = local_img
                continue
            prev_list = existing_by_key.get(k) or []
            prev_img = next(
                (
                    (item.get("image_url") or "").strip()
                    for item in prev_list
                    if _is_usable_image_url(item.get("image_url") or "")
                ),
                "",
            )
            if prev_img:
                resolved_imgs[k] = prev_img
                continue
            cached_img = _online_image_cache.get(_clean_search_name(p["name"]).lower(), "")
            if cached_img and _is_usable_image_url(cached_img):
                resolved_imgs[k] = cached_img
                continue
            resolved_imgs[k] = ""
            missing_image_items.append((p["name"], p["unit"]))

        # Apply fast batched diff into active database (Neon Postgres / SQLite)
        conn = db.get_db()
        cur = conn.cursor()
        try:
            sheet_cat_names = set()
            cat_updates = []
            cat_inserts = []
            for cname, default_icon, sort_order in parsed_categories:
                sheet_cat_names.add(cname)
                if cname in existing_cats:
                    cat_updates.append((default_icon, sort_order, existing_cats[cname]["id"]))
                else:
                    cat_inserts.append((cname, default_icon, sort_order, now_str))

            if cat_updates:
                cur.executemany(
                    "UPDATE categories SET icon = ?, sort_order = ?, is_active = 1 WHERE id = ?",
                    cat_updates,
                )
            if cat_inserts:
                cur.executemany(
                    """
                    INSERT INTO categories (name, icon, sort_order, is_active, created_at)
                    VALUES (?, ?, ?, 1, ?)
                    """,
                    cat_inserts,
                )

            cat_deletes = [(old_cat["id"],) for old_cname, old_cat in existing_cats.items() if old_cname not in sheet_cat_names]
            if cat_deletes:
                cur.executemany("DELETE FROM categories WHERE id = ?", cat_deletes)

            matched_ids = set()
            prod_updates = []
            prod_inserts = []
            for p in parsed_products:
                k = (p["name"].strip().lower(), p["unit"].strip().lower())
                explicit_ok = p["explicit_image_url"] if _is_usable_image_url(p["explicit_image_url"]) else ""
                img_url = explicit_ok or resolved_imgs.get(k, "")
                existing_list = existing_by_key.get(k) or []
                existing = existing_list.pop(0) if existing_list else None
                if existing:
                    pid = existing["id"]
                    matched_ids.add(pid)
                    prod_updates.append(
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
                        )
                    )
                else:
                    prod_inserts.append(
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
                        )
                    )

            if prod_updates:
                cur.executemany(
                    """
                    UPDATE products
                    SET name = ?, category = ?, unit = ?, price = ?, mrp = ?,
                        image_url = ?, is_available = ?, stock_quantity = ?,
                        featured = ?, barcode = ?
                    WHERE id = ?
                    """,
                    prod_updates,
                )
            if prod_inserts:
                cur.executemany(
                    """
                    INSERT INTO products (name, category, unit, price, mrp, image_url, is_available, stock_quantity, featured, barcode)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    prod_inserts,
                )

            prod_deletes = [(r["id"],) for r in existing_rows if r["id"] not in matched_ids]
            if prod_deletes:
                cur.executemany("DELETE FROM products WHERE id = ?", prod_deletes)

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
        _schedule_image_backfill(missing_image_items)
        return {**get_sync_status(), "changed": True}


def maybe_sync_if_stale(max_age_seconds: int = 12) -> Optional[Dict[str, Any]]:
    if time.time() - _last_check_ts < max_age_seconds:
        return None
    return sync_from_google_sheet(force=False)

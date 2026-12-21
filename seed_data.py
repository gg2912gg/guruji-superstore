from database import (
    init_db, get_db, add_society, insert_setting_if_missing,
    set_delivery_tiers, add_banner, add_product, add_category, ensure_category_exists
)

DEFAULT_CATEGORIES = []

# Fortunate Prime, Fortune Residency, and Others option
INITIAL_SOCIETIES = [
    ("Fortunate Prime", 0),
    ("Fortune Residency", 0),
    ("Others", 0),
]

DEFAULT_DELIVERY_TIERS = [
    {"min_cart": 0, "max_cart": 99, "fee": 15.0, "label": "₹15 Delivery Fee (Small Cart)"},
    {"min_cart": 100, "max_cart": 199, "fee": 10.0, "label": "₹10 Delivery Fee"},
    {"min_cart": 200, "max_cart": 999999, "fee": 0.0, "label": "FREE Delivery (Above ₹200)"}
]

# Merchant starts clean and adds coupons manually in Admin
DEFAULT_COUPONS = []

DEFAULT_BANNERS = [
    {
        "title": "NO MINIMUM ORDER VALUE",
        "subtitle": "Order even 1 single item! No minimum cart limit.",
        "image_url": "/static/images/banners/banner-1.png",
        "badge_text": "NO MIN ORDER",
        "link_url": "#products-container",
        "sort_order": 1,
        "is_active": 1,
    },
    {
        "title": "₹0 HANDLING CHARGE",
        "subtitle": "No hidden charges, surge fees, or packing fees.",
        "image_url": "/static/images/banners/banner-2.png",
        "badge_text": "₹0 HANDLING",
        "link_url": "#products-container",
        "sort_order": 2,
        "is_active": 1,
    },
    {
        "title": "FORTUNATE PRIME & FORTUNE RESIDENCY",
        "subtitle": "Instant Delivery directly to your flat or WhatsApp +91-7835872248",
        "image_url": "/static/images/banners/banner-3.png?v=20261221_2",
        "badge_text": "INSTANT DELIVERY",
        "link_url": "https://wa.me/917835872248",
        "sort_order": 3,
        "is_active": 1,
    },
]

# Merchant starts clean with fresh listings via Admin / Barcode Scanner
INITIAL_PRODUCTS = []

BUCKET_PRESETS = {
    "morning_dairy": {
        "title": "🥛 Morning Breakfast & Dairy Bucket",
        "description": "Essential morning rush: Milk, Curd, Bread, Butter & Eggs",
        "items": [
            {"name": "Amul Taaza Toned Milk", "category": "Dairy, Bread & Eggs", "unit": "500 ml", "price": 27.0, "mrp": 27.0, "stock_quantity": 40, "image_url": "https://images.unsplash.com/photo-1550583724-b2692b85b150?w=300&auto=format&fit=crop&q=80"},
            {"name": "Amul Gold Full Cream Milk", "category": "Dairy, Bread & Eggs", "unit": "500 ml", "price": 33.0, "mrp": 33.0, "stock_quantity": 40, "image_url": "https://images.unsplash.com/photo-1563636619-e9143da7973b?w=300&auto=format&fit=crop&q=80"},
            {"name": "Mother Dairy Dahi Cup", "category": "Dairy, Bread & Eggs", "unit": "400 g", "price": 35.0, "mrp": 35.0, "stock_quantity": 25, "image_url": "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=300&auto=format&fit=crop&q=80"},
            {"name": "Harvest Gold White Bread", "category": "Dairy, Bread & Eggs", "unit": "400 g", "price": 30.0, "mrp": 30.0, "stock_quantity": 20, "image_url": "https://images.unsplash.com/photo-1509440159596-0249088772ff?w=300&auto=format&fit=crop&q=80"},
            {"name": "Fresh Farm Eggs (6 pcs)", "category": "Dairy, Bread & Eggs", "unit": "6 pcs", "price": 45.0, "mrp": 50.0, "stock_quantity": 30, "image_url": "https://images.unsplash.com/photo-1582722872445-44dc5f7e3c8f?w=300&auto=format&fit=crop&q=80"},
            {"name": "Amul Butter 100g", "category": "Dairy, Bread & Eggs", "unit": "100 g", "price": 58.0, "mrp": 60.0, "stock_quantity": 20, "image_url": "https://images.unsplash.com/photo-1589985270826-4b7bb135bc9d?w=300&auto=format&fit=crop&q=80"}
        ]
    },
    "chai_nashta": {
        "title": "☕ Evening Chai & Snacks Bucket",
        "description": "Biscuits, Namkeen, Rusk, Maggi and Tea for society evening cravings",
        "items": [
            {"name": "Tata Tea Gold 250g", "category": "Cold Drinks & Instant Mix", "unit": "250 g", "price": 140.0, "mrp": 155.0, "stock_quantity": 20, "image_url": "https://images.unsplash.com/photo-1576092768241-dec231879fc3?w=300&auto=format&fit=crop&q=80"},
            {"name": "Parle-G Family Pack", "category": "Biscuits & Munchies", "unit": "250 g", "price": 25.0, "mrp": 25.0, "stock_quantity": 40, "image_url": "https://images.unsplash.com/photo-1558961363-fa8fdf82db35?w=300&auto=format&fit=crop&q=80"},
            {"name": "Good Day Cashew Cookies", "category": "Biscuits & Munchies", "unit": "200 g", "price": 40.0, "mrp": 45.0, "stock_quantity": 30, "image_url": "https://images.unsplash.com/photo-1499636136210-6f4ee915583e?w=300&auto=format&fit=crop&q=80"},
            {"name": "Maggi 2-Min Noodles (Pack of 4)", "category": "Biscuits & Munchies", "unit": "4-pack", "price": 56.0, "mrp": 60.0, "stock_quantity": 35, "image_url": "https://images.unsplash.com/photo-1612927601601-6638404737ce?w=300&auto=format&fit=crop&q=80"},
            {"name": "Haldiram Aloo Bhujia", "category": "Biscuits & Munchies", "unit": "200 g", "price": 55.0, "mrp": 60.0, "stock_quantity": 25, "image_url": "https://images.unsplash.com/photo-1601050690597-df0568f70950?w=300&auto=format&fit=crop&q=80"},
            {"name": "Lay's Magic Masala Chips", "category": "Biscuits & Munchies", "unit": "50 g", "price": 20.0, "mrp": 20.0, "stock_quantity": 40, "image_url": "https://images.unsplash.com/photo-1566478989037-eec170784d0b?w=300&auto=format&fit=crop&q=80"}
        ]
    },
    "pooja_daily": {
        "title": "🪔 Daily Mandir / Pooja Bucket",
        "description": "Agarbatti, Pure Kapoor, Cotton Wicks and Matchbox",
        "items": [
            {"name": "Mangaldeep Sandal Agarbatti", "category": "Pooja Needs & Spices", "unit": "40 sticks", "price": 30.0, "mrp": 30.0, "stock_quantity": 30, "image_url": "https://images.unsplash.com/photo-1608571423902-eed4a5ad8108?w=300&auto=format&fit=crop&q=80"},
            {"name": "Bhimseni Pure Camphor 50g", "category": "Pooja Needs & Spices", "unit": "50 g", "price": 60.0, "mrp": 70.0, "stock_quantity": 25, "image_url": "https://images.unsplash.com/photo-1608571423902-eed4a5ad8108?w=300&auto=format&fit=crop&q=80"},
            {"name": "Cotton Diya Wicks (Phool Batti)", "category": "Pooja Needs & Spices", "unit": "100 pcs", "price": 25.0, "mrp": 30.0, "stock_quantity": 40, "image_url": "https://images.unsplash.com/photo-1602523961358-f9f03dd557db?w=300&auto=format&fit=crop&q=80"}
        ]
    },
    "kitchen_cleaning": {
        "title": "🧼 Emergency Kitchen & Cleaning Bucket",
        "description": "Vim, Surf, Harpic, and Garbage Bags for urgent house needs",
        "items": [
            {"name": "Vim Dishwash Bar 3-in-1", "category": "Cleaning & Household", "unit": "3 bars", "price": 35.0, "mrp": 40.0, "stock_quantity": 30, "image_url": "https://images.unsplash.com/photo-1585421514738-01798e348b17?w=300&auto=format&fit=crop&q=80"},
            {"name": "Surf Excel Easy Wash 1kg", "category": "Cleaning & Household", "unit": "1 kg", "price": 140.0, "mrp": 150.0, "stock_quantity": 25, "image_url": "https://images.unsplash.com/photo-1610557892470-55d9e80c0bce?w=300&auto=format&fit=crop&q=80"},
            {"name": "Harpic Toilet Cleaner 500ml", "category": "Cleaning & Household", "unit": "500 ml", "price": 99.0, "mrp": 105.0, "stock_quantity": 20, "image_url": "https://images.unsplash.com/photo-1584813470613-5b1c1cad3d69?w=300&auto=format&fit=crop&q=80"},
            {"name": "Garbage Bags Medium Roll", "category": "Cleaning & Household", "unit": "30 bags", "price": 85.0, "mrp": 100.0, "stock_quantity": 25, "image_url": "https://images.unsplash.com/photo-1607613009820-a29f7bb81c04?w=300&auto=format&fit=crop&q=80"}
        ]
    }
}

def seed():
    init_db()
    conn = get_db()
    cursor = conn.cursor()
    
    # Fix legacy 'Fortune Prime' spelling -> 'Fortunate Prime' if already seeded
    cursor.execute("SELECT id FROM societies WHERE name = 'Fortunate Prime'")
    has_fortunate = cursor.fetchone()
    if has_fortunate:
        cursor.execute("DELETE FROM societies WHERE name = 'Fortune Prime'")
    else:
        cursor.execute("UPDATE societies SET name = 'Fortunate Prime' WHERE name = 'Fortune Prime'")

    cursor.execute(
        "UPDATE store_settings SET value = REPLACE(value, 'Fortune Prime', 'Fortunate Prime') "
        "WHERE key = 'delivery_area' AND value LIKE '%Fortune Prime%'"
    )
    cursor.execute(
        "UPDATE banners SET title = REPLACE(title, 'FORTUNE PRIME', 'FORTUNATE PRIME') "
        "WHERE title LIKE '%FORTUNE PRIME%'"
    )
    conn.commit()

    # 1. Seed Societies only if table is empty (preserve admin customizations)
    cursor.execute("SELECT COUNT(*) as count FROM societies")
    soc_count = cursor.fetchone()['count']
    conn.close()

    if soc_count == 0:
        for soc_name, mins in INITIAL_SOCIETIES:
            add_society(soc_name, mins)
        
    # 2. Seed Store Settings only if missing (preserve admin updates)
    default_settings = {
        "store_name": "Guruji Superstore",
        "store_tagline": "NO MINIMUM ORDER VALUE • ₹0 Handling Charge • Instant Delivery",
        "store_open": "1",
        "min_order_value": "0",
        "store_phone": "+91-7835872248",
        "whatsapp_number": "917835872248",
        "delivery_area": "Fortunate Prime, Fortune Residency & Nearby, Rajnagar Extension",
        "delivery_eta": "Instant Delivery",
        "admin_pin": "2607",
        "google_sheet_url": "https://docs.google.com/spreadsheets/d/10LJEhHJc1agKPYHP5uJgPkxEA4NGIvf8Z5a80Eh0Jjg/edit?usp=sharing",
        "ntfy_topic": "guruji-superstore-orders-7835872248",
        "whatsapp_provider": "textmebot",
        "callmebot_phone": "917835872248",
        "callmebot_apikey": "",
        "textmebot_apikey": "",
        "greenapi_instance_id": "",
        "greenapi_token": "",
        "telegram_bot_token": "",
        "telegram_chat_id": ""
    }
    for k, v in default_settings.items():
        insert_setting_if_missing(k, v)
        
    # 3. Seed Delivery Tiers
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as count FROM delivery_tiers")
    tiers_count = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) as count FROM banners")
    banners_count = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) as count FROM products")
    prods_count = cursor.fetchone()['count']
    cursor.execute("SELECT COUNT(*) as count FROM categories")
    cats_count = cursor.fetchone()['count']
    conn.close()
    if tiers_count == 0:
        set_delivery_tiers(DEFAULT_DELIVERY_TIERS)
    if banners_count == 0:
        for b in DEFAULT_BANNERS:
            add_banner(b)
    if cats_count == 0:
        for cname, cicon, corder in DEFAULT_CATEGORIES:
            add_category(cname, cicon, corder, 1)
    if prods_count == 0:
        conn_seed = get_db()
        cur_seed = conn_seed.cursor()
        for p in INITIAL_PRODUCTS:
            cat_name = (p.get("category") or "Daily Staples, Oil & Tea").strip()
            cur_seed.execute("""
                INSERT INTO products (name, category, unit, price, mrp, image_url, is_available, stock_quantity, featured, barcode)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                p["name"],
                cat_name,
                p.get("unit", "1 unit"),
                float(p["price"]),
                float(p.get("mrp", p["price"])),
                p.get("image_url", ""),
                int(p.get("is_available", 1)),
                int(p.get("stock_quantity", 50)),
                int(p.get("featured", 0)),
                (p.get("barcode") or "").strip()
            ))
        conn_seed.commit()
        conn_seed.close()
        for cat_name in {p.get("category", "").strip() for p in INITIAL_PRODUCTS if p.get("category", "").strip()}:
            ensure_category_exists(cat_name)
    else:
        # Ensure all categories present in existing products are registered in categories table
        conn2 = get_db()
        cur2 = conn2.cursor()
        cur2.execute("SELECT DISTINCT category FROM products WHERE TRIM(category) != ''")
        cat_rows = cur2.fetchall()
        conn2.close()
        for row in cat_rows:
            ensure_category_exists(row["category"])

if __name__ == "__main__":
    seed()
    print("Database seeding completed for Guruji Superstore (Fortunate Prime, Fortune Residency & Others).")

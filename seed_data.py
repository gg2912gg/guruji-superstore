from database import (
    init_db, get_db, add_society, insert_setting_if_missing,
    set_delivery_tiers, add_banner, add_product, add_category, ensure_category_exists
)

DEFAULT_CATEGORIES = [
    ("Haldiram's Namkeen", "🥨", 1),
    ("Cold Drinks & Juices", "🥤", 2),
    ("Dairy & Bread", "🥛", 3),
    ("Biscuits, Chips & Noodles", "🍪", 4),
    ("Daily Staples, Oil & Tea", "🌾", 5),
    ("Cleaning & Personal Care", "🧼", 6),
    ("Pooja Needs & Spices", "🪔", 7),
]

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
        "subtitle": "Instant Delivery directly to your flat or WhatsApp +91-9717812829",
        "image_url": "/static/images/banners/banner-3.png",
        "badge_text": "INSTANT DELIVERY",
        "link_url": "https://wa.me/919717812829",
        "sort_order": 3,
        "is_active": 1,
    },
]

# Merchant starts clean with fresh listings via Admin / Barcode Scanner
INITIAL_PRODUCTS = [
    {
        "name": "Haldiram's All In One",
        "category": "Haldiram's Namkeen",
        "unit": "40 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/haldiram_all_in_one.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's All In One",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/haldiram_all_in_one.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's All In One",
        "category": "Haldiram's Namkeen",
        "unit": "400 g",
        "price": 120.0,
        "mrp": 120.0,
        "image_url": "/static/images/products/haldiram_all_in_one.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's All In One",
        "category": "Haldiram's Namkeen",
        "unit": "1 kg",
        "price": 290.0,
        "mrp": 290.0,
        "image_url": "/static/images/products/haldiram_all_in_one.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Aloo Bhujia",
        "category": "Haldiram's Namkeen",
        "unit": "40 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/haldiram_aloo_bhujia.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Aloo Bhujia",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/haldiram_aloo_bhujia.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Aloo Bhujia",
        "category": "Haldiram's Namkeen",
        "unit": "400 g",
        "price": 109.0,
        "mrp": 109.0,
        "image_url": "/static/images/products/haldiram_aloo_bhujia.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Aloo Bhujia",
        "category": "Haldiram's Namkeen",
        "unit": "1 kg",
        "price": 250.0,
        "mrp": 250.0,
        "image_url": "/static/images/products/haldiram_aloo_bhujia.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Aloo Lachha",
        "category": "Haldiram's Namkeen",
        "unit": "100 g",
        "price": 30.0,
        "mrp": 30.0,
        "image_url": "/static/images/products/haldiram_aloo_lachha.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Bhel Puri",
        "category": "Haldiram's Namkeen",
        "unit": "270 g",
        "price": 75.0,
        "mrp": 75.0,
        "image_url": "/static/images/products/haldiram_bhel_puri.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Bhel Puri",
        "category": "Haldiram's Namkeen",
        "unit": "540 g",
        "price": 125.0,
        "mrp": 125.0,
        "image_url": "/static/images/products/haldiram_bhel_puri.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Bhujia Sev",
        "category": "Haldiram's Namkeen",
        "unit": "40 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/haldiram_bhujia_sev.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Bhujia Sev",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/haldiram_bhujia_sev.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Bhujia Sev",
        "category": "Haldiram's Namkeen",
        "unit": "400 g",
        "price": 120.0,
        "mrp": 120.0,
        "image_url": "/static/images/products/haldiram_bhujia_sev.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Bhujia Sev",
        "category": "Haldiram's Namkeen",
        "unit": "600 g",
        "price": 215.0,
        "mrp": 215.0,
        "image_url": "/static/images/products/haldiram_bhujia_sev.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Bhujia Sev",
        "category": "Haldiram's Namkeen",
        "unit": "1 kg",
        "price": 299.0,
        "mrp": 299.0,
        "image_url": "/static/images/products/haldiram_bhujia_sev.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Bikaneri Bhujia",
        "category": "Haldiram's Namkeen",
        "unit": "150 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/haldiram_bikaneri_bhujia.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Boondi",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 55.0,
        "mrp": 55.0,
        "image_url": "/static/images/products/haldiram_boondi.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Boondi Bhujia",
        "category": "Haldiram's Namkeen",
        "unit": "150 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/haldiram_boondi_bhujia.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Chai Puri",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 80.0,
        "mrp": 80.0,
        "image_url": "/static/images/products/haldiram_chai_puri.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Chana Jor Garam",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 50.0,
        "mrp": 50.0,
        "image_url": "/static/images/products/haldiram_chana_jor_garam.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Chana Nuts",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/haldiram_chana_nuts.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Chatpata Dal",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/haldiram_chatpata_dal_1.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Chekaralu",
        "category": "Haldiram's Namkeen",
        "unit": "150 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/haldiram_chekaralu.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Classic Salted Chips",
        "category": "Haldiram's Namkeen",
        "unit": "95 g",
        "price": 50.0,
        "mrp": 50.0,
        "image_url": "/static/images/products/haldiram_classic_salted_chips.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Corn Flakes Mixture",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 85.0,
        "mrp": 85.0,
        "image_url": "/static/images/products/haldiram_corn_flakes_mixture.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Corn Flakes Mixture",
        "category": "Haldiram's Namkeen",
        "unit": "350 g",
        "price": 140.0,
        "mrp": 140.0,
        "image_url": "/static/images/products/haldiram_corn_flakes_mixture.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Dal Biji",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/haldiram_dal_biji.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Dry Fruit Mix",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 130.0,
        "mrp": 130.0,
        "image_url": "/static/images/products/haldiram_dry_fruit_mix.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Farali Chiwda",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 55.0,
        "mrp": 55.0,
        "image_url": "/static/images/products/haldiram_farali_chiwda.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Farali Chiwda",
        "category": "Haldiram's Namkeen",
        "unit": "400 g",
        "price": 100.0,
        "mrp": 100.0,
        "image_url": "/static/images/products/haldiram_farali_chiwda.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Fatafat Bhel",
        "category": "Haldiram's Namkeen",
        "unit": "100 g",
        "price": 50.0,
        "mrp": 50.0,
        "image_url": "/static/images/products/haldiram_fatafat_bhel.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Fine Sev",
        "category": "Haldiram's Namkeen",
        "unit": "150 g",
        "price": 30.0,
        "mrp": 30.0,
        "image_url": "/static/images/products/haldiram_fine_sev.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Gol Kachauri",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 75.0,
        "mrp": 75.0,
        "image_url": "/static/images/products/haldiram_gol_kachauri.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Gol Kachauri",
        "category": "Haldiram's Namkeen",
        "unit": "350 g",
        "price": 120.0,
        "mrp": 120.0,
        "image_url": "/static/images/products/haldiram_gol_kachauri.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Golden Mix",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 55.0,
        "mrp": 55.0,
        "image_url": "/static/images/products/haldiram_golden_mix.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Instant Bhel",
        "category": "Haldiram's Namkeen",
        "unit": "400 g",
        "price": 95.0,
        "mrp": 95.0,
        "image_url": "/static/images/products/haldiram_instant_bhel.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Jeera Puri",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 52.0,
        "mrp": 52.0,
        "image_url": "/static/images/products/haldiram_jeera_puri.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Kaju Kashmiri Mix",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 110.0,
        "mrp": 110.0,
        "image_url": "/static/images/products/haldiram_kaju_kashmiri_mix.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Karela Sticks",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 52.0,
        "mrp": 52.0,
        "image_url": "/static/images/products/haldiram_karela_sticks.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Karodpati Bhujia",
        "category": "Haldiram's Namkeen",
        "unit": "125 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/haldiram_karodpati_bhujia.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Khatta Meetha",
        "category": "Haldiram's Namkeen",
        "unit": "45 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/haldiram_khatta_meetha.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Khatta Meetha",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 55.0,
        "mrp": 55.0,
        "image_url": "/static/images/products/haldiram_khatta_meetha.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Khatta Meetha",
        "category": "Haldiram's Namkeen",
        "unit": "400 g",
        "price": 110.0,
        "mrp": 110.0,
        "image_url": "/static/images/products/haldiram_khatta_meetha.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Khatta Meetha",
        "category": "Haldiram's Namkeen",
        "unit": "1 kg",
        "price": 285.0,
        "mrp": 285.0,
        "image_url": "/static/images/products/haldiram_khatta_meetha.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Lemon Bhel",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 55.0,
        "mrp": 55.0,
        "image_url": "/static/images/products/haldiram_lemon_bhel.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Lite Chiwda",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 50.0,
        "mrp": 50.0,
        "image_url": "/static/images/products/haldiram_lite_chiwda.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Marwari Bhujia",
        "category": "Haldiram's Namkeen",
        "unit": "125 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/haldiram_marwari_bhujia.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Masala Sticks",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 52.0,
        "mrp": 52.0,
        "image_url": "/static/images/products/haldiram_masala_sticks.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Masala Tit Bit",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 52.0,
        "mrp": 52.0,
        "image_url": "/static/images/products/haldiram_masala_tit_bit.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Mathri",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 70.0,
        "mrp": 70.0,
        "image_url": "/static/images/products/haldiram_mathri.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Methi Puri",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 52.0,
        "mrp": 52.0,
        "image_url": "/static/images/products/haldiram_methi_puri.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Methi Sticks",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 52.0,
        "mrp": 52.0,
        "image_url": "/static/images/products/haldiram_methi_sticks.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Mini Bhakarwadi",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 70.0,
        "mrp": 70.0,
        "image_url": "/static/images/products/haldiram_mini_bhakarwadi.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Mini Samosa",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 70.0,
        "mrp": 70.0,
        "image_url": "/static/images/products/haldiram_mini_samosa.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Mixture",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 55.0,
        "mrp": 55.0,
        "image_url": "/static/images/products/haldiram_mixture.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Mixture",
        "category": "Haldiram's Namkeen",
        "unit": "400 g",
        "price": 100.0,
        "mrp": 100.0,
        "image_url": "/static/images/products/haldiram_mixture.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Moong Dal",
        "category": "Haldiram's Namkeen",
        "unit": "35 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/haldiram_moong_dal.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Moong Dal",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/haldiram_moong_dal.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Moong Dal",
        "category": "Haldiram's Namkeen",
        "unit": "400 g",
        "price": 120.0,
        "mrp": 120.0,
        "image_url": "/static/images/products/haldiram_moong_dal.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Moong Dal",
        "category": "Haldiram's Namkeen",
        "unit": "1 kg",
        "price": 295.0,
        "mrp": 295.0,
        "image_url": "/static/images/products/haldiram_moong_dal.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Namkeen Sticks",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 52.0,
        "mrp": 52.0,
        "image_url": "/static/images/products/haldiram_namkeen_sticks.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Namkeen Tit Bit",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 52.0,
        "mrp": 52.0,
        "image_url": "/static/images/products/haldiram_namkeen_tit_bit.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Salted Peanuts",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/haldiram_salted_peanuts.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Tasty Nuts",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 55.0,
        "mrp": 55.0,
        "image_url": "/static/images/products/haldiram_tasty_nuts.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Trikona Khasta",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 52.0,
        "mrp": 52.0,
        "image_url": "/static/images/products/haldiram_trikoni_khasta.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Haldiram's Punjabi Tadka",
        "category": "Haldiram's Namkeen",
        "unit": "40 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/haldiram_punjabi_tadka.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Punjabi Tadka",
        "category": "Haldiram's Namkeen",
        "unit": "150 g",
        "price": 45.0,
        "mrp": 45.0,
        "image_url": "/static/images/products/haldiram_punjabi_tadka.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Punjabi Tadka",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 55.0,
        "mrp": 55.0,
        "image_url": "/static/images/products/haldiram_punjabi_tadka.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Punjabi Tadka",
        "category": "Haldiram's Namkeen",
        "unit": "400 g",
        "price": 110.0,
        "mrp": 110.0,
        "image_url": "/static/images/products/haldiram_punjabi_tadka.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Navrattan Mix",
        "category": "Haldiram's Namkeen",
        "unit": "45 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/haldiram_navrattan.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Navrattan Mix",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 55.0,
        "mrp": 55.0,
        "image_url": "/static/images/products/haldiram_navrattan.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Navrattan Mix",
        "category": "Haldiram's Namkeen",
        "unit": "400 g",
        "price": 110.0,
        "mrp": 110.0,
        "image_url": "/static/images/products/haldiram_navrattan.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Navrattan Mix",
        "category": "Haldiram's Namkeen",
        "unit": "1 kg",
        "price": 275.0,
        "mrp": 275.0,
        "image_url": "/static/images/products/haldiram_navrattan.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Nut Cracker",
        "category": "Haldiram's Namkeen",
        "unit": "40 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/haldiram_nut_cracker.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Nut Cracker",
        "category": "Haldiram's Namkeen",
        "unit": "200 g",
        "price": 55.0,
        "mrp": 55.0,
        "image_url": "/static/images/products/haldiram_nut_cracker.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Haldiram's Nut Cracker",
        "category": "Haldiram's Namkeen",
        "unit": "400 g",
        "price": 110.0,
        "mrp": 110.0,
        "image_url": "/static/images/products/haldiram_nut_cracker.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Coca-Cola",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/coca_cola.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Coca-Cola",
        "category": "Cold Drinks & Juices",
        "unit": "300 ml Can",
        "price": 40.0,
        "mrp": 40.0,
        "image_url": "/static/images/products/coca_cola_can.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Coca-Cola",
        "category": "Cold Drinks & Juices",
        "unit": "750 ml Bottle",
        "price": 45.0,
        "mrp": 45.0,
        "image_url": "/static/images/products/coca_cola.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Coca-Cola",
        "category": "Cold Drinks & Juices",
        "unit": "1.25 L Bottle",
        "price": 70.0,
        "mrp": 70.0,
        "image_url": "/static/images/products/coca_cola.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Coca-Cola",
        "category": "Cold Drinks & Juices",
        "unit": "2.25 L Bottle",
        "price": 99.0,
        "mrp": 99.0,
        "image_url": "/static/images/products/coca_cola.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Thums Up",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/thums_up.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Thums Up",
        "category": "Cold Drinks & Juices",
        "unit": "300 ml Can",
        "price": 40.0,
        "mrp": 40.0,
        "image_url": "/static/images/products/thums_up.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Thums Up",
        "category": "Cold Drinks & Juices",
        "unit": "750 ml Bottle",
        "price": 45.0,
        "mrp": 45.0,
        "image_url": "/static/images/products/thums_up.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Thums Up",
        "category": "Cold Drinks & Juices",
        "unit": "1.25 L Bottle",
        "price": 70.0,
        "mrp": 70.0,
        "image_url": "/static/images/products/thums_up.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Thums Up",
        "category": "Cold Drinks & Juices",
        "unit": "2.25 L Bottle",
        "price": 99.0,
        "mrp": 99.0,
        "image_url": "/static/images/products/thums_up.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Sprite",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/sprite.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Sprite",
        "category": "Cold Drinks & Juices",
        "unit": "300 ml Can",
        "price": 40.0,
        "mrp": 40.0,
        "image_url": "/static/images/products/sprite_can.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Sprite",
        "category": "Cold Drinks & Juices",
        "unit": "750 ml Bottle",
        "price": 45.0,
        "mrp": 45.0,
        "image_url": "/static/images/products/sprite.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Sprite",
        "category": "Cold Drinks & Juices",
        "unit": "1.25 L Bottle",
        "price": 70.0,
        "mrp": 70.0,
        "image_url": "/static/images/products/sprite.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Sprite",
        "category": "Cold Drinks & Juices",
        "unit": "2.25 L Bottle",
        "price": 99.0,
        "mrp": 99.0,
        "image_url": "/static/images/products/sprite.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Fanta Orange",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/fanta.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Fanta Orange",
        "category": "Cold Drinks & Juices",
        "unit": "300 ml Can",
        "price": 40.0,
        "mrp": 40.0,
        "image_url": "/static/images/products/fanta.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Fanta Orange",
        "category": "Cold Drinks & Juices",
        "unit": "750 ml Bottle",
        "price": 45.0,
        "mrp": 45.0,
        "image_url": "/static/images/products/fanta.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Fanta Orange",
        "category": "Cold Drinks & Juices",
        "unit": "1.25 L Bottle",
        "price": 70.0,
        "mrp": 70.0,
        "image_url": "/static/images/products/fanta.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Fanta Orange",
        "category": "Cold Drinks & Juices",
        "unit": "2 L Bottle",
        "price": 95.0,
        "mrp": 95.0,
        "image_url": "/static/images/products/fanta.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Limca",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/limca.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Limca",
        "category": "Cold Drinks & Juices",
        "unit": "600 ml Bottle",
        "price": 40.0,
        "mrp": 40.0,
        "image_url": "/static/images/products/limca.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Limca",
        "category": "Cold Drinks & Juices",
        "unit": "750 ml Bottle",
        "price": 45.0,
        "mrp": 45.0,
        "image_url": "/static/images/products/limca.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Limca",
        "category": "Cold Drinks & Juices",
        "unit": "1.25 L Bottle",
        "price": 70.0,
        "mrp": 70.0,
        "image_url": "/static/images/products/limca.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Limca",
        "category": "Cold Drinks & Juices",
        "unit": "2 L Bottle",
        "price": 95.0,
        "mrp": 95.0,
        "image_url": "/static/images/products/limca.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Pepsi",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/pepsi.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Pepsi",
        "category": "Cold Drinks & Juices",
        "unit": "300 ml Can",
        "price": 40.0,
        "mrp": 40.0,
        "image_url": "/static/images/products/pepsi_can.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Pepsi",
        "category": "Cold Drinks & Juices",
        "unit": "750 ml Bottle",
        "price": 45.0,
        "mrp": 45.0,
        "image_url": "/static/images/products/pepsi.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Pepsi",
        "category": "Cold Drinks & Juices",
        "unit": "1.25 L Bottle",
        "price": 70.0,
        "mrp": 70.0,
        "image_url": "/static/images/products/pepsi.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Pepsi",
        "category": "Cold Drinks & Juices",
        "unit": "2.25 L Bottle",
        "price": 99.0,
        "mrp": 99.0,
        "image_url": "/static/images/products/pepsi.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Mountain Dew",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/mountain_dew.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Mountain Dew",
        "category": "Cold Drinks & Juices",
        "unit": "600 ml Bottle",
        "price": 40.0,
        "mrp": 40.0,
        "image_url": "/static/images/products/mountain_dew.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Mountain Dew",
        "category": "Cold Drinks & Juices",
        "unit": "750 ml Bottle",
        "price": 45.0,
        "mrp": 45.0,
        "image_url": "/static/images/products/mountain_dew.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Mountain Dew",
        "category": "Cold Drinks & Juices",
        "unit": "1.25 L Bottle",
        "price": 70.0,
        "mrp": 70.0,
        "image_url": "/static/images/products/mountain_dew.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Mountain Dew",
        "category": "Cold Drinks & Juices",
        "unit": "2.25 L Bottle",
        "price": 99.0,
        "mrp": 99.0,
        "image_url": "/static/images/products/mountain_dew.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Mirinda Orange",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/mirinda.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Mirinda Orange",
        "category": "Cold Drinks & Juices",
        "unit": "600 ml Bottle",
        "price": 40.0,
        "mrp": 40.0,
        "image_url": "/static/images/products/mirinda.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Mirinda Orange",
        "category": "Cold Drinks & Juices",
        "unit": "750 ml Bottle",
        "price": 45.0,
        "mrp": 45.0,
        "image_url": "/static/images/products/mirinda.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Mirinda Orange",
        "category": "Cold Drinks & Juices",
        "unit": "1.25 L Bottle",
        "price": 70.0,
        "mrp": 70.0,
        "image_url": "/static/images/products/mirinda.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Mirinda Orange",
        "category": "Cold Drinks & Juices",
        "unit": "2 L Bottle",
        "price": 95.0,
        "mrp": 95.0,
        "image_url": "/static/images/products/mirinda.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "7UP",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Can",
        "price": 35.0,
        "mrp": 35.0,
        "image_url": "/static/images/products/7up_can.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "7UP",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/7up.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "7UP",
        "category": "Cold Drinks & Juices",
        "unit": "600 ml Bottle",
        "price": 40.0,
        "mrp": 40.0,
        "image_url": "/static/images/products/7up.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "7UP",
        "category": "Cold Drinks & Juices",
        "unit": "750 ml Bottle",
        "price": 45.0,
        "mrp": 45.0,
        "image_url": "/static/images/products/7up.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "7UP",
        "category": "Cold Drinks & Juices",
        "unit": "2 L Bottle",
        "price": 95.0,
        "mrp": 95.0,
        "image_url": "/static/images/products/7up.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Maaza Mango Drink",
        "category": "Cold Drinks & Juices",
        "unit": "150 ml Tetra Pack",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/maaza_tetra.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Maaza Mango Drink",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/maaza.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Maaza Mango Drink",
        "category": "Cold Drinks & Juices",
        "unit": "600 ml Bottle",
        "price": 42.0,
        "mrp": 42.0,
        "image_url": "/static/images/products/maaza.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Maaza Mango Drink",
        "category": "Cold Drinks & Juices",
        "unit": "1.2 L Bottle",
        "price": 75.0,
        "mrp": 75.0,
        "image_url": "/static/images/products/maaza.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Frooti Mango Drink",
        "category": "Cold Drinks & Juices",
        "unit": "125 ml Tetra Pack",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/frooti_tetra.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Frooti Mango Drink",
        "category": "Cold Drinks & Juices",
        "unit": "160 ml Tetra Pack",
        "price": 15.0,
        "mrp": 15.0,
        "image_url": "/static/images/products/frooti_tetra.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Frooti Mango Drink",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/frooti.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Frooti Mango Drink",
        "category": "Cold Drinks & Juices",
        "unit": "600 ml Bottle",
        "price": 40.0,
        "mrp": 40.0,
        "image_url": "/static/images/products/frooti.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Frooti Mango Drink",
        "category": "Cold Drinks & Juices",
        "unit": "1.2 L Bottle",
        "price": 75.0,
        "mrp": 75.0,
        "image_url": "/static/images/products/frooti.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Appy Fizz",
        "category": "Cold Drinks & Juices",
        "unit": "125 ml Tetra Pack",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/appy_fizz.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Appy Fizz",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/appy_fizz.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Appy Fizz",
        "category": "Cold Drinks & Juices",
        "unit": "600 ml Bottle",
        "price": 40.0,
        "mrp": 40.0,
        "image_url": "/static/images/products/appy_fizz.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Sting Energy Drink",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/sting.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Sting Energy Drink",
        "category": "Cold Drinks & Juices",
        "unit": "500 ml Bottle",
        "price": 40.0,
        "mrp": 40.0,
        "image_url": "/static/images/products/sting.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Red Bull Energy Drink",
        "category": "Cold Drinks & Juices",
        "unit": "250 ml Can",
        "price": 125.0,
        "mrp": 125.0,
        "image_url": "/static/images/products/red_bull.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Bisleri Mineral Water",
        "category": "Cold Drinks & Juices",
        "unit": "500 ml Bottle",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/bisleri.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Bisleri Mineral Water",
        "category": "Cold Drinks & Juices",
        "unit": "1 L Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/bisleri.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Bisleri Mineral Water",
        "category": "Cold Drinks & Juices",
        "unit": "2 L Bottle",
        "price": 30.0,
        "mrp": 30.0,
        "image_url": "/static/images/products/bisleri.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Bisleri Mineral Water",
        "category": "Cold Drinks & Juices",
        "unit": "5 L Jar",
        "price": 70.0,
        "mrp": 70.0,
        "image_url": "/static/images/products/bisleri_jar.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Kinley Mineral Water",
        "category": "Cold Drinks & Juices",
        "unit": "500 ml Bottle",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/kinley.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Kinley Mineral Water",
        "category": "Cold Drinks & Juices",
        "unit": "1 L Bottle",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/kinley.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Kinley Mineral Water",
        "category": "Cold Drinks & Juices",
        "unit": "2 L Bottle",
        "price": 30.0,
        "mrp": 30.0,
        "image_url": "/static/images/products/kinley.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Amul Taaza Toned Milk",
        "category": "Dairy & Bread",
        "unit": "500 ml Pouch",
        "price": 28.0,
        "mrp": 28.0,
        "image_url": "/static/images/products/amul_taaza.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Amul Taaza Toned Milk",
        "category": "Dairy & Bread",
        "unit": "1 L Tetra Pack",
        "price": 74.0,
        "mrp": 74.0,
        "image_url": "/static/images/products/amul_taaza.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Amul Gold Full Cream Milk",
        "category": "Dairy & Bread",
        "unit": "500 ml Pouch",
        "price": 34.0,
        "mrp": 34.0,
        "image_url": "/static/images/products/amul_gold.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Amul Gold Full Cream Milk",
        "category": "Dairy & Bread",
        "unit": "1 L Tetra Pack",
        "price": 80.0,
        "mrp": 80.0,
        "image_url": "/static/images/products/amul_gold.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Amul Pasteurised Butter",
        "category": "Dairy & Bread",
        "unit": "100 g",
        "price": 60.0,
        "mrp": 60.0,
        "image_url": "/static/images/products/amul_butter.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Amul Pasteurised Butter",
        "category": "Dairy & Bread",
        "unit": "500 g",
        "price": 285.0,
        "mrp": 285.0,
        "image_url": "/static/images/products/amul_butter.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Mother Dairy Classic Curd (Dahi)",
        "category": "Dairy & Bread",
        "unit": "200 g Cup",
        "price": 25.0,
        "mrp": 25.0,
        "image_url": "/static/images/products/amul_dahi.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Mother Dairy Classic Curd (Dahi)",
        "category": "Dairy & Bread",
        "unit": "400 g Cup",
        "price": 35.0,
        "mrp": 35.0,
        "image_url": "/static/images/products/amul_dahi.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Mother Dairy Classic Curd (Dahi)",
        "category": "Dairy & Bread",
        "unit": "1 kg Tub",
        "price": 85.0,
        "mrp": 85.0,
        "image_url": "/static/images/products/amul_dahi.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Amul Malai Paneer",
        "category": "Dairy & Bread",
        "unit": "200 g",
        "price": 95.0,
        "mrp": 95.0,
        "image_url": "/static/images/products/amul_paneer.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Amul Malai Paneer",
        "category": "Dairy & Bread",
        "unit": "1 kg",
        "price": 440.0,
        "mrp": 440.0,
        "image_url": "/static/images/products/amul_paneer.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Amul Cheese Slices",
        "category": "Dairy & Bread",
        "unit": "200 g",
        "price": 145.0,
        "mrp": 145.0,
        "image_url": "/static/images/products/amul_cheese.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Amul Cheese Slices",
        "category": "Dairy & Bread",
        "unit": "500 g",
        "price": 330.0,
        "mrp": 330.0,
        "image_url": "/static/images/products/amul_cheese.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Mother Dairy White Sandwich Bread",
        "category": "Dairy & Bread",
        "unit": "400 g",
        "price": 30.0,
        "mrp": 30.0,
        "image_url": "/static/images/products/harvest_bread.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Mother Dairy White Sandwich Bread",
        "category": "Dairy & Bread",
        "unit": "700 g",
        "price": 55.0,
        "mrp": 55.0,
        "image_url": "/static/images/products/harvest_bread.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Mother Dairy Brown Bread",
        "category": "Dairy & Bread",
        "unit": "400 g",
        "price": 50.0,
        "mrp": 50.0,
        "image_url": "/static/images/products/harvest_brown.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Maggi 2-Min Masala Noodles",
        "category": "Biscuits, Chips & Noodles",
        "unit": "70 g",
        "price": 14.0,
        "mrp": 14.0,
        "image_url": "/static/images/products/maggi.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Maggi 2-Min Masala Noodles",
        "category": "Biscuits, Chips & Noodles",
        "unit": "140 g (2-Pack)",
        "price": 28.0,
        "mrp": 28.0,
        "image_url": "/static/images/products/maggi.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Maggi 2-Min Masala Noodles",
        "category": "Biscuits, Chips & Noodles",
        "unit": "280 g (4-Pack)",
        "price": 56.0,
        "mrp": 56.0,
        "image_url": "/static/images/products/maggi.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Maggi 2-Min Masala Noodles",
        "category": "Biscuits, Chips & Noodles",
        "unit": "560 g (8-Pack)",
        "price": 110.0,
        "mrp": 110.0,
        "image_url": "/static/images/products/maggi.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Parle-G Original Biscuits",
        "category": "Biscuits, Chips & Noodles",
        "unit": "100 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/parle_g.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Parle-G Original Biscuits",
        "category": "Biscuits, Chips & Noodles",
        "unit": "250 g",
        "price": 25.0,
        "mrp": 25.0,
        "image_url": "/static/images/products/parle_g.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Parle-G Original Biscuits",
        "category": "Biscuits, Chips & Noodles",
        "unit": "800 g Family Pack",
        "price": 90.0,
        "mrp": 90.0,
        "image_url": "/static/images/products/parle_g.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Britannia Good Day Cashew",
        "category": "Biscuits, Chips & Noodles",
        "unit": "100 g",
        "price": 25.0,
        "mrp": 25.0,
        "image_url": "/static/images/products/good_day.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Britannia Good Day Cashew",
        "category": "Biscuits, Chips & Noodles",
        "unit": "200 g",
        "price": 45.0,
        "mrp": 45.0,
        "image_url": "/static/images/products/good_day.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Britannia Marie Gold",
        "category": "Biscuits, Chips & Noodles",
        "unit": "120 g",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/marie_gold.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Britannia Marie Gold",
        "category": "Biscuits, Chips & Noodles",
        "unit": "250 g",
        "price": 40.0,
        "mrp": 40.0,
        "image_url": "/static/images/products/marie_gold.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Cadbury Oreo Vanilla",
        "category": "Biscuits, Chips & Noodles",
        "unit": "46 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/oreo.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Cadbury Oreo Vanilla",
        "category": "Biscuits, Chips & Noodles",
        "unit": "120 g",
        "price": 35.0,
        "mrp": 35.0,
        "image_url": "/static/images/products/oreo.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Britannia Bourbon",
        "category": "Biscuits, Chips & Noodles",
        "unit": "60 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/bourbon.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Britannia Bourbon",
        "category": "Biscuits, Chips & Noodles",
        "unit": "150 g",
        "price": 30.0,
        "mrp": 30.0,
        "image_url": "/static/images/products/bourbon.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Lay's India's Magic Masala",
        "category": "Biscuits, Chips & Noodles",
        "unit": "28 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/lays_magic.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Lay's India's Magic Masala",
        "category": "Biscuits, Chips & Noodles",
        "unit": "50 g",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/lays_magic.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Lay's India's Magic Masala",
        "category": "Biscuits, Chips & Noodles",
        "unit": "90 g",
        "price": 50.0,
        "mrp": 50.0,
        "image_url": "/static/images/products/lays_magic.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Lay's Classic Salted",
        "category": "Biscuits, Chips & Noodles",
        "unit": "28 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/lays_classic.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Lay's Classic Salted",
        "category": "Biscuits, Chips & Noodles",
        "unit": "50 g",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/lays_classic.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Lay's Classic Salted",
        "category": "Biscuits, Chips & Noodles",
        "unit": "90 g",
        "price": 50.0,
        "mrp": 50.0,
        "image_url": "/static/images/products/lays_classic.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Kurkure Masala Munch",
        "category": "Biscuits, Chips & Noodles",
        "unit": "40 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/kurkure.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Kurkure Masala Munch",
        "category": "Biscuits, Chips & Noodles",
        "unit": "75 g",
        "price": 20.0,
        "mrp": 20.0,
        "image_url": "/static/images/products/kurkure.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Cadbury Dairy Milk",
        "category": "Biscuits, Chips & Noodles",
        "unit": "13 g",
        "price": 10.0,
        "mrp": 10.0,
        "image_url": "/static/images/products/dairy_milk.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Cadbury Dairy Milk",
        "category": "Biscuits, Chips & Noodles",
        "unit": "50 g",
        "price": 50.0,
        "mrp": 50.0,
        "image_url": "/static/images/products/dairy_milk.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Cadbury Dairy Milk",
        "category": "Biscuits, Chips & Noodles",
        "unit": "110 g Silk",
        "price": 95.0,
        "mrp": 95.0,
        "image_url": "/static/images/products/dairy_milk.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Aashirvaad Shudh Chakki Atta",
        "category": "Daily Staples, Oil & Tea",
        "unit": "5 kg",
        "price": 240.0,
        "mrp": 240.0,
        "image_url": "/static/images/products/aashirvaad_atta.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Aashirvaad Shudh Chakki Atta",
        "category": "Daily Staples, Oil & Tea",
        "unit": "10 kg",
        "price": 460.0,
        "mrp": 460.0,
        "image_url": "/static/images/products/aashirvaad_atta.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Fortune Kachi Ghani Mustard Oil",
        "category": "Daily Staples, Oil & Tea",
        "unit": "500 ml",
        "price": 95.0,
        "mrp": 95.0,
        "image_url": "/static/images/products/fortune_mustard.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Fortune Kachi Ghani Mustard Oil",
        "category": "Daily Staples, Oil & Tea",
        "unit": "1 L",
        "price": 180.0,
        "mrp": 180.0,
        "image_url": "/static/images/products/fortune_mustard.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Fortune Kachi Ghani Mustard Oil",
        "category": "Daily Staples, Oil & Tea",
        "unit": "5 L Jar",
        "price": 870.0,
        "mrp": 870.0,
        "image_url": "/static/images/products/fortune_mustard.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Fortune Sunlite Sunflower Oil",
        "category": "Daily Staples, Oil & Tea",
        "unit": "1 L",
        "price": 155.0,
        "mrp": 155.0,
        "image_url": "/static/images/products/fortune_sunlite.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Fortune Sunlite Sunflower Oil",
        "category": "Daily Staples, Oil & Tea",
        "unit": "5 L Jar",
        "price": 760.0,
        "mrp": 760.0,
        "image_url": "/static/images/products/fortune_sunlite.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "India Gate Basmati Rice Classic",
        "category": "Daily Staples, Oil & Tea",
        "unit": "1 kg",
        "price": 160.0,
        "mrp": 160.0,
        "image_url": "/static/images/products/india_gate.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "India Gate Basmati Rice Classic",
        "category": "Daily Staples, Oil & Tea",
        "unit": "5 kg",
        "price": 760.0,
        "mrp": 760.0,
        "image_url": "/static/images/products/india_gate.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Tata Salt",
        "category": "Daily Staples, Oil & Tea",
        "unit": "1 kg",
        "price": 28.0,
        "mrp": 28.0,
        "image_url": "/static/images/products/tata_salt.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Toor (Arhar) Dal",
        "category": "Daily Staples, Oil & Tea",
        "unit": "500 g",
        "price": 95.0,
        "mrp": 95.0,
        "image_url": "/static/images/products/toor_dal.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Toor (Arhar) Dal",
        "category": "Daily Staples, Oil & Tea",
        "unit": "1 kg",
        "price": 185.0,
        "mrp": 185.0,
        "image_url": "/static/images/products/toor_dal.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Tata Tea Premium",
        "category": "Daily Staples, Oil & Tea",
        "unit": "250 g",
        "price": 135.0,
        "mrp": 135.0,
        "image_url": "/static/images/products/tata_tea.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Tata Tea Premium",
        "category": "Daily Staples, Oil & Tea",
        "unit": "500 g",
        "price": 260.0,
        "mrp": 260.0,
        "image_url": "/static/images/products/tata_tea.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Nescafe Classic Coffee",
        "category": "Daily Staples, Oil & Tea",
        "unit": "24 g Jar",
        "price": 90.0,
        "mrp": 90.0,
        "image_url": "/static/images/products/nescafe.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Nescafe Classic Coffee",
        "category": "Daily Staples, Oil & Tea",
        "unit": "45 g Jar",
        "price": 180.0,
        "mrp": 180.0,
        "image_url": "/static/images/products/nescafe.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Nescafe Classic Coffee",
        "category": "Daily Staples, Oil & Tea",
        "unit": "90 g Jar",
        "price": 345.0,
        "mrp": 345.0,
        "image_url": "/static/images/products/nescafe.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Surf Excel Easy Wash Detergent",
        "category": "Cleaning & Personal Care",
        "unit": "500 g",
        "price": 72.0,
        "mrp": 72.0,
        "image_url": "/static/images/products/surf_excel.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Surf Excel Easy Wash Detergent",
        "category": "Cleaning & Personal Care",
        "unit": "1 kg",
        "price": 145.0,
        "mrp": 145.0,
        "image_url": "/static/images/products/surf_excel.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Surf Excel Easy Wash Detergent",
        "category": "Cleaning & Personal Care",
        "unit": "2 kg",
        "price": 280.0,
        "mrp": 280.0,
        "image_url": "/static/images/products/surf_excel.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Vim Dishwash Gel Lemon",
        "category": "Cleaning & Personal Care",
        "unit": "250 ml",
        "price": 55.0,
        "mrp": 55.0,
        "image_url": "/static/images/products/vim_liquid.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Vim Dishwash Gel Lemon",
        "category": "Cleaning & Personal Care",
        "unit": "500 ml",
        "price": 115.0,
        "mrp": 115.0,
        "image_url": "/static/images/products/vim_liquid.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Vim Dishwash Gel Lemon",
        "category": "Cleaning & Personal Care",
        "unit": "750 ml",
        "price": 165.0,
        "mrp": 165.0,
        "image_url": "/static/images/products/vim_liquid.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 1,
        "barcode": ""
    },
    {
        "name": "Harpic Power Plus Cleaner",
        "category": "Cleaning & Personal Care",
        "unit": "500 ml",
        "price": 99.0,
        "mrp": 99.0,
        "image_url": "/static/images/products/harpic.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Harpic Power Plus Cleaner",
        "category": "Cleaning & Personal Care",
        "unit": "1 L",
        "price": 195.0,
        "mrp": 195.0,
        "image_url": "/static/images/products/harpic.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Lizol Disinfectant Floor Cleaner",
        "category": "Cleaning & Personal Care",
        "unit": "500 ml",
        "price": 115.0,
        "mrp": 115.0,
        "image_url": "/static/images/products/lizol.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Lizol Disinfectant Floor Cleaner",
        "category": "Cleaning & Personal Care",
        "unit": "1 L",
        "price": 215.0,
        "mrp": 215.0,
        "image_url": "/static/images/products/lizol.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Dettol Antiseptic Liquid",
        "category": "Cleaning & Personal Care",
        "unit": "125 ml",
        "price": 75.0,
        "mrp": 75.0,
        "image_url": "/static/images/products/dettol_liquid.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Dettol Antiseptic Liquid",
        "category": "Cleaning & Personal Care",
        "unit": "250 ml",
        "price": 135.0,
        "mrp": 135.0,
        "image_url": "/static/images/products/dettol_liquid.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Dettol Antiseptic Liquid",
        "category": "Cleaning & Personal Care",
        "unit": "550 ml",
        "price": 240.0,
        "mrp": 240.0,
        "image_url": "/static/images/products/dettol_liquid.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Dettol Original Soap",
        "category": "Cleaning & Personal Care",
        "unit": "75 g",
        "price": 35.0,
        "mrp": 35.0,
        "image_url": "/static/images/products/dettol_soap.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Dettol Original Soap",
        "category": "Cleaning & Personal Care",
        "unit": "125 g × 4 Pack",
        "price": 160.0,
        "mrp": 160.0,
        "image_url": "/static/images/products/dettol_soap.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Lifebuoy Total Soap",
        "category": "Cleaning & Personal Care",
        "unit": "125 g × 4 Pack",
        "price": 130.0,
        "mrp": 130.0,
        "image_url": "/static/images/products/lifebuoy.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Colgate Strong Teeth Toothpaste",
        "category": "Cleaning & Personal Care",
        "unit": "100 g",
        "price": 62.0,
        "mrp": 62.0,
        "image_url": "/static/images/products/colgate.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    },
    {
        "name": "Colgate Strong Teeth Toothpaste",
        "category": "Cleaning & Personal Care",
        "unit": "200 g",
        "price": 118.0,
        "mrp": 118.0,
        "image_url": "/static/images/products/colgate.jpg?v=20261217_6",
        "is_available": 1,
        "stock_quantity": 50,
        "featured": 0,
        "barcode": ""
    }
]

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
        "store_phone": "+91-9717812829",
        "whatsapp_number": "919717812829",
        "delivery_area": "Fortunate Prime, Fortune Residency & Nearby, Rajnagar Extension",
        "delivery_eta": "Instant Delivery",
        "admin_pin": "2607"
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

import concurrent.futures
import urllib.parse
from typing import Any, Dict, List, Tuple

import requests

import database as db

DEFAULT_NTFY_TOPIC = "guruji-superstore-orders-7835872248"
DEFAULT_WHATSAPP_PHONE = "917835872248"


def get_alert_config() -> Dict[str, str]:
    settings = db.get_settings()
    wa_phone = (
        settings.get("callmebot_phone") or settings.get("whatsapp_number") or DEFAULT_WHATSAPP_PHONE
    ).strip()
    return {
        "store_name": (settings.get("store_name") or "Guruji Superstore").strip(),
        "ntfy_topic": (settings.get("ntfy_topic") or DEFAULT_NTFY_TOPIC).strip(),
        "whatsapp_provider": (settings.get("whatsapp_provider") or "textmebot").strip().lower(),
        "callmebot_phone": wa_phone,
        "callmebot_apikey": (settings.get("callmebot_apikey") or "").strip(),
        "textmebot_apikey": (settings.get("textmebot_apikey") or "").strip(),
        "greenapi_instance_id": (settings.get("greenapi_instance_id") or "").strip(),
        "greenapi_token": (settings.get("greenapi_token") or "").strip(),
        "telegram_bot_token": (settings.get("telegram_bot_token") or "").strip(),
        "telegram_chat_id": (settings.get("telegram_chat_id") or "").strip(),
    }


def _format_order_items(items: List[Dict[str, Any]]) -> str:
    lines = []
    for it in items or []:
        lines.append(
            f"• {it.get('product_name', 'Item')} ({it.get('unit', '')}) x {it.get('quantity', 1)} = ₹{it.get('total', 0)}"
        )
    return "\n".join(lines) if lines else "• See admin dashboard for items"


def _send_ntfy(topic: str, title: str, body: str, priority: str = "high", click_url: str = "") -> Tuple[str, str]:
    if not topic:
        return "skipped", "No ntfy topic configured"
    safe_topic = urllib.parse.quote(topic.strip(), safe="")
    headers = {
        "Title": title.encode("ascii", errors="ignore").decode("ascii") or "Guruji Superstore Order",
        "Priority": priority,
        "Tags": "shopping_cart,bell",
    }
    if click_url:
        headers["Click"] = click_url
    try:
        r = requests.post(
            f"https://ntfy.sh/{safe_topic}",
            data=body.encode("utf-8"),
            headers=headers,
            timeout=8,
        )
        if 200 <= r.status_code < 300:
            return "sent", "Delivered to ntfy mobile app"
        return "error", f"HTTP {r.status_code}: {r.text[:120]}"
    except Exception as exc:
        return "error", str(exc)


def _send_callmebot_whatsapp(phone: str, apikey: str, message: str) -> Tuple[str, str]:
    clean_phone = "".join(ch for ch in (phone or "") if ch.isdigit())
    if not clean_phone or not apikey:
        return "skipped", "CallMeBot API key not configured yet"
    try:
        r = requests.get(
            "https://api.callmebot.com/whatsapp.php",
            params={"phone": f"+{clean_phone}", "text": message, "apikey": apikey.strip()},
            timeout=10,
        )
        if 200 <= r.status_code < 300:
            return "sent", "WhatsApp alert sent via CallMeBot"
        return "error", f"HTTP {r.status_code}: {r.text[:120]}"
    except Exception as exc:
        return "error", str(exc)


def _send_textmebot_whatsapp(phone: str, apikey: str, message: str) -> Tuple[str, str]:
    clean_phone = "".join(ch for ch in (phone or "") if ch.isdigit())
    if not clean_phone or not apikey:
        return "skipped", "TextMeBot API key not configured yet"
    try:
        r = requests.get(
            "https://api.textmebot.com/send.php",
            params={"recipient": f"+{clean_phone}", "apikey": apikey.strip(), "text": message},
            timeout=10,
        )
        if 200 <= r.status_code < 300 and "error" not in r.text.lower():
            return "sent", "WhatsApp alert sent via TextMeBot"
        return "error", f"HTTP {r.status_code}: {r.text[:120]}"
    except Exception as exc:
        return "error", str(exc)


def _send_greenapi_whatsapp(phone: str, instance_id: str, api_token: str, message: str) -> Tuple[str, str]:
    clean_phone = "".join(ch for ch in (phone or "") if ch.isdigit())
    if not clean_phone or not instance_id or not api_token:
        return "skipped", "Green-API Instance ID / Token not configured yet"
    try:
        iid = instance_id.strip()
        r = requests.post(
            f"https://api.green-api.com/waInstance{iid}/sendMessage/{api_token.strip()}",
            json={"chatId": f"{clean_phone}@c.us", "message": message},
            timeout=10,
        )
        if 200 <= r.status_code < 300:
            return "sent", "WhatsApp alert sent via Green-API"
        return "error", f"HTTP {r.status_code}: {r.text[:120]}"
    except Exception as exc:
        return "error", str(exc)


def _send_whatsapp_configured(cfg: Dict[str, str], message: str) -> Tuple[str, str]:
    provider = (cfg.get("whatsapp_provider") or "textmebot").lower()
    phone = cfg.get("callmebot_phone", "")
    if provider == "greenapi":
        return _send_greenapi_whatsapp(phone, cfg.get("greenapi_instance_id", ""), cfg.get("greenapi_token", ""), message)
    if provider == "callmebot":
        return _send_callmebot_whatsapp(phone, cfg.get("callmebot_apikey", ""), message)
    return _send_textmebot_whatsapp(phone, cfg.get("textmebot_apikey", ""), message)


def _send_telegram(bot_token: str, chat_id: str, message: str) -> Tuple[str, str]:
    if not bot_token or not chat_id:
        return "skipped", "Telegram bot not configured"
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{bot_token.strip()}/sendMessage",
            json={"chat_id": chat_id.strip(), "text": message},
            timeout=8,
        )
        if r.status_code == 200:
            return "sent", "Telegram alert sent"
        return "error", f"HTTP {r.status_code}: {r.text[:120]}"
    except Exception as exc:
        return "error", str(exc)


def _dispatch_all(title: str, message: str, priority: str = "high") -> Dict[str, Any]:
    cfg = get_alert_config()
    admin_url = "https://gurujisuperstore.onrender.com/admin"
    results: Dict[str, Any] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        f_ntfy = pool.submit(_send_ntfy, cfg["ntfy_topic"], title, message, priority, admin_url)
        f_wa = pool.submit(_send_whatsapp_configured, cfg, f"{title}\n\n{message}")
        f_tg = pool.submit(_send_telegram, cfg["telegram_bot_token"], cfg["telegram_chat_id"], f"{title}\n\n{message}")
        results["ntfy"] = dict(zip(("status", "detail"), f_ntfy.result()))
        results["whatsapp"] = dict(zip(("status", "detail"), f_wa.result()))
        results["whatsapp_callmebot"] = results["whatsapp"]
        results["telegram"] = dict(zip(("status", "detail"), f_tg.result()))
    return results


def notify_order_placed(order: Dict[str, Any]) -> Dict[str, Any]:
    if not order:
        return {}
    oid = order.get("id", "")
    total = order.get("total_amount", 0)
    title = f"NEW ORDER #{oid} - Rs.{total}"
    items_txt = _format_order_items(order.get("items") or [])
    notes_line = f"\nNote: {order.get('notes')}" if order.get("notes") else ""
    body = (
        f"Customer: {order.get('customer_name', '')} ({order.get('phone_number', '')})\n"
        f"Address: Flat {order.get('flat_no', '')}, {order.get('tower', '')}, {order.get('society_name', '')}\n"
        f"Payment: {order.get('payment_method', 'COD')} | Total: ₹{total}\n\n"
        f"Items:\n{items_txt}{notes_line}"
    )
    return _dispatch_all(title, body, priority="urgent")


def notify_order_status_changed(order: Dict[str, Any], new_status: str) -> Dict[str, Any]:
    if not order:
        return {}
    oid = order.get("id", "")
    labels = {
        "RECEIVED": "Received",
        "PACKING": "Packing Started",
        "OUT_FOR_DELIVERY": "Out for Delivery",
        "DELIVERED": "Delivered",
        "CANCELLED": "Cancelled",
    }
    label = labels.get(new_status, new_status)
    title = f"Order #{oid} -> {label}"
    body = (
        f"Status: {label}\n"
        f"Customer: {order.get('customer_name', '')} ({order.get('phone_number', '')})\n"
        f"Address: Flat {order.get('flat_no', '')}, {order.get('tower', '')}, {order.get('society_name', '')}\n"
        f"Total: ₹{order.get('total_amount', 0)}"
    )
    return _dispatch_all(title, body, priority="default")


def send_test_alert() -> Dict[str, Any]:
    cfg = get_alert_config()
    title = f"{cfg['store_name']} - Test Order Alert"
    body = (
        "Live order alerts are working!\n"
        "You will receive an instant notification here for every new order and status update."
    )
    return _dispatch_all(title, body, priority="urgent")

"""
SMM Admin Paneli — Nakrutka xizmatlari boshqaruvi

Funksiyalar:
1. 📊 Xizmatlar ro'yxati (platforma bo'yicha, narxlari bilan)
2. ⚙️ Narx belgilash (xizmat uchun sotuv narxi, so'm/1 ta)
3. 💰 API balans
4. 📦 Buyurtmalar tarixi
5. 📈 Statistika (buyurtmalar, tushum, tan narx, foyda)
6. 🔄 Buyurtma holatini tekshirish
"""
import asyncio
import html
import logging
import math

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

import strings as s
from handlers.admin.admin_core import is_admin
from handlers.user.smm_labels import short_service_name
from database import (
    get_smm_orders_page, get_smm_order, get_smm_order_by_smm_id,
    update_smm_order_status, get_smm_stats,
    get_smm_service_price, set_smm_service_price, get_all_smm_service_prices,
    del_smm_service_price, set_smm_service_meta, del_smm_service_meta,
    get_all_smm_service_meta,
    get_smm_markup, set_smm_markup,
    get_disabled_smm_services, add_disabled_smm_service,
    remove_disabled_smm_service,
)
from smm_api import (
    get_api,
    filter_services_by_platform,
    get_services_cached,
    get_service_unit_price,
)

logger = logging.getLogger(__name__)

PER_PAGE = 8
ORDERS_PER_PAGE = 8
# Poll uchun answer_number, Custom Comments uchun kommentlar ro'yxati kerak —
# oqimda bular yig'ilmagani sababli ular sotuvda ko'rsatilmaydi.
ORDERABLE_TYPES = {"default", "package", "subscriptions"}

# Buyurtma holatini tekshirish matni konteksti
ORDER_LOOKUP_ACTION = "smm_check_order"
PRICE_ACTION = "smm_set_price"
MARKUP_ACTION = "smm_set_markup"


# ═════════════════════════════════════════════════════════════════════════════
# ASOSIY PANEL (admin reply keyboard: "📈 Nakrutka")
# ═════════════════════════════════════════════════════════════════════════════

def _panel_text(balance_line: str = "") -> str:
    text = "📈 <b>Nakrutka — Admin Paneli</b>\n"
    if balance_line:
        text += f"\n{balance_line}\n"
    text += "\nAmalni tanlang:"
    return text

def _admin_kbd(show_markup: bool = False) -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton("⚙️ Narx belgilash", callback_data="admin_smm_pricing"),
            InlineKeyboardButton("📊 Xizmatlar", callback_data="admin_smm_services"),
        ],
        [
            InlineKeyboardButton("📦 Buyurtmalar", callback_data="admin_smm_orders"),
            InlineKeyboardButton("📈 Statistika", callback_data="admin_smm_stats"),
        ],
        [
            InlineKeyboardButton("💰 API balans", callback_data="admin_smm_balance"),
            InlineKeyboardButton("🔄 Holat tekshirish", callback_data="admin_smm_check_status"),
        ],
    ]
    if show_markup:
        buttons.append([InlineKeyboardButton("⚙️ Ustama foizi", callback_data="admin_smm_markup")])
    return InlineKeyboardMarkup(buttons)


async def _fetch_api_balance_line() -> str:
    try:
        api = get_api()
        if api and getattr(api, "api_key", None):
            bal = await asyncio.to_thread(api.get_balance)
            return f"💰 API balans: <b>{_fmt(bal.balance)} {_esc(bal.currency)}</b>"
    except Exception as e:
        logger.warning("SMM API balansini olishda xatolik: %s", e)
    return ""


async def admin_smm_panel_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin reply keyboard dagi '📈 Nakrutka' tugmasi — asosiy panel"""
    if not await is_admin(update.effective_user.id):
        await update.message.reply_text("⛔️ Siz admin emassiz.")
        return

    context.user_data.pop("adm_action", None)
    balance_line = await _fetch_api_balance_line()
    await update.message.reply_text(
        _panel_text(balance_line),
        parse_mode="HTML",
        reply_markup=_admin_kbd(show_markup=True),
    )


async def admin_smm_panel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Inline 'admin_smm_panel' — asosiy panelga qaytish"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return

    context.user_data.pop("adm_action", None)
    balance_line = await _fetch_api_balance_line()
    await _safe_edit(query.message, _panel_text(balance_line), _admin_kbd(show_markup=True))


# ═════════════════════════════════════════════════════════════════════════════
# API XIZMATLARINI OLISH
# ═════════════════════════════════════════════════════════════════════════════

async def _admin_get_platform_services(platform_key: str):
    """Platforma xizmatlari. None = API sozlanmagan, [] = xizmat yo'q."""
    try:
        api = get_api()
        if api is None or not getattr(api, "api_key", None):
            return None
        services = await asyncio.to_thread(get_services_cached)
    except Exception as e:
        logger.warning("SMM xizmatlarni olishda xatolik: %s", e)
        return None
    filtered = filter_services_by_platform(services, platform_key)
    return [
        svc for svc in filtered
        if (svc.service_type or "").lower() in ORDERABLE_TYPES
    ]


async def _find_service(service_id: int):
    try:
        services = await asyncio.to_thread(get_services_cached)
    except Exception:
        return None
    for svc in services:
        if svc.service_id == service_id:
            return svc
    return None


def _platform_buttons(callback_prefix: str, back_callback: str = "admin_smm_panel"):
    buttons = []
    row = []
    for key, label_map in s.SMM_PLATFORMS.items():
        row.append(InlineKeyboardButton(
            label_map.get("uz", key.capitalize()),
            callback_data=f"{callback_prefix}{key}",
        ))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton("🔙 Orqaga", callback_data=back_callback)])
    return InlineKeyboardMarkup(buttons)


# ═════════════════════════════════════════════════════════════════════════════
# XIZMATLAR RO'YXATI
# ═════════════════════════════════════════════════════════════════════════════

async def admin_smm_services(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: platforma tanlash"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return
    await _safe_edit(
        query.message,
        "📊 <b>Xizmatlar ro'yxati</b>\n\nPlatformani tanlang:",
        _platform_buttons("admin_smm_svcplat_", "admin_smm_panel"),
    )


async def admin_smm_svc_plat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: platforma xizmatlari ro'yxati (narx holati bilan)"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return

    platform_key = query.data.replace("admin_smm_svcplat_", "")
    page = 0
    await _show_platform_services(query.message, platform_key, page)


async def _show_platform_services(message, platform_key: str, page: int):
    services = await _admin_get_platform_services(platform_key)
    plat_name = s.SMM_PLATFORMS.get(platform_key, {}).get("uz", platform_key)

    if services is None:
        await _safe_edit(
            message,
            "❌ SMM API sozlanmagan yoki javob bermadi.\n\n"
            ".env faylida SMM_API_KEY ni tekshiring.",
            InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Orqaga", callback_data="admin_smm_services"),
            ]]),
        )
        return
    if not services:
        await _safe_edit(
            message,
            f"❌ {plat_name} platformasida xizmatlar yo'q.",
            InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Orqaga", callback_data="admin_smm_services"),
            ]]),
        )
        return

    total = len(services)
    total_pages = (total - 1) // PER_PAGE
    page = max(0, min(page, total_pages))
    prices = await get_all_smm_service_prices()
    disabled = await get_disabled_smm_services()
    markup = await get_smm_markup()
    factor = 1.0 + markup / 100.0

    text = (
        f"📊 <b>{plat_name} xizmatlari</b> ({total} ta)\n"
        f"📄 {page + 1}/{total_pages + 1}\n"
        f"ℹ️ Standart ustama: <b>{_fmt(markup)}%</b>\n\n"
    )
    start = page * PER_PAGE
    for svc in services[start:start + PER_PAGE]:
        sale = prices.get(svc.service_id)
        api_unit = get_service_unit_price(svc)
        off = svc.service_id in disabled
        if sale is None:
            auto = round(api_unit * factor, 2)
            price_str = (
                f"asl: {_fmt(api_unit)} so'm | sotuv: <b>{_fmt(auto)} so'm</b> "
                f"<i>(ustama)</i>"
            )
        else:
            price_str = (
                f"asl: {_fmt(api_unit)} so'm | sotuv: <b>{_fmt(sale)} so'm</b> "
                f"<i>(qo'lda)</i>"
            )
        flag = " 🚫 <i>(o'chirilgan)</i>" if off else ""
        text += f"🏷 <code>{svc.service_id}</code> | {_esc(svc.name[:45])}{flag}\n   💵 {price_str}\n"

    buttons = []
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"admin_smm_svcpage_{platform_key}_{page - 1}"))
    if page < total_pages:
        nav.append(InlineKeyboardButton("➡️", callback_data=f"admin_smm_svcpage_{platform_key}_{page + 1}"))
    if nav:
        buttons.append(nav)
    buttons.append([InlineKeyboardButton(
        "🔙 Orqaga", callback_data="admin_smm_services",
    )])

    await _safe_edit(message, text, InlineKeyboardMarkup(buttons))


async def admin_smm_svcpage(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: xizmatlar sahifasi — admin_smm_svcpage_<platform>_<page>"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return
    parts = query.data.split("_")
    platform_key = parts[3]
    try:
        page = int(parts[4])
    except (IndexError, ValueError):
        page = 0
    await _show_platform_services(query.message, platform_key, page)


# ═════════════════════════════════════════════════════════════════════════════
# NARX BELGILASH
# ═════════════════════════════════════════════════════════════════════════════

async def admin_smm_pricing(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: narx belgilash — platforma tanlash"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return
    context.user_data.pop("adm_action", None)
    await _safe_edit(
        query.message,
        "⚙️ <b>Narx belgilash</b>\n\n"
        "Qaysi platforma xizmatlariga narx belgilaymiz?",
        _platform_buttons("admin_smm_priceplat_", "admin_smm_panel"),
    )


async def admin_smm_price_plat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: platforma → narx belgilash ro'yxati (0-sahifa)"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return
    platform_key = query.data.replace("admin_smm_priceplat_", "")
    await _show_price_list(query.message, platform_key, 0)


async def admin_smm_pricepage(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: narx tanlash sahifasi — admin_smm_pricepage_<platform>_<page>"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return
    parts = query.data.split("_")
    platform_key = parts[3]
    try:
        page = int(parts[4])
    except (IndexError, ValueError):
        page = 0
    await _show_price_list(query.message, platform_key, page)


async def _show_price_list(message, platform_key: str, page: int):
    services = await _admin_get_platform_services(platform_key)
    plat_name = s.SMM_PLATFORMS.get(platform_key, {}).get("uz", platform_key)
    back_kbd = InlineKeyboardMarkup([[
        InlineKeyboardButton("🔙 Orqaga", callback_data="admin_smm_pricing"),
    ]])

    if services is None:
        await _safe_edit(message, "❌ SMM API sozlanmagan yoki javob bermadi.", back_kbd)
        return
    if not services:
        await _safe_edit(message, f"❌ {plat_name} platformasida xizmatlar yo'q.", back_kbd)
        return

    total = len(services)
    total_pages = (total - 1) // PER_PAGE
    page = max(0, min(page, total_pages))
    prices = await get_all_smm_service_prices()
    disabled = await get_disabled_smm_services()
    markup = await get_smm_markup()
    factor = 1.0 + markup / 100.0

    text = (
        f"⚙️ <b>{plat_name} — narx belgilash</b>\n"
        f"📄 {page + 1}/{total_pages + 1} | Jami: <b>{total}</b> ta\n"
        f"ℹ️ Standart ustama: <b>{_fmt(markup)}%</b>\n\n"
        "Xizmatni tanlab, 1 ta uchun sotuv narxini so'mda belgilang.\n"
        "Qo'lda narx belgilanmasa, sotuv narxi asl narx + ustama bo'ladi.\n"
        "✅ — qo'lda narx, ▫️ — ustama bilan, 🚫 — sotuvdan o'chirilgan."
    )
    buttons = []
    start = page * PER_PAGE
    for svc in services[start:start + PER_PAGE]:
        sale = prices.get(svc.service_id)
        api_unit = get_service_unit_price(svc)
        if sale is not None:
            effective = sale
            mark = "✅"
        else:
            effective = round(api_unit * factor, 2)
            mark = "▫️"
        if svc.service_id in disabled:
            mark = "🚫"
        short_name = short_service_name(svc.name, max_len=28, category=svc.category)
        label = f"{mark} {short_name} — {_fmt(effective)} so'm"
        buttons.append([InlineKeyboardButton(
            label,
            callback_data=f"admin_smm_setprice_{svc.service_id}",
        )])

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"admin_smm_pricepage_{platform_key}_{page - 1}"))
    if page < total_pages:
        nav.append(InlineKeyboardButton("➡️", callback_data=f"admin_smm_pricepage_{platform_key}_{page + 1}"))
    if nav:
        buttons.append(nav)
    buttons.append([InlineKeyboardButton("🔙 Orqaga", callback_data="admin_smm_pricing")])

    await _safe_edit(message, text, InlineKeyboardMarkup(buttons))


async def admin_smm_setprice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: xizmat tanlandi → yangi sotuv narxini so'rash"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return

    try:
        service_id = int(query.data.replace("admin_smm_setprice_", ""))
    except ValueError:
        return

    service = await _find_service(service_id)
    if not service:
        await _safe_edit(
            query.message,
            "❌ Xizmat topilmadi (API ro'yxatida yo'q).",
            InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Orqaga", callback_data="admin_smm_pricing"),
            ]]),
        )
        return

    api_unit = get_service_unit_price(service)
    current = await get_smm_service_price(service_id)
    meta = await get_all_smm_service_meta()
    platform_key = (meta.get(service_id) or {}).get("platform") or (
        _guess_platform(service.category)
    )

    context.user_data["adm_action"] = PRICE_ACTION
    context.user_data["admin_smm_price_service_id"] = service_id
    context.user_data["admin_smm_price_platform"] = platform_key

    disabled = service_id in await get_disabled_smm_services()
    state_line = (
        "🚫 Holat: <b>sotuvdan o'chirilgan</b> (foydalanuvchilarga ko'rinmaydi)\n"
        if disabled else
        "✅ Holat: <b>sotuvda</b>\n"
    )
    toggle_label = "🔔 Sotuvga yoqish" if disabled else "🔕 Sotuvdan o'chirish"

    current_line = (
        f"💰 Joriy sotuv narxi: <b>{_fmt(current)} so'm</b>/1 ta\n"
        if current is not None else "💰 Joriy sotuv narxi: <i>belgilanmagan</i>\n"
    )
    text = (
        f"⚙️ <b>Narx belgilash</b>\n\n"
        f"📦 {_esc(service.name)}\n"
        f"🏷 ID: <code>{service.service_id}</code>\n"
        f"🔢 Min: {service.min_quantity} | Max: {service.max_quantity}\n"
        f"💵 Asl (API) narxi: <b>{_fmt(api_unit)} so'm</b>/1 ta\n"
        f"{current_line}"
        f"{state_line}\n"
        f"➕ Yangi sotuv narxini <b>so'mda</b> kiriting (1 ta uchun):\n"
        f"<i>masalan: 500, 1200, 15000</i>"
    )
    toggle_kbd = InlineKeyboardMarkup([
        [InlineKeyboardButton(toggle_label, callback_data=f"admin_smm_toggle_{service_id}")],
        [InlineKeyboardButton("❌ Bekor qilish", callback_data="admin_smm_panel")],
    ])
    await _safe_edit(query.message, text, toggle_kbd)
    await query.message.reply_text(
        "Sotuv narxini so'mda kiriting:",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("❌ Bekor qilish", callback_data="admin_smm_panel"),
        ]]),
    )


async def admin_smm_toggle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: xizmatni sotuvdan o'chirish / yoqish — admin_smm_toggle_<id>"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return
    try:
        service_id = int(query.data.replace("admin_smm_toggle_", ""))
    except ValueError:
        return

    disabled = await get_disabled_smm_services()
    if service_id in disabled:
        await remove_disabled_smm_service(service_id)
        state = "✅ Xizmat sotuvga yoqildi."
    else:
        await add_disabled_smm_service(service_id)
        state = "🔕 Xizmat sotuvdan o'chirildi — foydalanuvchilarga ko'rinmaydi."

    service = await _find_service(service_id)
    meta = await get_all_smm_service_meta()
    platform_key = (meta.get(service_id) or {}).get("platform") or (
        _guess_platform(service.category) if service else ""
    )
    text = (
        f"{state}\n\n"
        f"📦 {_esc(service.name) if service else str(service_id)}\n"
        f"🏷 ID: <code>{service_id}</code>"
    )
    kbd = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "⚙️ Narx belgilashga qaytish",
            callback_data=f"admin_smm_setprice_{service_id}",
        )],
        [InlineKeyboardButton(
            "📋 Ro'yxatga qaytish",
            callback_data=(
                f"admin_smm_priceplat_{platform_key}"
                if platform_key else "admin_smm_pricing"
            ),
        )],
    ])
    await _safe_edit(query.message, text, kbd)


async def admin_smm_setprice_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin narx kiritganda (admin_text_handler chaqiradi)."""
    user_id = update.effective_user.id
    if not await is_admin(user_id):
        return
    if context.user_data.get("adm_action") != PRICE_ACTION:
        return

    service_id = context.user_data.get("admin_smm_price_service_id")
    platform_key = context.user_data.get("admin_smm_price_platform") or ""

    raw = (update.message.text or "").strip().replace(" ", "").replace(",", "")
    cancel_btn = InlineKeyboardMarkup([[
        InlineKeyboardButton("❌ Bekor qilish", callback_data="admin_smm_panel"),
    ]])
    try:
        price = float(raw)
    except ValueError:
        await update.message.reply_text(
            "❌ Noto'g'ri son. Qaytadan kiriting:",
            reply_markup=cancel_btn,
        )
        return
    if not math.isfinite(price) or price <= 0:
        await update.message.reply_text(
            "❌ Narx 0 dan katta bo'lishi kerak. Qaytadan kiriting:",
            reply_markup=cancel_btn,
        )
        return

    service = await _find_service(service_id) if service_id else None
    api_unit = get_service_unit_price(service) if service else 0.0
    if not platform_key and service:
        platform_key = _guess_platform(service.category)

    await set_smm_service_price(service_id, price)
    await set_smm_service_meta(
        service_id, platform_key, service.name if service else str(service_id)
    )
    context.user_data.pop("adm_action", None)
    context.user_data.pop("admin_smm_price_service_id", None)
    context.user_data.pop("admin_smm_price_platform", None)

    warning = ""
    if api_unit and price < api_unit:
        warning = (
            f"\n⚠️ Diqqat: sotuv narxi ({_fmt(price)} so'm) asl narxdan "
            f"({_fmt(api_unit)} so'm) past — zarar!"
        )

    text = (
        f"✅ Narx saqlandi!\n\n"
        f"📦 {_esc(service.name) if service else str(service_id)}\n"
        f"💵 Asl narx: <b>{_fmt(api_unit)} so'm</b>\n"
        f"💰 Sotuv narxi: <b>{_fmt(price)} so'm</b>\n"
        f"📈 Foyda: <b>{_fmt(max(0, price - api_unit))} so'm</b>/1 ta"
        f"{warning}"
    )
    kbd = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "↩️ Narxni o'zgartirish",
            callback_data=f"admin_smm_setprice_{service_id}",
        )],
        [InlineKeyboardButton(
            "🗑 Qo'lda narxni o'chirish",
            callback_data=f"admin_smm_priceclear_{service_id}",
        )],
        [InlineKeyboardButton(
            "📋 Ro'yxatga qaytish",
            callback_data=(
                f"admin_smm_priceplat_{platform_key}"
                if platform_key else "admin_smm_pricing"
            ),
        )],
    ])
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=kbd)


async def admin_smm_priceclear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: xizmatning qo'lda belgilangan narxini o'chirish (avtomatik ustamaga qaytadi)"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return

    try:
        service_id = int(query.data.replace("admin_smm_priceclear_", ""))
    except ValueError:
        return

    meta = await get_all_smm_service_meta()
    platform_key = (meta.get(service_id) or {}).get("platform") or ""
    await del_smm_service_price(service_id)
    await del_smm_service_meta(service_id)
    context.user_data.pop("adm_action", None)
    context.user_data.pop("admin_smm_price_service_id", None)
    context.user_data.pop("admin_smm_price_platform", None)

    service = await _find_service(service_id)
    if service:
        markup = await get_smm_markup()
        auto_price = round(get_service_unit_price(service) * (1.0 + markup / 100.0), 2)
        hint = (
            f"Endi xizmat avtomatik ustama narxi bilan sotuvda qoladi: "
            f"<b>{_fmt(auto_price)} so'm</b>.\n"
            "Sotuvdan butunlay olib tashlash uchun «Sotuvdan o'chirish» tugmasini bosing."
        )
    else:
        hint = (
            "Xizmat avtomatik ustama narxi bilan ko'rinishi mumkin. "
            "Sotuvdan olib tashlash uchun «Sotuvdan o'chirish» tugmasini bosing."
        )

    text = (
        f"🗑 Qo'lda belgilangan narx o'chirildi.\n\n"
        f"🏷 ID: <code>{service_id}</code>\n"
        f"{hint}"
    )
    kbd = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "📋 Ro'yxatga qaytish",
            callback_data=f"admin_smm_priceplat_{platform_key}" if platform_key else "admin_smm_pricing",
        )],
    ])
    await _safe_edit(query.message, text, kbd)


# ═════════════════════════════════════════════════════════════════════════════
# BALANS
# ═════════════════════════════════════════════════════════════════════════════

async def admin_smm_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: SMM API balansi"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return

    try:
        api = get_api()
        if api is None or not getattr(api, "api_key", None):
            text = "❌ SMM API sozlanmagan.\n\n.env faylida SMM_API_KEY ni qo'shing."
        else:
            bal = await asyncio.to_thread(api.get_balance)
            text = (
                "💰 <b>SMM API Balans</b>\n\n"
                f"💵 Balans: <b>{_fmt(bal.balance)} {_esc(bal.currency)}</b>"
            )
    except Exception as e:
        logger.exception("SMM balans xatosi")
        text = f"❌ Xatolik: {_esc(str(e))}"

    await _safe_edit(query.message, text, admin_smm_back_kbd())


# ═════════════════════════════════════════════════════════════════════════════
# BUYURTMALAR
# ═════════════════════════════════════════════════════════════════════════════

async def admin_smm_orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: so'nggi buyurtmalar — admin_smm_orders / admin_smm_orders_page_<p>"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return

    p = 0
    if query.data.startswith("admin_smm_orders_page_"):
        try:
            p = max(0, int(query.data.replace("admin_smm_orders_page_", "")))
        except ValueError:
            p = 0

    orders = await get_smm_orders_page(limit=ORDERS_PER_PAGE + 1, offset=p * ORDERS_PER_PAGE)
    has_next = len(orders) > ORDERS_PER_PAGE
    orders = orders[:ORDERS_PER_PAGE]
    if not orders and p == 0:
        await _safe_edit(
            query.message,
            "📦 Hozircha nakrutka buyurtmalari yo'q.",
            InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Orqaga", callback_data="admin_smm_panel"),
            ]]),
        )
        return

    st_emoji = {"completed": "✅", "pending": "⏳", "partial": "⚠️", "canceled": "❌"}
    text = f"📦 <b>So'nggi nakrutka buyurtmalari</b>\n📄 {p + 1}\n\n"
    buttons = []
    for o in orders:
        status = (o.get("status") or "pending").lower()
        text += (
            f"{st_emoji.get(status, '❓')} <code>#{o['id']}</code> "
            f"(API <code>{_esc(o.get('smm_order_id') or '—')}</code>)\n"
            f"   📦 {_esc((o.get('service_name') or '')[:45])}\n"
            f"   👤 {o['user_id']} | 🔢 {o['quantity']} | 💵 {_fmt(o['sale_price'])} so'm\n"
            f"   📅 {str(o.get('created_at') or '')[:16]}\n\n"
        )
        buttons.append([InlineKeyboardButton(
            f"{st_emoji.get(status, '❓')} #{o['id']} · {html.unescape(o.get('service_name') or '')[:25]}",
            callback_data=f"admin_smm_order_{o['id']}",
        )])

    nav = []
    if p > 0:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"admin_smm_orders_page_{p - 1}"))
    if has_next:
        nav.append(InlineKeyboardButton("➡️", callback_data=f"admin_smm_orders_page_{p + 1}"))
    if nav:
        buttons.append(nav)
    buttons.append([InlineKeyboardButton("🔙 Orqaga", callback_data="admin_smm_panel")])

    await _safe_edit(query.message, text, InlineKeyboardMarkup(buttons))


async def admin_smm_order_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: bitta buyurtma tafsiloti — admin_smm_order_<id>"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return
    try:
        order_id = int(query.data.replace("admin_smm_order_", ""))
    except ValueError:
        return
    order = await get_smm_order(order_id)
    if not order:
        await _safe_edit(
            query.message, "❌ Buyurtma topilmadi.",
            InlineKeyboardMarkup([[
                InlineKeyboardButton("🔙 Orqaga", callback_data="admin_smm_orders"),
            ]]),
        )
        return

    text = (
        f"📦 <b>Buyurtma #{order['id']}</b>\n\n"
        f"🆔 API ID: <code>{_esc(order.get('smm_order_id') or '—')}</code>\n"
        f"👤 Foydalanuvchi: <code>{order['user_id']}</code>\n"
        f"📦 Xizmat: {_esc(order.get('service_name') or '')} (<code>{order.get('service_id')}</code>)\n"
        f"🌐 Platforma: {_esc(order.get('platform') or '—')}\n"
        f"🔗 Link: <code>{_esc(order.get('link') or '')}</code>\n"
        f"🔢 Miqdor: {order.get('quantity')}\n"
        f"💵 Sotuv narxi: {_fmt(order.get('sale_price'))} so'm\n"
        f"💵 Tan narx: {_fmt(order.get('api_cost'))} so'm\n"
        f"📊 Holat: {_esc(order.get('status') or 'pending')}\n"
        f"⌛ Qolgan: {order.get('remains') if order.get('remains') is not None else '—'}\n"
        f"📅 {str(order.get('created_at') or '')[:16]}"
    )
    kbd = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "🔄 Holatni yangilash",
            callback_data=f"admin_smm_order_refresh_{order_id}",
        )],
        [InlineKeyboardButton("🔙 Buyurtmalar", callback_data="admin_smm_orders")],
    ])
    await _safe_edit(query.message, text, kbd)


async def admin_smm_order_refresh(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: buyurtma holatini API dan yangilash"""
    query = update.callback_query
    if not await is_admin(query.from_user.id):
        await query.answer()
        return
    try:
        order_id = int(query.data.replace("admin_smm_order_refresh_", ""))
    except ValueError:
        await query.answer()
        return
    order = await get_smm_order(order_id)
    if not order:
        await query.answer("❌ Buyurtma topilmadi.", show_alert=True)
        return

    status = await _refresh_order_status(order)
    if status is None:
        await query.answer("❌ API javob bermadi.", show_alert=True)
        return

    await query.answer(f"📊 {status}")
    order = await get_smm_order(order_id) or order
    text = (
        f"📦 <b>Buyurtma #{order['id']}</b>\n\n"
        f"🆔 API ID: <code>{_esc(order.get('smm_order_id') or '—')}</code>\n"
        f"👤 Foydalanuvchi: <code>{order['user_id']}</code>\n"
        f"📦 Xizmat: {_esc(order.get('service_name') or '')}\n"
        f"🔢 Miqdor: {order.get('quantity')}\n"
        f"💵 Sotuv narxi: {_fmt(order.get('sale_price'))} so'm\n"
        f"💵 Tan narx: {_fmt(order.get('api_cost'))} so'm\n"
        f"📊 Holat: {_esc(order.get('status') or 'pending')}\n"
        f"⌛ Qolgan: {order.get('remains') if order.get('remains') is not None else '—'}"
    )
    kbd = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "🔄 Holatni yangilash",
            callback_data=f"admin_smm_order_refresh_{order_id}",
        )],
        [InlineKeyboardButton("🔙 Buyurtmalar", callback_data="admin_smm_orders")],
    ])
    try:
        await query.message.edit_text(text, parse_mode="HTML", reply_markup=kbd)
    except Exception:
        pass


# ═════════════════════════════════════════════════════════════════════════════
# STATISTIKA
# ═════════════════════════════════════════════════════════════════════════════

async def admin_smm_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: nakrutka statistikasi — tushum, tan narx, foyda alohida"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return

    if query.data == "admin_smm_stats_today":
        period = 1
    elif query.data == "admin_smm_stats_7d":
        period = 7
    elif query.data == "admin_smm_stats_30d":
        period = 30
    else:
        period = None

    stats = await get_smm_stats(period)

    text = (
        "📈 <b>Nakrutka statistikasi</b>\n\n"
        f"🛒 Buyurtmalar: <b>{stats['orders']}</b> ta\n"
        f"👥 Xaridorlar: <b>{stats['buyers']}</b> ta\n"
        f"💰 Tushum: <b>{_fmt(stats['revenue'])} so'm</b>\n"
        f"💵 Tan narx: <b>{_fmt(stats['cost'])} so'm</b>\n"
        f"📈 Sof foyda: <b>{_fmt(stats['profit'])} so'm</b>\n"
        f"🧾 O'rtacha chek: <b>{_fmt(stats['avg_check'])} so'm</b>\n"
    )

    if stats["by_platform"]:
        text += "\n📊 <b>Platformalar bo'yicha:</b>\n"
        for row in stats["by_platform"]:
            text += (
                f"  • {_esc(row['platform'] or '—')}: {row['count']} ta, "
                f"foyda {_fmt(row['profit'])} so'm\n"
            )

    if stats["top_services"]:
        text += "\n🏆 <b>Top xizmatlar:</b>\n"
        for row in stats["top_services"]:
            text += f"  • {_esc((row['service_name'] or '')[:40])}: {row['count']} ta\n"

    period_buttons = [
        InlineKeyboardButton("Bugun", callback_data="admin_smm_stats_today"),
        InlineKeyboardButton("7 kun", callback_data="admin_smm_stats_7d"),
        InlineKeyboardButton("30 kun", callback_data="admin_smm_stats_30d"),
        InlineKeyboardButton("Jami", callback_data="admin_smm_stats_all"),
    ]
    buttons = [period_buttons, [InlineKeyboardButton("🔙 Orqaga", callback_data="admin_smm_panel")]]

    await _safe_edit(query.message, text, InlineKeyboardMarkup(buttons))


# ═════════════════════════════════════════════════════════════════════════════
# HOLAT TEKSHIRISH (matn orqali)
# ═════════════════════════════════════════════════════════════════════════════

async def admin_smm_markup(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: standart ustama foizini ko'rish va o'zgartirish"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return

    current = await get_smm_markup()
    context.user_data["adm_action"] = MARKUP_ACTION
    await _safe_edit(
        query.message,
        f"⚙️ <b>Ustama foizi</b>\n\n"
        f"Joriy qiymat: <b>{_fmt(current)}%</b>\n\n"
        f"Bu foiz asl (API) narxiga qo'shiladi. Admin alohida narx belgilamagan "
        f"barcha xizmatlar shu ustama bilan sotiladi.\n\n"
        f"Yangi foizni kiriting (masalan: 30, 12.5, 75):",
        InlineKeyboardMarkup([[
            InlineKeyboardButton("❌ Bekor qilish", callback_data="admin_smm_panel"),
        ]]),
    )


async def admin_smm_markup_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin ustama foizini matn sifatida kiritganda (admin_text_handler chaqiradi)."""
    if not await is_admin(update.effective_user.id):
        return
    if context.user_data.get("adm_action") != MARKUP_ACTION:
        return

    raw = (update.message.text or "").strip().replace(" ", "").replace(",", "").replace("%", "")
    cancel_btn = InlineKeyboardMarkup([[
        InlineKeyboardButton("❌ Bekor qilish", callback_data="admin_smm_panel"),
    ]])
    try:
        percent = float(raw)
    except ValueError:
        await update.message.reply_text(
            "❌ Noto'g'ri son. Qaytadan kiriting (masalan: 30):",
            reply_markup=cancel_btn,
        )
        return
    if not math.isfinite(percent) or percent <= 0:
        await update.message.reply_text(
            "❌ Foiz 0 dan katta bo'lishi kerak. Qaytadan kiriting:",
            reply_markup=cancel_btn,
        )
        return

    await set_smm_markup(percent)
    context.user_data.pop("adm_action", None)

    await update.message.reply_text(
        f"✅ Ustama foizi <b>{_fmt(percent)}%</b> ga o'zgartirildi.\n\n"
        f"Endi alohida narx belgilanmagan xizmatlar asl narx + {_fmt(percent)}% "
        f"bilan sotiladi.",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("🔙 Admin panel", callback_data="admin_smm_panel"),
        ]]),
    )


async def admin_smm_check_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: buyurtma holatini API dan tekshirish — ID so'raladi"""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return

    context.user_data["adm_action"] = ORDER_LOOKUP_ACTION
    await _safe_edit(
        query.message,
        "🔄 <b>Holat tekshirish</b>\n\n"
        "Buyurtma ID raqamini kiriting (API ID yoki lokal #ID):",
        InlineKeyboardMarkup([[
            InlineKeyboardButton("❌ Bekor qilish", callback_data="admin_smm_panel"),
        ]]),
    )


async def admin_smm_check_order_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin buyurtma ID sini matn sifatida kiritganda (admin_text_handler chaqiradi)."""
    if not await is_admin(update.effective_user.id):
        return
    if context.user_data.get("adm_action") != ORDER_LOOKUP_ACTION:
        return

    raw = (update.message.text or "").strip().replace("#", "").replace(" ", "")
    cancel_btn = InlineKeyboardMarkup([[
        InlineKeyboardButton("❌ Bekor qilish", callback_data="admin_smm_panel"),
    ]])
    if not raw.isdigit() or int(raw) <= 0:
        await update.message.reply_text("❌ Noto'g'ri ID. Raqam kiriting:", reply_markup=cancel_btn)
        return

    order_id = int(raw)
    order = await get_smm_order_by_smm_id(str(order_id)) or await get_smm_order(order_id)
    if not order:
        await update.message.reply_text(
            "❌ Buyurtma topilmadi. Boshqa ID kiriting yoki bekor qiling:",
            reply_markup=cancel_btn,
        )
        return

    status = await _refresh_order_status(order)
    if status is None:
        await update.message.reply_text(
            "❌ API dan holatni olishda xatolik. Qaytadan urinib ko'ring:",
            reply_markup=cancel_btn,
        )
        return

    order = await get_smm_order(order["id"]) or order
    context.user_data.pop("adm_action", None)
    text = (
        f"🔄 <b>Buyurtma #{order['id']} holati</b>\n\n"
        f"🆔 API ID: <code>{_esc(order.get('smm_order_id') or '—')}</code>\n"
        f"👤 Foydalanuvchi: <code>{order['user_id']}</code>\n"
        f"📦 {_esc(order.get('service_name') or '')}\n"
        f"🔢 Miqdor: {order.get('quantity')}\n"
        f"📊 Holat: <b>{_esc(order.get('status') or 'pending')}</b>\n"
        f"⌛ Qolgan: {order.get('remains') if order.get('remains') is not None else '—'}"
    )
    await update.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("🔙 Admin panel", callback_data="admin_smm_panel"),
        ]]),
    )


async def _refresh_order_status(order: dict):
    smm_order_id = order.get("smm_order_id")
    if not smm_order_id:
        return None
    try:
        api = get_api()
        if api is None or not getattr(api, "api_key", None):
            return None
        status = await asyncio.to_thread(api.get_order_status, int(smm_order_id))
    except Exception as e:
        logger.warning("SMM holatini tekshirishda xatolik (%s): %s", smm_order_id, e)
        return None
    await update_smm_order_status(str(smm_order_id), status.status, remains=status.remains)
    return status.status


# ═════════════════════════════════════════════════════════════════════════════
# CALLBACK ROUTER (aniqroqdan umumiyroqqa qarab)
# ═════════════════════════════════════════════════════════════════════════════

_EXACT = {
    "admin_smm_panel": admin_smm_panel_callback,
    "admin_smm_services": admin_smm_services,
    "admin_smm_pricing": admin_smm_pricing,
    "admin_smm_balance": admin_smm_balance,
    "admin_smm_orders": admin_smm_orders,
    "admin_smm_stats": admin_smm_stats,
    "admin_smm_stats_today": admin_smm_stats,
    "admin_smm_stats_7d": admin_smm_stats,
    "admin_smm_stats_30d": admin_smm_stats,
    "admin_smm_stats_all": admin_smm_stats,
    "admin_smm_check_status": admin_smm_check_status,
    "admin_smm_markup": admin_smm_markup,
}

_PREFIX = [
    ("admin_smm_svcplat_", admin_smm_svc_plat),
    ("admin_smm_svcpage_", admin_smm_svcpage),
    ("admin_smm_priceplat_", admin_smm_price_plat),
    ("admin_smm_pricepage_", admin_smm_pricepage),
    ("admin_smm_setprice_", admin_smm_setprice),
    ("admin_smm_toggle_", admin_smm_toggle),
    ("admin_smm_priceclear_", admin_smm_priceclear),
    ("admin_smm_orders_page_", admin_smm_orders),
    ("admin_smm_order_refresh_", admin_smm_order_refresh),
    ("admin_smm_order_", admin_smm_order_detail),
]


async def admin_smm_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin SMM callbacklar markaziy routeri."""
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return

    data = query.data

    handler = _EXACT.get(data)
    if handler is None:
        for prefix, candidate in _PREFIX:
            if data.startswith(prefix):
                handler = candidate
                break

    if handler is None:
        await query.message.reply_text(f"❌ Noma'lum amal: {_esc(data)}")
        return

    # Inline navigatsiyada eski matn kiritish holatlari qolib ketmasligi uchun tozalanadi.
    # Kerakli handlerlar (setprice, markup, check_status) o'z adm_action ini quyida qayta o'rnatadi.
    context.user_data.pop("adm_action", None)
    context.user_data.pop("admin_smm_price_service_id", None)
    context.user_data.pop("admin_smm_price_platform", None)
    await handler(update, context)


def admin_smm_back_kbd():
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("🔙 Orqaga", callback_data="admin_smm_panel"),
    ]])


# ═════════════════════════════════════════════════════════════════════════════
# YORDAMCHILAR
# ═════════════════════════════════════════════════════════════════════════════

async def _safe_edit(message, text, keyboard, parse_mode: str | None = "HTML"):
    """Inline xabarni tahrirlash; imkonsiz bo'lsa yangi xabar yuborish."""
    markup = keyboard if isinstance(keyboard, (InlineKeyboardMarkup,)) else keyboard
    try:
        await message.edit_text(text, parse_mode=parse_mode, reply_markup=markup)
        return
    except Exception as e:
        if "Message is not modified" in str(e):
            return
    try:
        await message.reply_text(text, parse_mode=parse_mode, reply_markup=markup)
    except Exception:
        pass


def _guess_platform(category: str) -> str:
    cat = (category or "").lower()
    for key, token in s.SMM_PLATFORM_TOKENS.items():
        if token.lower() in cat:
            return key
    return ""


def _fmt(value) -> str:
    try:
        v = float(value)
        if v == int(v):
            return f"{int(v):,}"
        return f"{v:,.2f}"
    except (TypeError, ValueError):
        return str(value)


def _esc(text: str) -> str:
    return (str(text or "")
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;"))

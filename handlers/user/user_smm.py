"""
SMM nakrutka xizmatlari — USER handlerlari

Oqim (raqam sotib olishdagidek):
1. 📈 Nakrutka → platformalar (inline)
2. Platforma → admin narx belgilagan xizmatlar (sahifalangan)
3. Xizmat → havola so'raladi
4. Havola → miqdor so'raladi (paketda o'tkazib yuboriladi)
5. Miqdor → tasdiqlash (balans tekshiriladi)
6. Tasdiq → balans yechiladi → API ga buyurtma → bazaga yoziladi (xatoda pul qaytariladi)
7. 📦 Buyurtmalarim → ro'yxat, batafsil va holatni yangilash
"""
import asyncio
import html
import logging

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

import strings as s
import database as db
from handlers.user.user_core import _get_lang, ensure_subscribed, ensure_subscribed_callback
from helpers import smm_main_keyboard, smm_back_keyboard
from handlers.user import smm_hints
from handlers.user.smm_labels import short_service_name, legend_for_labels, display_service_name
from smm_api import (
    get_api,
    filter_services_by_platform,
    get_services_cached,
    get_service_unit_price,
    OrderType,
)

logger = logging.getLogger(__name__)

PER_PAGE = 8
ORDERS_PER_PAGE = 5

# Buyurtma berish mumkin bo'lgan API turlari (Poll uchun answer_number, Custom
# Comments uchun kommentlar ro'yxati kerak — bular hozircha yig'ilmaydi)
ORDERABLE_TYPES = {"default", "package", "subscriptions"}


# ═══════════════════════════════════════════════════════════════════════════════
# ASOSIY MENYU
# ═══════════════════════════════════════════════════════════════════════════════

async def smm_start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """📈 Nakrutka tugmasi / /nakrutka buyrug'i"""
    user_id = update.effective_user.id
    lang = await _get_lang(user_id)

    if update.message and not await ensure_subscribed(update, context, action="nakrutka"):
        return

    _clear_smm_data(context)
    for key in ("adm_action", "support_waiting", "awaiting_deposit_amount", "user_action"):
        context.user_data.pop(key, None)
    await _show_main(update.message, user_id, lang)


async def smm_back_to_main_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Asosiy nakrutka menyusiga qaytish"""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = await _get_lang(user_id)
    _clear_smm_data(context)
    await _show_main(query.message, user_id, lang, edit=True)


async def _show_main(message, user_id: int, lang: str, edit: bool = False):
    user = await db.get_user(user_id)
    balance = float(user["balance"]) if user else 0.0
    text = s.NAKRUTKA_MAIN.get(lang, s.NAKRUTKA_MAIN["uz"]).format(
        balance=_fmt(balance)
    )
    keyboard = smm_main_keyboard(lang)
    if edit:
        try:
            await message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
            return
        except Exception:
            pass
    await message.reply_text(text, parse_mode="HTML", reply_markup=keyboard)


# ═══════════════════════════════════════════════════════════════════════════════
# PLATFORMA → XIZMATLAR
# ═══════════════════════════════════════════════════════════════════════════════

async def smm_platform_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Platforma tanlandi → sotuvdagi xizmatlar ro'yxati"""
    query = update.callback_query
    if not await ensure_subscribed_callback(update, context):
        return
    await query.answer()
    lang = await _get_lang(query.from_user.id)
    platform_key = query.data.replace("smm_platform_", "").strip()
    _clear_smm_data(context)
    context.user_data["smm_platform"] = platform_key
    await _show_services_page(query.message, lang, platform_key, 0, edit=True)


async def smm_service_page_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sahifalash: smm_page_<platform>_<page>"""
    query = update.callback_query
    await query.answer()
    lang = await _get_lang(query.from_user.id)
    parts = query.data.split("_")
    platform_key = parts[2]
    try:
        page = int(parts[3])
    except (IndexError, ValueError):
        page = 0
    await _show_services_page(query.message, lang, platform_key, page, edit=True)


async def _get_sellable_services(platform_key: str):
    """Platforma xizmatlari va sotuv narxlari.

    Sotuv narxi: admin belgilagan narx (agar bor bo'lsa), aks holda
    asl API narxi + standart ustama (default 30%).

    Qaytaradi: (services, prices, error)
    error = "no_api" | "api_error" | None
    """
    try:
        api = get_api()
        if api is None or not getattr(api, "api_key", None):
            return [], {}, "no_api"
        all_services = await asyncio.to_thread(get_services_cached)
    except Exception as e:
        logger.warning("SMM xizmatlarni olishda xatolik: %s", e)
        return [], {}, "api_error"

    admin_prices = await db.get_all_smm_service_prices()
    disabled = await db.get_disabled_smm_services()
    markup = await db.get_smm_markup()
    factor = 1.0 + markup / 100.0

    result = []
    prices: dict[int, float] = {}
    for svc in filter_services_by_platform(all_services, platform_key):
        if (svc.service_type or "").lower() not in ORDERABLE_TYPES:
            continue
        if svc.service_id in disabled:
            continue
        sale = admin_prices.get(svc.service_id)
        if sale is None:
            sale = round(get_service_unit_price(svc) * factor, 2)
            if sale <= 0:
                continue
        prices[svc.service_id] = float(sale)
        result.append(svc)
    return result, prices, None


async def _show_services_page(message, lang: str, platform_key: str, page: int, edit: bool):
    services, prices, error = await _get_sellable_services(platform_key)
    platform_name = s.SMM_PLATFORMS.get(platform_key, {}).get(lang, platform_key.capitalize())

    if error == "no_api":
        text = s.NAKRUTKA_API_NOT_CONFIGURED.get(lang, s.NAKRUTKA_API_NOT_CONFIGURED["uz"])
        keyboard = smm_back_keyboard(lang)
    elif error:
        text = s.NAKRUTKA_ERROR.get(lang, s.NAKRUTKA_ERROR["uz"]).format(
            error="API bilan bog'lanishda xatolik"
        )
        keyboard = smm_back_keyboard(lang)
    elif not services:
        text = s.NAKRUTKA_NO_SERVICES.get(lang, s.NAKRUTKA_NO_SERVICES["uz"])
        keyboard = smm_back_keyboard(lang)
    else:
        total = len(services)
        total_pages = (total - 1) // PER_PAGE
        page = max(0, min(page, total_pages))
        start = page * PER_PAGE
        page_services = services[start:start + PER_PAGE]

        buttons = []
        short_labels = []
        for svc in page_services:
            price = prices[svc.service_id]
            short_name = short_service_name(svc.name, category=svc.category)
            short_labels.append(short_name)
            label = f"{short_name} — {_fmt(price)} so'm"
            buttons.append([InlineKeyboardButton(
                label, callback_data=f"smm_svc_{svc.service_id}"
            )])

        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton("⬅️", callback_data=f"smm_page_{platform_key}_{page - 1}"))
        if page < total_pages:
            nav.append(InlineKeyboardButton("➡️", callback_data=f"smm_page_{platform_key}_{page + 1}"))
        if nav:
            buttons.append(nav)
        buttons.append([InlineKeyboardButton(
            s.NAKRUTKA_BACK_BTN.get(lang, s.NAKRUTKA_BACK_BTN["uz"]),
            callback_data="smm_back_to_main",
        )])

        header = s.NAKRUTKA_SERVICES_HEADER.get(lang, s.NAKRUTKA_SERVICES_HEADER["uz"]).format(
            platform=platform_name
        )
        # Qisqartmalar izohi platforma xizmatlarining barcha qisqartirilgan
        # nomlaridan hisoblanadi — har sahifada ko'rinadi (TG/INSTA kirmaydi).
        all_short = [short_service_name(svc.name, category=svc.category) for svc in services]
        legend = legend_for_labels(all_short)

        text = header
        if legend:
            text += f"<i>{legend}</i>\n\n"
        text += f"📄 {page + 1}/{total_pages + 1} | Jami: <b>{total}</b> ta xizmat"

        keyboard = InlineKeyboardMarkup(buttons)

    if edit:
        try:
            await message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
            return
        except Exception:
            pass
    await message.reply_text(text, parse_mode="HTML", reply_markup=keyboard)


# ═══════════════════════════════════════════════════════════════════════════════
# XIZMAT TANLASH → HAVOLA SO'RASH
# ═══════════════════════════════════════════════════════════════════════════════

async def smm_service_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Xizmat tanlandi → ma'lumot ko'rsatib, havola so'raymiz"""
    query = update.callback_query
    if not await ensure_subscribed_callback(update, context):
        return
    await query.answer()
    user_id = query.from_user.id
    lang = await _get_lang(user_id)

    try:
        service_id = int(query.data.replace("smm_svc_", ""))
    except ValueError:
        return

    service = await _find_service(service_id)
    if not service:
        await _safe_edit_or_send(
            query.message,
            s.NAKRUTKA_SERVICE_NOT_FOUND.get(lang, s.NAKRUTKA_SERVICE_NOT_FOUND["uz"]),
            smm_back_keyboard(lang),
        )
        return

    platform_key = context.user_data.get("smm_platform") or ""

    # Sotuvdan o'chirilgan yoki qo'llab-quvvatlanmaydigan turdagi xizmat sotilmaydi
    if (
        (service.service_type or "").lower() not in ORDERABLE_TYPES
        or service_id in await db.get_disabled_smm_services()
    ):
        await _safe_edit_or_send(
            query.message,
            s.NAKRUTKA_NO_PRICE.get(lang, s.NAKRUTKA_NO_PRICE["uz"]),
            smm_back_keyboard(lang),
        )
        return

    # Narx: admin narxi bo'lsa u, aks holda asl narx + ustama
    price = await db.get_smm_service_price(service_id)
    if price is None:
        markup = await db.get_smm_markup()
        price = round(get_service_unit_price(service) * (1.0 + markup / 100.0), 2)
        if price <= 0:
            await _safe_edit_or_send(
                query.message,
                s.NAKRUTKA_NO_PRICE.get(lang, s.NAKRUTKA_NO_PRICE["uz"]),
                smm_back_keyboard(lang),
            )
            return
    _clear_smm_data(context)
    display_name = display_service_name(service.name, service.category)
    context.user_data.update({
        "smm_service_id": service.service_id,
        "smm_service_name": service.name,
        "smm_display_name": display_name,
        "smm_service_type": service.service_type,
        "smm_platform": platform_key or await _platform_of(service_id),
        "smm_min": service.min_quantity,
        "smm_max": service.max_quantity,
        "smm_unit_price": float(price),
        "smm_waiting_link": True,
    })

    info = s.NAKRUTKA_SERVICE_INFO.get(lang, s.NAKRUTKA_SERVICE_INFO["uz"]).format(
        name=_esc(display_name),
        type=_esc(service.service_type),
        category=_esc(service.category),
        rate=_fmt(price),
        min=service.min_quantity,
        max=service.max_quantity,
        refill="✅" if service.has_refill else "❌",
        cancel="✅" if service.has_cancel else "❌",
    )
    # Taxminiy bajarilish vaqti va xizmatga xos ogohlantirish
    info += "\n" + s.NAKRUTKA_ETA.get(lang, s.NAKRUTKA_ETA["uz"])
    hint = smm_hints.build_hint(service.name, service.service_type, lang)
    if hint:
        info += "\n\n" + hint

    kbd = InlineKeyboardMarkup([[
        InlineKeyboardButton(
            s.NAKRUTKA_CANCEL_BTN.get(lang, s.NAKRUTKA_CANCEL_BTN["uz"]),
            callback_data="smm_cancel",
        )
    ]])

    # Info + link so'rovi bitta xabarda: eski xabarni tahrirlab, so'rovni reply
    # sifatida yuboramiz (inline tugma bilan bekor qilish).
    await _safe_edit_or_send(query.message, info, None, parse_mode="HTML")
    if _is_package(service.service_type):
        full_min, full_max = _effective_minmax(service)
    else:
        full_min, full_max = service.min_quantity, service.max_quantity
    ask = s.NAKRUTKA_ASK_LINK_TITLE.get(lang, s.NAKRUTKA_ASK_LINK_TITLE["uz"]).format(
        name=_esc(display_name),
        unit_price=_fmt(price),
        min=full_min,
        max=full_max,
    )
    await query.message.reply_text(ask, parse_mode="HTML", reply_markup=kbd)


async def _find_service(service_id: int):
    try:
        services = await asyncio.to_thread(get_services_cached)
    except Exception as e:
        logger.warning("SMM xizmat topishda xatolik: %s", e)
        return None
    for svc in services:
        if svc.service_id == service_id:
            return svc
    return None


async def _platform_of(service_id: int) -> str:
    meta = await db.get_all_smm_service_meta()
    info = meta.get(service_id)
    if info and info.get("platform"):
        return info["platform"]
    return ""


def _is_package(service_type: str) -> bool:
    return (service_type or "").lower() == "package"


def _effective_minmax(service) -> tuple[int, int]:
    """Paket xizmatlarida miqdor 1 ta paket."""
    if _is_package(service.service_type):
        return 1, 1
    return service.min_quantity, service.max_quantity


# ═══════════════════════════════════════════════════════════════════════════════
# HAVOLA KIRITISH
# ═══════════════════════════════════════════════════════════════════════════════

async def smm_link_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Foydalanuvchi havola yuborganda"""
    if not context.user_data.get("smm_waiting_link"):
        return
    text = (update.message.text or "").strip()
    if text.lower() in {t.lower() for t in s.MENU_CANCEL.values()}:
        return  # universal_text_handler boshqaradi

    user_id = update.effective_user.id
    lang = await _get_lang(user_id)

    if not (text.startswith("http://") or text.startswith("https://")) or len(text) < 10 or " " in text:
        await update.message.reply_text(
            s.NAKRUTKA_INVALID_LINK.get(lang, s.NAKRUTKA_INVALID_LINK["uz"]),
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    s.NAKRUTKA_CANCEL_BTN.get(lang, s.NAKRUTKA_CANCEL_BTN["uz"]),
                    callback_data="smm_cancel",
                )
            ]]),
        )
        return

    context.user_data["smm_link"] = text
    context.user_data["smm_waiting_link"] = False

    # Paket: miqdor 1, to'g'ridan-to'g'ri tasdiqlashga
    if _is_package(context.user_data.get("smm_service_type", "")):
        await _ask_confirm(update.message, context, user_id, lang, quantity=1)
        return

    context.user_data["smm_waiting_quantity"] = True
    unit_price = context.user_data.get("smm_unit_price", 0)
    ask = s.NAKRUTKA_ASK_QUANTITY.get(lang, s.NAKRUTKA_ASK_QUANTITY["uz"]).format(
        name=_esc(context.user_data.get("smm_display_name") or context.user_data.get("smm_service_name", "?")),
        link=_esc(text),
        unit_price=_fmt(unit_price),
        min=context.user_data.get("smm_min", 0),
        max=context.user_data.get("smm_max", 0),
    )
    await update.message.reply_text(
        ask,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton(
                s.NAKRUTKA_CANCEL_BTN.get(lang, s.NAKRUTKA_CANCEL_BTN["uz"]),
                callback_data="smm_cancel",
            )
        ]]),
    )


# ═══════════════════════════════════════════════════════════════════════════════
# MIQDOR KIRITISH
# ═══════════════════════════════════════════════════════════════════════════════

async def smm_quantity_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Foydalanuvchi miqdorni yuborganda"""
    if not context.user_data.get("smm_waiting_quantity"):
        return
    user_id = update.effective_user.id
    lang = await _get_lang(user_id)

    raw = (update.message.text or "").strip().replace(" ", "").replace(",", "")
    cancel_btn = InlineKeyboardMarkup([[
        InlineKeyboardButton(
            s.NAKRUTKA_CANCEL_BTN.get(lang, s.NAKRUTKA_CANCEL_BTN["uz"]),
            callback_data="smm_cancel",
        )
    ]])

    try:
        quantity = int(raw)
    except ValueError:
        await update.message.reply_text(
            s.NAKRUTKA_INVALID_QUANTITY.get(lang, s.NAKRUTKA_INVALID_QUANTITY["uz"]).format(
                message="Faqat son kiriting!"
            ),
            reply_markup=cancel_btn,
        )
        return

    min_qty = context.user_data.get("smm_min", 0)
    max_qty = context.user_data.get("smm_max", 0)
    if quantity < min_qty:
        await update.message.reply_text(
            s.NAKRUTKA_INVALID_QUANTITY.get(lang, s.NAKRUTKA_INVALID_QUANTITY["uz"]).format(
                message=f"Minimal miqdor: {min_qty}"
            ),
            reply_markup=cancel_btn,
        )
        return
    if quantity > max_qty:
        await update.message.reply_text(
            s.NAKRUTKA_INVALID_QUANTITY.get(lang, s.NAKRUTKA_INVALID_QUANTITY["uz"]).format(
                message=f"Maksimal miqdor: {max_qty}"
            ),
            reply_markup=cancel_btn,
        )
        return

    context.user_data["smm_waiting_quantity"] = False
    await _ask_confirm(update.message, context, user_id, lang, quantity=quantity)


async def _ask_confirm(message, context, user_id: int, lang: str, quantity: int):
    """Tasdiqlash xabarini yuborish (balans tekshiriladi)."""
    unit_price = float(context.user_data.get("smm_unit_price", 0))
    link = context.user_data.get("smm_link", "")
    name = context.user_data.get("smm_display_name") or context.user_data.get("smm_service_name", "?")
    cost = round(unit_price * quantity, 4)

    user = await db.get_user(user_id)
    balance = float(user["balance"]) if user else 0.0

    if balance < cost:
        diff = cost - balance
        text = s.NAKRUTKA_INSUFFICIENT.get(lang, s.NAKRUTKA_INSUFFICIENT["uz"]).format(
            cost=_fmt(cost), balance=_fmt(balance), diff=_fmt(diff)
        )
        kbd = InlineKeyboardMarkup([
            [InlineKeyboardButton(
                s.ACCOUNT_DEPOSIT_BTN.get(lang, s.ACCOUNT_DEPOSIT_BTN["uz"]),
                callback_data="start_deposit",
            )],
            [InlineKeyboardButton(
                s.NAKRUTKA_CANCEL_BTN.get(lang, s.NAKRUTKA_CANCEL_BTN["uz"]),
                callback_data="smm_cancel",
            )],
        ])
        await message.reply_text(text, parse_mode="HTML", reply_markup=kbd)
        return

    context.user_data["smm_quantity"] = quantity
    context.user_data["smm_cost"] = cost
    context.user_data["smm_waiting_quantity"] = False

    confirm_text = s.NAKRUTKA_CONFIRM.get(lang, s.NAKRUTKA_CONFIRM["uz"]).format(
        name=_esc(name),
        link=_esc(link),
        quantity=quantity,
        cost=_fmt(cost),
        balance=_fmt(balance),
    )
    await message.reply_text(
        confirm_text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton(
                s.NAKRUTKA_CONFIRM_BTN.get(lang, s.NAKRUTKA_CONFIRM_BTN["uz"]),
                callback_data="smm_confirm_order",
            ),
            InlineKeyboardButton(
                s.NAKRUTKA_CANCEL_BTN.get(lang, s.NAKRUTKA_CANCEL_BTN["uz"]),
                callback_data="smm_cancel",
            ),
        ]]),
    )


# ═══════════════════════════════════════════════════════════════════════════════
# BUYURTMA TASDIQLASH
# ═══════════════════════════════════════════════════════════════════════════════

async def smm_confirm_order_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tasdiq: balansdan yechish → API → baza. Xatoda pul qaytariladi."""
    query = update.callback_query
    if not await ensure_subscribed_callback(update, context):
        return
    await query.answer()
    user_id = query.from_user.id
    lang = await _get_lang(user_id)

    service_id = context.user_data.get("smm_service_id")
    service_name = context.user_data.get("smm_service_name", "?")
    service_type = context.user_data.get("smm_service_type", "Default")
    link = context.user_data.get("smm_link")
    quantity = context.user_data.get("smm_quantity")
    cost = float(context.user_data.get("smm_cost", 0) or 0)
    platform_key = context.user_data.get("smm_platform") or ""
    unit_price = float(context.user_data.get("smm_unit_price", 0) or 0)
    service_display = context.user_data.get("smm_display_name") or service_name
    if (
        (service_type or "").lower() not in ORDERABLE_TYPES
        or service_id in await db.get_disabled_smm_services()
    ):
        _clear_smm_data(context)
        await _safe_edit_or_send(
            query.message,
            s.NAKRUTKA_NO_PRICE.get(lang, s.NAKRUTKA_NO_PRICE["uz"]),
            smm_main_keyboard(lang),
        )
        return
    if not service_id or not link or not quantity:
        await _safe_edit_or_send(
            query.message,
            s.NAKRUTKA_ERROR.get(lang, s.NAKRUTKA_ERROR["uz"]).format(
                error="Ma'lumotlar to'liq emas. Qayta urinib ko'ring."
            ),
            smm_back_keyboard(lang),
        )
        return

    _clear_smm_data(context)

    # Balansni atomik yechish
    ok = await db.decrease_balance(user_id, cost)
    if not ok:
        user = await db.get_user(user_id)
        balance = float(user["balance"]) if user else 0.0
        await _safe_edit_or_send(
            query.message,
            s.NAKRUTKA_INSUFFICIENT.get(lang, s.NAKRUTKA_INSUFFICIENT["uz"]).format(
                cost=_fmt(cost), balance=_fmt(balance), diff=_fmt(max(0, cost - balance))
            ),
            smm_main_keyboard(lang),
            parse_mode="HTML",
        )
        return

    try:
        await query.message.edit_text(s.NAKRUTKA_PROCESSING.get(lang, s.NAKRUTKA_PROCESSING["uz"]))
    except Exception:
        pass

    result = await _place_order(service_type, service_id, link, quantity)

    if result.get("error"):
        await db.update_balance(user_id, cost)
        logger.warning("SMM buyurtma xatosi (user %s): %s", user_id, result["error"])
        await _safe_edit_or_send(
            query.message,
            s.NAKRUTKA_ERROR.get(lang, s.NAKRUTKA_ERROR["uz"]).format(error=_esc(result["error"]))
            + "\n\n" + s.NAKRUTKA_ORDER_CREATE_FAILED.get(lang, s.NAKRUTKA_ORDER_CREATE_FAILED["uz"]),
            smm_main_keyboard(lang),
            parse_mode="HTML",
        )
        return

    smm_order_id = str(result["order"])
    service = await _find_service(service_id)
    api_unit = get_service_unit_price(service) if service else 0.0
    api_cost = round(api_unit * quantity, 4)

    try:
        await db.create_smm_order(
            user_id=user_id,
            service_id=service_id,
            service_name=service_name,
            platform=platform_key,
            link=link,
            quantity=quantity,
            api_cost=api_cost,
            sale_price=cost,
            smm_order_id=smm_order_id,
            status="pending",
        )
    except Exception as e:
        logger.exception("SMM buyurtmani bazaga yozishda xatolik: %s", e)

    user = await db.get_user(user_id)
    balance = float(user["balance"]) if user else 0.0
    success_text = s.NAKRUTKA_SUCCESS.get(lang, s.NAKRUTKA_SUCCESS["uz"]).format(
        order_id=_esc(smm_order_id),
        name=_esc(service_display),
        quantity=quantity,
        cost=_fmt(cost),
        balance=_fmt(balance),
    )
    await _safe_edit_or_send(query.message, success_text, smm_main_keyboard(lang), parse_mode="HTML")

    # Buyurtma boshlanganini va taxminiy vaqtni xabardor qilamiz
    try:
        await query.message.chat.send_message(
            s.NAKRUTKA_STARTED_MSG.get(lang, s.NAKRUTKA_STARTED_MSG["uz"]).format(order_id=smm_order_id),
            parse_mode="HTML",
        )
    except Exception:
        pass


async def _place_order(service_type: str, service_id: int, link: str, quantity: int) -> dict:
    """API ga buyurtma yuboradi. {'order': id} yoki {'error': msg}."""
    try:
        api = get_api()
        if api is None or not getattr(api, "api_key", None):
            return {"error": "SMM API sozlanmagan"}

        stype = (service_type or "default").lower()
        if stype not in ORDERABLE_TYPES:
            return {"error": "Bu xizmat turi hozircha qo'llab-quvvatlanmaydi"}
        if stype == "package":
            order_id = await asyncio.to_thread(
                api.create_order, service_id, link, None, OrderType.PACKAGE
            )
        elif stype == "subscriptions":
            order_id = await asyncio.to_thread(
                api.create_order, service_id, link, quantity, OrderType.SUBSCRIPTIONS
            )
        else:
            order_id = await asyncio.to_thread(
                api.create_order, service_id, link, quantity, OrderType.DEFAULT
            )
        return {"order": order_id}
    except Exception as e:
        return {"error": str(e)}


# ═══════════════════════════════════════════════════════════════════════════════
# BEKOR QILISH
# ═══════════════════════════════════════════════════════════════════════════════

async def smm_cancel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Jarayonni bekor qilish va asosiy menyuga qaytish"""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = await _get_lang(user_id)
    _clear_smm_data(context)
    await _show_main(query.message, user_id, lang, edit=True)


# ═══════════════════════════════════════════════════════════════════════════════
# BUYURTMALARIM
# ═══════════════════════════════════════════════════════════════════════════════

def _status_label(status: str, lang: str) -> str:
    key = (status or "unknown").strip().lower()
    names = s.NAKRUTKA_STATUS_NAMES.get(key) or s.NAKRUTKA_STATUS_NAMES["unknown"]
    return names.get(lang, names["uz"])


async def smm_orders_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Buyurtmalarim ro'yxati: smm_orders_<page>"""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = await _get_lang(user_id)

    try:
        page = int(query.data.replace("smm_orders_", ""))
    except ValueError:
        page = 0
    page = max(0, page)

    total = await db.count_smm_orders(user_id)
    orders = await db.get_smm_orders_page(
        limit=ORDERS_PER_PAGE + 1, offset=page * ORDERS_PER_PAGE, user_id=user_id
    )
    has_next = len(orders) > ORDERS_PER_PAGE
    orders = orders[:ORDERS_PER_PAGE]

    if not orders and page == 0:
        await _safe_edit_or_send(
            query.message,
            s.NAKRUTKA_ORDERS_EMPTY.get(lang, s.NAKRUTKA_ORDERS_EMPTY["uz"]),
            InlineKeyboardMarkup([[InlineKeyboardButton(
                s.NAKRUTKA_BACK_BTN.get(lang, s.NAKRUTKA_BACK_BTN["uz"]),
                callback_data="smm_back_to_main",
            )]]),
        )
        return

    text = s.NAKRUTKA_ORDERS_MENU.get(lang, s.NAKRUTKA_ORDERS_MENU["uz"])
    text += f"📄 {page + 1} | Jami: <b>{total}</b> ta\n\n"

    buttons = []
    for o in orders:
        st = _status_label(o.get("status"), lang)
        text += s.NAKRUTKA_ORDER_ITEM.get(lang, s.NAKRUTKA_ORDER_ITEM["uz"]).format(
            status=st,
            local_id=o["id"],
            name=_esc((o.get("service_name") or "")[:40]),
            quantity=o.get("quantity", 0),
            cost=_fmt(o.get("sale_price", 0)),
            date=str(o.get("created_at") or "")[:10],
        ) + "\n\n"

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"smm_orders_{page - 1}"))
    if has_next:
        nav.append(InlineKeyboardButton("➡️", callback_data=f"smm_orders_{page + 1}"))
    if nav:
        buttons.append(nav)
    buttons.append([InlineKeyboardButton(
        s.NAKRUTKA_BACK_BTN.get(lang, s.NAKRUTKA_BACK_BTN["uz"]),
        callback_data="smm_back_to_main",
    )])

    await _safe_edit_or_send(query.message, text, InlineKeyboardMarkup(buttons), parse_mode="HTML")


async def smm_order_detail_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bitta buyurtma tafsiloti: smm_order_<id>"""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = await _get_lang(user_id)

    try:
        order_id = int(query.data.replace("smm_order_", ""))
    except ValueError:
        return
    order = await db.get_smm_order(order_id)
    if not order or order.get("user_id") != user_id:
        await _safe_edit_or_send(
            query.message,
            s.NAKRUTKA_ORDER_NOT_FOUND.get(lang, s.NAKRUTKA_ORDER_NOT_FOUND["uz"]),
            smm_back_keyboard(lang),
        )
        return

    text = _order_detail_text(order, lang)
    kbd = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            s.NAKRUTKA_REFRESH_BTN.get(lang, s.NAKRUTKA_REFRESH_BTN["uz"]),
            callback_data=f"smm_order_refresh_{order_id}",
        )],
        [InlineKeyboardButton(
            s.NAKRUTKA_BACK_BTN.get(lang, s.NAKRUTKA_BACK_BTN["uz"]),
            callback_data="smm_orders_0",
        )],
    ])
    await _safe_edit_or_send(query.message, text, kbd, parse_mode="HTML")


async def smm_order_refresh_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Buyurtma holatini API dan yangilash: smm_order_refresh_<id>"""
    query = update.callback_query
    user_id = query.from_user.id
    lang = await _get_lang(user_id)

    try:
        order_id = int(query.data.replace("smm_order_refresh_", ""))
    except ValueError:
        await query.answer()
        return
    order = await db.get_smm_order(order_id)
    if not order or order.get("user_id") != user_id:
        await query.answer(
            s.NAKRUTKA_ORDER_NOT_FOUND.get(lang, s.NAKRUTKA_ORDER_NOT_FOUND["uz"]),
            show_alert=True,
        )
        return

    status_text = await _refresh_order_status(order)
    if status_text is None:
        await query.answer(
            s.NAKRUTKA_ERROR.get(lang, s.NAKRUTKA_ERROR["uz"]).format(error="API javob bermadi"),
            show_alert=True,
        )
        return

    order = await db.get_smm_order(order_id) or order
    await query.answer(f"📊 {_status_label(order.get('status'), lang)}")
    text = _order_detail_text(order, lang)
    kbd = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            s.NAKRUTKA_REFRESH_BTN.get(lang, s.NAKRUTKA_REFRESH_BTN["uz"]),
            callback_data=f"smm_order_refresh_{order_id}",
        )],
        [InlineKeyboardButton(
            s.NAKRUTKA_BACK_BTN.get(lang, s.NAKRUTKA_BACK_BTN["uz"]),
            callback_data="smm_orders_0",
        )],
    ])
    try:
        await query.message.edit_text(text, parse_mode="HTML", reply_markup=kbd)
    except Exception:
        pass


def _order_detail_text(order: dict, lang: str) -> str:
    remains = order.get("remains")
    remains_text = str(remains) if remains is not None else "—"
    text = s.NAKRUTKA_ORDER_STATUS_TITLE.get(lang, s.NAKRUTKA_ORDER_STATUS_TITLE["uz"]).format(
        order_id=_esc(str(order.get("smm_order_id") or order.get("id"))),
        name=_esc(order.get("service_name") or "?"),
        quantity=order.get("quantity", 0),
        cost=_fmt(order.get("sale_price", 0)),
        status=_status_label(order.get("status"), lang),
        remains=remains_text,
    )
    link = order.get("link") or ""
    if link:
        text += f"\n🔗 <code>{_esc(link)}</code>"
    text += f"\n🆔 Lokal: <code>#{order.get('id')}</code>"
    return text


async def _refresh_order_status(order: dict) -> object | None:
    """API dan holatni olib DB yangilaydi. Muvaffaqiyatli bo'lsa statusni qaytaradi."""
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

    await db.update_smm_order_status(
        str(smm_order_id), status.status, remains=status.remains
    )
    return status.status


# ═══════════════════════════════════════════════════════════════════════════════
# YORDAMCHI FUNKSIYALAR
# ═══════════════════════════════════════════════════════════════════════════════

def _clear_smm_data(context: ContextTypes.DEFAULT_TYPE):
    for key in [
        "smm_service_id", "smm_service_name", "smm_display_name", "smm_service_type",
        "smm_platform", "smm_min", "smm_max", "smm_unit_price", "smm_cost",
        "smm_link", "smm_quantity",
        "smm_waiting_link", "smm_waiting_quantity",
    ]:
        context.user_data.pop(key, None)


async def _safe_edit_or_send(message, text, keyboard, parse_mode: str | None = "HTML"):
    try:
        if message and getattr(message, "text", None) is not None:
            await message.edit_text(text, parse_mode=parse_mode, reply_markup=keyboard)
            return
    except Exception:
        pass
    if message:
        await message.reply_text(text, parse_mode=parse_mode, reply_markup=keyboard)


def _fmt(value) -> str:
    try:
        v = float(value)
        if v == int(v):
            return f"{int(v):,}"
        return f"{v:,.2f}"
    except (TypeError, ValueError):
        return str(value)


def _esc(text: str) -> str:
    return html.escape(html.unescape(str(text or "")), quote=False)


# ═══════════════════════════════════════════════════════════════════════════════
# BUYURTMA HOLATINI AVTOMATIK TEKSHIRISH (har 10 daqiqada)
# ═══════════════════════════════════════════════════════════════════════════════

async def smm_order_watch_job(context: ContextTypes.DEFAULT_TYPE):
    """Har 10 daqiqada:
    1. Yakunlangan buyurtmalarga user xabarini yuborish (bir marta)
    2. Pending buyurtmalar holatini API dan yangilash (≤50 ta)
    3. 24 soatdan oshgan pendinglar bo'yicha adminlarga bitta guruh ogohlantirishi
    """
    try:
        api = get_api()
        if api is None or not getattr(api, "api_key", None):
            return

        # 1) Yakunlanganlar — userga xabar
        finished = await db.get_unnotified_smm_orders(limit=50)
        for order in finished:
            lang = await _get_lang(order["user_id"])
            try:
                await context.bot.send_message(
                    chat_id=order["user_id"],
                    text=s.NAKRUTKA_COMPLETED_NOTIFY.get(
                        lang, s.NAKRUTKA_COMPLETED_NOTIFY["uz"]
                    ).format(
                        order_id=_esc(str(order.get("smm_order_id") or order["id"])),
                        name=_esc(order.get("service_name") or "?"),
                        quantity=order.get("quantity", 0),
                    ),
                    parse_mode="HTML",
                )
            except Exception:
                logger.warning("Yakunlanish xabarini yuborishda xatolik: order %s", order["id"])
            finally:
                await db.mark_smm_order_notified(order["id"])

        # 2) Pending holatlarni yangilash (≤50)
        pending = await db.get_pending_smm_orders(limit=50)
        for order in pending:
            try:
                await _refresh_order_status(order)
            except Exception:
                logger.warning("Pending holatini yangilashda xatolik: order %s", order["id"])

        # 3) 24 soatdan oshgan pendinglar — adminlarga bitta xabar
        stale = await db.get_stale_pending_smm_orders(hours=24, limit=20)
        if stale:
            lines = []
            for order in stale:
                lines.append(
                    f"• <code>#{order['id']}</code> (API "
                    f"<code>{_esc(str(order.get('smm_order_id') or '—'))}</code>) "
                    f"{_esc((order.get('service_name') or '')[:35])} — "
                    f"📅 {str(order.get('created_at') or '')[:16]}"
                )
                await db.mark_smm_order_stale_alerted(order["id"])
            from handlers.admin.admin_core import get_all_admin_ids
            admins = await get_all_admin_ids()
            alert = (
                "⚠️ <b>24 soatdan oshgan nakrutka buyurtmalari</b>\n\n"
                + "\n".join(lines)
                + "\n\nHolatini tekshirib ko'ring: 📈 Nakrutka → 📦 Buyurtmalar."
            )
            for admin_id in admins:
                try:
                    await context.bot.send_message(admin_id, alert, parse_mode="HTML")
                except Exception:
                    logger.warning("Stale ogohlantirish admin %s ga yuborilmadi", admin_id)
    except Exception:
        logger.exception("smm_order_watch_job xatoligi")

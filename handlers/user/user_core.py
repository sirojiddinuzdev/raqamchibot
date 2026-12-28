import logging
import html
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, LinkPreviewOptions
from telegram.error import TelegramError
from telegram.ext import ContextTypes

import database as db
from countries import get_country_name
from helpers import (
    check_user_subscribed,
    build_subscribe_keyboard,
    main_menu_keyboard,
    lang_select_keyboard,
)
from handlers.admin.admin_core import is_admin
import strings as s

logger = logging.getLogger(__name__)


async def chat_join_request_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Foydalanuvchi majburiy kanalga qo'shilish so'rovi yuborganda"""
    user_id = update.chat_join_request.from_user.id
    chat_id = update.chat_join_request.chat.id
    await db.add_join_request(user_id, chat_id)


async def _get_lang(user_id: int) -> str:
    """Foydalanuvchi tilini qaytaradi"""
    return await db.get_user_lang(user_id)


async def ensure_subscribed(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    action: str | None = None,
) -> bool:
    """False qaytarsa — obuna bo'lmagan"""
    user_id = update.effective_user.id
    lang = await _get_lang(user_id)
    channels = await db.get_channels()
    if channels:
        not_subs = await check_user_subscribed(context.bot, user_id, channels)
        if not_subs:
            if action:
                context.user_data["pending_sub_action"] = action
            kbd = build_subscribe_keyboard(not_subs, "check_sub", lang)
            text = s.SUB_REQUIRED.get(lang, s.SUB_REQUIRED["uz"]) + "\n".join(f"• {ch['channel_name']}" for ch in not_subs)
            msg = update.message or (update.callback_query.message if update.callback_query else None)
            if msg:
                await msg.reply_text(text, parse_mode="HTML", reply_markup=kbd)
            return False

    await _confirm_referral(update, context)
    return True


async def ensure_subscribed_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Inline tugma oqimlarida obunani tekshiradi.

    Obuna bo'lmagan bo'lsa callback xabarini obuna eslatmasiga almashtiradi
    (kanal havolalari + "✅ Obuna bo'ldim" tugmasi) va False qaytaradi.
    """
    query = update.callback_query
    if query is None:
        return await ensure_subscribed(update, context)

    user_id = query.from_user.id
    lang = await _get_lang(user_id)
    channels = await db.get_channels()
    if channels:
        not_subs = await check_user_subscribed(context.bot, user_id, channels)
        if not_subs:
            context.user_data["pending_sub_callback"] = query.data
            kbd = build_subscribe_keyboard(not_subs, "check_sub", lang)
            text = s.SUB_REQUIRED.get(lang, s.SUB_REQUIRED["uz"]) + "\n".join(
                f"• {ch['channel_name']}" for ch in not_subs
            )
            try:
                await query.message.edit_text(text, parse_mode="HTML", reply_markup=kbd)
            except TelegramError:
                await query.message.reply_text(text, parse_mode="HTML", reply_markup=kbd)
            await query.answer(
                s.SUB_NOT_YET.get(lang, s.SUB_NOT_YET["uz"]), show_alert=True
            )
            return False

    await _confirm_referral(update, context)
    return True


async def _confirm_referral(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    referrer_id = await db.confirm_referral(user.id)
    if referrer_id is None:
        return

    referral_count = await db.get_referral_count(referrer_id)
    referrer_lang = await _get_lang(referrer_id)
    referred_name = html.escape(user.full_name or str(user.id))
    referral_messages = {
        "uz": (
            f"🎉 Sizning referral havolangiz orqali "
            f"<b>{referred_name}</b> qo'shildi!\n"
            f"🏆 Jami ballaringiz: <b>{referral_count}</b>"
        ),
        "en": (
            f"🎉 <b>{referred_name}</b> joined through your referral link!\n"
            f"🏆 Your total points: <b>{referral_count}</b>"
        ),
        "ru": (
            f"🎉 По вашей реферальной ссылке присоединился "
            f"<b>{referred_name}</b>!\n"
            f"🏆 Всего баллов: <b>{referral_count}</b>"
        ),
    }
    try:
        await context.bot.send_message(
            chat_id=referrer_id,
            text=referral_messages.get(referrer_lang, referral_messages["uz"]),
            parse_mode="HTML",
        )
    except TelegramError:
        logger.exception(
            "Could not notify referrer %s about new referral %s",
            referrer_id,
            user.id,
        )


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    context.user_data.clear()

    ref_id = None
    if context.args:
        try:
            ref_id = int(context.args[0])
            if ref_id == user_id:
                ref_id = None
        except ValueError:
            pass

    existing = await db.get_user(user_id)
    if not existing:
        if ref_id is not None and not await db.get_user(ref_id):
            ref_id = None
        await db.create_user(
            user_id=user_id,
            username=user.username or "",
            full_name=user.full_name or "",
            referred_by=ref_id
        )
        existing = await db.get_user(user_id)

    lang = await _get_lang(user_id)
    if not await ensure_subscribed(update, context):
        return

    safe_name = html.escape(user.first_name)
    text = s.WELCOME.get(lang, s.WELCOME["uz"]).format(
        name=safe_name,
        balance=f"{int(existing['balance']):,}",
        user_id=user_id,
    )
    await update.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(await is_admin(user_id), lang),
    )


async def set_lang_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Til tanlash callback"""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = query.data.replace("set_lang_", "")

    if lang not in ("uz", "en", "ru"):
        lang = "uz"

    await db.set_user_lang(user_id, lang)

    # Tilni tasdiqlash
    await query.message.edit_text(
        s.LANG_CHANGED.get(lang, s.LANG_CHANGED["uz"]),
        reply_markup=None
    )

    # Obuna tekshirish va asosiy menyuga o'tish
    if not await ensure_subscribed(update, context):
        return

    user_data = await db.get_user(user_id)

    balance = user_data["balance"] if user_data else 0.0
    safe_name = html.escape(query.from_user.first_name)
    is_admin_user = await is_admin(user_id)

    text = s.WELCOME.get(lang, s.WELCOME["uz"]).format(
        name=safe_name,
        balance=f"{int(balance):,}",
        user_id=user_id
    )
    await query.message.chat.send_message(
        text, parse_mode="HTML",
        reply_markup=main_menu_keyboard(is_admin_user, lang)
    )


async def change_lang_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """'🌐 Til / Language / Язык' tugmasi"""
    user_id = update.effective_user.id
    lang = await _get_lang(user_id)
    await update.message.reply_text(
        s.CHOOSE_LANGUAGE.get(lang, s.CHOOSE_LANGUAGE["uz"]),
        parse_mode="HTML",
        reply_markup=lang_select_keyboard()
    )


async def check_subscription_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    lang = await _get_lang(user_id)

    channels = await db.get_channels()
    not_subs = await check_user_subscribed(context.bot, user_id, channels)

    if not_subs:
        await query.answer(s.SUB_NOT_YET.get(lang, s.SUB_NOT_YET["uz"]), show_alert=True)
        kbd = build_subscribe_keyboard(not_subs, "check_sub", lang)
        new_text = s.SUB_FAIL.get(lang, s.SUB_FAIL["uz"]) + "\n".join(f"• {ch['channel_name']}" for ch in not_subs)
        if query.message.text != new_text:
            try:
                await query.message.edit_text(new_text, parse_mode="HTML", reply_markup=kbd)
            except Exception:
                pass
    else:
        await query.answer()
        await _confirm_referral(update, context)

        # Obuna to'sqinlik qilgan amalni davom ettirish
        pending_cb = context.user_data.pop("pending_sub_callback", None)
        pending_act = context.user_data.pop("pending_sub_action", None)

        if pending_cb:
            # Handler o'zi shu xabarni edit_text qilib almashtiradi — o'chirmaymiz
            await _resume_pending_callback(query, context, pending_cb)
            return

        if pending_act:
            await _delete_subscribe_message(query)
            await _resume_pending_action(query, context, pending_act)
            return

        user_data = await db.get_user(user_id)
        balance = user_data["balance"] if user_data else 0.0
        await query.message.delete()
        safe_name = html.escape(query.from_user.first_name)
        text = s.SUB_CONFIRMED.get(lang, s.SUB_CONFIRMED["uz"]).format(
            name=safe_name,
            balance=f"{int(balance):,}",
            user_id=user_id
        )
        await query.message.chat.send_message(
            text, parse_mode="HTML",
            reply_markup=main_menu_keyboard(await is_admin(user_id), lang)
        )


async def _delete_subscribe_message(query) -> None:
    """Obuna eslatma xabarini o'chirish."""
    try:
        await query.message.delete()
    except Exception:
        pass


async def _resume_pending_callback(query, context: ContextTypes.DEFAULT_TYPE, data: str) -> None:
    """Obuna tugagach, to'sib qolingan inline amalni qayta bajarish."""
    from types import SimpleNamespace

    fake_query = SimpleNamespace(
        data=data,
        from_user=query.from_user,
        message=query.message,
        answer=query.answer,
    )
    proxy = SimpleNamespace(
        callback_query=fake_query,
        effective_user=query.from_user,
        message=None,
        effective_chat=query.message.chat,
    )
    try:
        if data.startswith("select_country_"):
            from handlers.user.user_purchase import select_country_callback
            await select_country_callback(proxy, context)
        elif data.startswith("smm_platform_"):
            from handlers.user.user_smm import smm_platform_callback
            await smm_platform_callback(proxy, context)
        elif data.startswith("smm_svc_"):
            from handlers.user.user_smm import smm_service_callback
            await smm_service_callback(proxy, context)
        elif data.startswith("smm_page_"):
            from handlers.user.user_smm import smm_service_page_callback
            await smm_service_page_callback(proxy, context)
        elif data == "top_cheap_countries" or data.startswith("page_topcheap_"):
            from handlers.user.user_purchase import top_10_countries_handler
            await top_10_countries_handler(proxy, context)
        elif data == "show_countries" or data.startswith("page_country_"):
            from handlers.user.user_purchase import country_page_callback
            await country_page_callback(proxy, context)
        elif data.startswith("confirm_buy"):
            from handlers.user.user_purchase import confirm_buy_callback
            await confirm_buy_callback(proxy, context)
        else:
            await query.message.chat.send_message(
                s.SUB_CONFIRMED.get(
                    await _get_lang(query.from_user.id), s.SUB_CONFIRMED["uz"]
                ).format(
                    name=html.escape(query.from_user.first_name),
                    balance="—",
                    user_id=query.from_user.id,
                ),
                parse_mode="HTML",
                reply_markup=main_menu_keyboard(
                    await is_admin(query.from_user.id),
                    await _get_lang(query.from_user.id),
                ),
            )
    except Exception:
        logger.exception("Pending callback resume failed: %s", data)


async def _resume_pending_action(query, context: ContextTypes.DEFAULT_TYPE, action: str) -> None:
    """Obuna tugagach, to'sib qolingan tugma amalini qayta bajarish."""
    from types import SimpleNamespace

    proxy = SimpleNamespace(
        callback_query=None,
        effective_user=query.from_user,
        message=query.message,
        effective_chat=query.message.chat,
    )
    try:
        if action == "buy_number":
            from handlers.user.user_purchase import buy_number_handler
            await buy_number_handler(proxy, context)
        elif action == "nakrutka":
            from handlers.user.user_smm import smm_start_handler
            await smm_start_handler(proxy, context)
        elif action == "deposit":
            from handlers.user.user_deposit import deposit_handler
            await deposit_handler(proxy, context)
        else:
            await query.message.chat.send_message(
                "✅", reply_markup=main_menu_keyboard(
                    await is_admin(query.from_user.id),
                    await _get_lang(query.from_user.id),
                )
            )
    except Exception:
        logger.exception("Pending action resume failed: %s", action)


async def back_to_main_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """'🔙 Bosh menyuga / Back to menu / В главное меню' tugmasi"""
    user_id = update.effective_user.id
    lang = await _get_lang(user_id)
    context.user_data.clear()

    if not await ensure_subscribed(update, context):
        return

    user_data = await db.get_user(user_id)

    balance = user_data["balance"] if user_data else 0.0
    text = s.MAIN_MENU_TEXT.get(lang, s.MAIN_MENU_TEXT["uz"]).format(
        balance=f"{int(balance):,}",
        user_id=user_id
    )
    await update.message.reply_text(
        text, parse_mode="HTML",
        reply_markup=main_menu_keyboard(await is_admin(user_id), lang)
    )


async def _balance_text_and_kbd(lang: str, user_data: dict, user_id: int):
    safe_fullname = html.escape(user_data['full_name'])
    referral_count = await db.get_referral_count(user_id)
    text = s.BALANCE_TEXT.get(lang, s.BALANCE_TEXT["uz"]).format(
        name=safe_fullname,
        user_id=user_id,
        balance=f"{int(user_data['balance']):,}",
        referrals=referral_count,
        joined=user_data['joined_at'][:10]
    )
    kbd = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                s.ACCOUNT_DEPOSIT_BTN.get(lang, s.ACCOUNT_DEPOSIT_BTN["uz"]),
                callback_data="start_deposit",
            )
        ],
        [
            InlineKeyboardButton(
                s.ACCOUNT_PROMO_BTN.get(lang, s.ACCOUNT_PROMO_BTN["uz"]),
                callback_data="start_promo",
            ),
        ]
    ])
    return text, kbd


async def my_balance_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """'💰 Hisobim / My balance / Мой баланс' tugmasi"""
    user_id = update.effective_user.id
    lang = await _get_lang(user_id)

    if not await ensure_subscribed(update, context):
        return

    user_data = await db.get_user(user_id)
    if not user_data:
        await update.message.reply_text(s.USER_NOT_FOUND.get(lang, s.USER_NOT_FOUND["uz"]))
        return

    text, kbd = await _balance_text_and_kbd(lang, user_data, user_id)
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=kbd)


async def my_balance_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """'💰 Hisobim' inline tugmasi (xabar ostidan bosilganda)."""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = await _get_lang(user_id)

    user_data = await db.get_user(user_id)
    if not user_data:
        await query.message.reply_text(s.USER_NOT_FOUND.get(lang, s.USER_NOT_FOUND["uz"]))
        return

    text, kbd = await _balance_text_and_kbd(lang, user_data, user_id)
    try:
        await query.message.reply_text(text, parse_mode="HTML", reply_markup=kbd)
    except TelegramError:
        pass


async def history_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Foydalanuvchining muvaffaqiyatli xarid qilingan raqamlari tarixi"""
    user_id = update.effective_user.id
    lang = await _get_lang(user_id)
    query = update.callback_query
    if query:
        await query.answer()
        page = int(query.data.rsplit("_", 1)[1])
    else:
        page = 0

    if not await ensure_subscribed(update, context):
        return

    completed_purchases = await db.get_user_purchase_history(user_id, offset=page * 10)
    has_next_page = len(completed_purchases) > 10
    completed_purchases = completed_purchases[:10]
    message = update.message or query.message

    if not completed_purchases:
        await message.reply_text(
            s.HISTORY_EMPTY.get(lang, s.HISTORY_EMPTY["uz"]),
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    s.ACCOUNT_DEPOSIT_BTN.get(lang, s.ACCOUNT_DEPOSIT_BTN["uz"]),
                    callback_data="start_deposit",
                )
            ]]),
        )
        return

    history_text = s.HISTORY_HEADER.get(lang, s.HISTORY_HEADER["uz"])
    for index, purchase in enumerate(completed_purchases, start=page * 10 + 1):
        bought_at = html.escape(purchase["bought_at"] or "")
        number = html.escape(purchase["number"] or "")
        country = html.escape(get_country_name(purchase["country"] or ""))
        history_text += (
            f"{index}. {country}\n"
            f"📅 {bought_at}\n"
            f"🔢 <code>{number}</code>\n"
            f"💵 {int(purchase['price']):,} so'm\n\n"
        )

    page_buttons = []
    if page > 0:
        page_buttons.append(InlineKeyboardButton("⬅️", callback_data=f"history_page_{page - 1}"))
    if has_next_page:
        page_buttons.append(InlineKeyboardButton("➡️", callback_data=f"history_page_{page + 1}"))
    keyboard = InlineKeyboardMarkup([page_buttons]) if page_buttons else None

    if query:
        await message.edit_text(history_text, parse_mode="HTML", reply_markup=keyboard)
    else:
        await message.reply_text(
            history_text,
            parse_mode="HTML",
            reply_markup=keyboard,
        )


MY_ORDERS_PER_BLOCK = 5


def _smm_status_label(status: str, lang: str) -> str:
    key = (status or "unknown").strip().lower()
    names = s.NAKRUTKA_STATUS_NAMES.get(key) or s.NAKRUTKA_STATUS_NAMES["unknown"]
    return names.get(lang, names["uz"])


async def _orders_menu(user_id: int, lang: str):
    """Buyurtmalarim bo'limi: Nakrutka (N) | Raqamlarim (M) tanlov menyusi."""
    smm_count = await db.count_smm_orders(user_id)
    num_count = await db.count_user_purchases(user_id)
    text = s.ORDERS_MENU_TEXT.get(lang, s.ORDERS_MENU_TEXT["uz"])
    kbd = InlineKeyboardMarkup([[
        InlineKeyboardButton(
            s.ORDERS_MENU_NAKRUTKA_BTN.get(lang, s.ORDERS_MENU_NAKRUTKA_BTN["uz"]).format(count=smm_count),
            callback_data="myord_smm_0",
        ),
        InlineKeyboardButton(
            s.ORDERS_MENU_NUMBERS_BTN.get(lang, s.ORDERS_MENU_NUMBERS_BTN["uz"]).format(count=num_count),
            callback_data="myord_num_0",
        ),
    ]])
    return text, kbd


def _orders_back_kbd(lang: str, back_cb: str = "myord_menu") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(
            s.ORDERS_MENU_BACK_BTN.get(lang, s.ORDERS_MENU_BACK_BTN["uz"]),
            callback_data=back_cb,
        )
    ]])


async def _build_smm_orders_page(user_id: int, lang: str, page: int):
    """Nakrutka buyurtmalari ro'yxati (5 tadan sahifalab, tugmalarsiz)."""
    per = MY_ORDERS_PER_BLOCK
    total = await db.count_smm_orders(user_id)
    orders = await db.get_smm_orders_page(limit=per + 1, offset=page * per, user_id=user_id)
    has_next = len(orders) > per
    orders = orders[:per]

    if not orders and page == 0:
        return (
            s.ORDERS_SMM_EMPTY.get(lang, s.ORDERS_SMM_EMPTY["uz"]),
            _orders_back_kbd(lang),
        )

    text = s.MY_ORDERS_SMM_HEADER.get(lang, s.MY_ORDERS_SMM_HEADER["uz"])
    text += f"📄 {page + 1} | Jami: <b>{total}</b> ta\n\n"
    for o in orders:
        text += s.NAKRUTKA_ORDER_ITEM.get(lang, s.NAKRUTKA_ORDER_ITEM["uz"]).format(
            status=_smm_status_label(o.get("status"), lang),
            local_id=o["id"],
            name=html.escape((o.get("service_name") or "")[:40], quote=False),
            quantity=o.get("quantity", 0),
            cost=f"{int(float(o.get('sale_price') or 0)):,}",
            date=str(o.get("created_at") or "")[:10],
        ) + "\n\n"

    rows = []
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"myord_smm_{page - 1}"))
    if has_next:
        nav.append(InlineKeyboardButton("➡️", callback_data=f"myord_smm_{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton(
        s.ORDERS_MENU_BACK_BTN.get(lang, s.ORDERS_MENU_BACK_BTN["uz"]),
        callback_data="myord_menu",
    )])
    return text, InlineKeyboardMarkup(rows)


async def _build_numbers_page(user_id: int, lang: str, page: int):
    """Sotib olingan raqamlar ro'yxati (5 tadan sahifalab)."""
    per = MY_ORDERS_PER_BLOCK
    total = await db.count_user_purchases(user_id)
    purchases = await db.get_user_purchase_history(
        user_id, offset=page * per, limit=per + 1
    )
    has_next = len(purchases) > per
    purchases = purchases[:per]

    if not purchases and page == 0:
        return (
            s.ORDERS_NUMBERS_EMPTY.get(lang, s.ORDERS_NUMBERS_EMPTY["uz"]),
            _orders_back_kbd(lang),
        )

    text = s.MY_ORDERS_NUMBERS_HEADER.get(lang, s.MY_ORDERS_NUMBERS_HEADER["uz"])
    text += f"📄 {page + 1} | Jami: <b>{total}</b> ta\n\n"
    for idx, p in enumerate(purchases, start=page * per + 1):
        text += (
            f"{idx}. {html.escape(get_country_name(p['country'] or ''))}\n"
            f"📅 {html.escape(str(p['bought_at'] or '')[:10])}\n"
            f"🔢 <code>{html.escape(p['number'] or '')}</code>\n"
            f"💵 {int(p['price']):,} so'm\n\n"
        )

    rows = []
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"myord_num_{page - 1}"))
    if has_next:
        nav.append(InlineKeyboardButton("➡️", callback_data=f"myord_num_{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton(
        s.ORDERS_MENU_BACK_BTN.get(lang, s.ORDERS_MENU_BACK_BTN["uz"]),
        callback_data="myord_menu",
    )])
    return text, InlineKeyboardMarkup(rows)


async def my_orders_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """'📦 Buyurtmalarim' tugmasi → tanlov menyusi."""
    user_id = update.effective_user.id
    lang = await _get_lang(user_id)
    if not await ensure_subscribed(update, context):
        return
    text, kbd = await _orders_menu(user_id, lang)
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=kbd)


async def my_orders_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Buyurtmalarim callbacklari: myord_menu | myord_smm_<p> | myord_num_<p>"""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = await _get_lang(user_id)

    data = query.data or ""
    if data == "myord_menu":
        text, kbd = await _orders_menu(user_id, lang)
    elif data.startswith("myord_smm_"):
        try:
            page = max(0, int(data.replace("myord_smm_", "")))
        except ValueError:
            page = 0
        text, kbd = await _build_smm_orders_page(user_id, lang, page)
    elif data.startswith("myord_num_"):
        try:
            page = max(0, int(data.replace("myord_num_", "")))
        except ValueError:
            page = 0
        text, kbd = await _build_numbers_page(user_id, lang, page)
    else:
        text, kbd = await _orders_menu(user_id, lang)

    try:
        await query.message.edit_text(text, parse_mode="HTML", reply_markup=kbd)
    except TelegramError:
        await query.message.reply_text(text, parse_mode="HTML", reply_markup=kbd)


async def profile_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """'👤 Profil' tugmasi"""
    user_id = update.effective_user.id
    lang = await _get_lang(user_id)
    if not await ensure_subscribed(update, context):
        return

    user_data = await db.get_user(user_id)
    if not user_data:
        await update.message.reply_text(s.USER_NOT_FOUND.get(lang, s.USER_NOT_FOUND["uz"]))
        return

    bot_info = await context.bot.get_me()
    ref_link = (
        f"https://t.me/{bot_info.username}?start={user_id}"
        if bot_info.username else f"ID: {user_id}"
    )
    referrals = await db.get_referral_count(user_id)
    lang_name = s.LANG_DISPLAY.get(lang, s.LANG_DISPLAY["uz"])

    text = s.PROFILE_TEXT.get(lang, s.PROFILE_TEXT["uz"]).format(
        name=html.escape(user_data["full_name"] or ""),
        user_id=user_id,
        balance=f"{int(user_data['balance']):,}",
        referrals=referrals,
        lang=lang_name,
        joined=str(user_data["joined_at"] or "")[:10],
        ref_link=ref_link,
    )
    await update.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=_profile_keyboard(lang),
    )


def _profile_keyboard(lang: str) -> InlineKeyboardMarkup:
    """Profil klaviaturasi: til almashtirish + referral statistika."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            s.PROFILE_CHANGE_LANG.get(lang, s.PROFILE_CHANGE_LANG["uz"]),
            callback_data="profile_lang",
        )],
        [InlineKeyboardButton(
            s.PROFILE_REF_STATS.get(lang, s.PROFILE_REF_STATS["uz"]),
            callback_data="profile_refstats",
        )],
    ])


async def profile_refstats_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Profil ichida referral statistikani ko'rsatish."""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = await _get_lang(user_id)

    total = await db.get_referral_count(user_id)
    referrals = await db.get_user_referrals(user_id)

    text = s.PROFILE_REF_STATS_TEXT.get(
        lang, s.PROFILE_REF_STATS_TEXT["uz"]
    ).format(total=total)

    if referrals:
        lines = []
        for idx, ref in enumerate(referrals[:20], start=1):
            name = html.escape(ref.get("full_name") or "")
            username = ref.get("username")
            label = f"@{html.escape(username)}" if username else name
            date = str(ref.get("joined_at") or "")[:10]
            confirmed = ref.get("referral_confirmed")
            mark = "✅" if (confirmed is None or confirmed) else "⏳"
            lines.append(f"{idx}. {mark} {label} — {date}")
        text += "\n" + "\n".join(lines)
    else:
        text += s.PROFILE_REF_EMPTY.get(lang, s.PROFILE_REF_EMPTY["uz"])

    kbd = InlineKeyboardMarkup([[
        InlineKeyboardButton(
            s.PROFILE_BACK_BTN.get(lang, s.PROFILE_BACK_BTN["uz"]),
            callback_data="profile_back",
        )
    ]])
    try:
        await query.message.edit_text(text, parse_mode="HTML", reply_markup=kbd)
    except TelegramError:
        await query.message.reply_text(text, parse_mode="HTML", reply_markup=kbd)


async def profile_back_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Referral statistikadan profilga qaytish."""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = await _get_lang(user_id)

    user_data = await db.get_user(user_id)
    if not user_data:
        await query.message.edit_text(s.USER_NOT_FOUND.get(lang, s.USER_NOT_FOUND["uz"]))
        return

    bot_info = await context.bot.get_me()
    ref_link = (
        f"https://t.me/{bot_info.username}?start={user_id}"
        if bot_info.username else f"ID: {user_id}"
    )
    referrals = await db.get_referral_count(user_id)
    lang_name = s.LANG_DISPLAY.get(lang, s.LANG_DISPLAY["uz"])

    text = s.PROFILE_TEXT.get(lang, s.PROFILE_TEXT["uz"]).format(
        name=html.escape(user_data["full_name"] or ""),
        user_id=user_id,
        balance=f"{int(user_data['balance']):,}",
        referrals=referrals,
        lang=lang_name,
        joined=str(user_data["joined_at"] or "")[:10],
        ref_link=ref_link,
    )
    try:
        await query.message.edit_text(
            text, parse_mode="HTML", reply_markup=_profile_keyboard(lang)
        )
    except TelegramError:
        await query.message.reply_text(
            text, parse_mode="HTML", reply_markup=_profile_keyboard(lang)
        )


async def profile_lang_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Profil ichidan til tanlash"""
    query = update.callback_query
    await query.answer()
    await query.message.reply_text(
        "🌐 Tilni tanlang / Choose language / Выберите язык:",
        reply_markup=lang_select_keyboard(),
    )


async def contact_admin_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """'📞 Admin bilan bog'lanish / Contact admin' tugmasi"""
    user_id = update.effective_user.id
    lang = await _get_lang(user_id)
    if not await ensure_subscribed(update, context):
        return

    from handlers.user.user_support import show_contact_message
    await show_contact_message(update.message, lang)


async def referral_link_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = await _get_lang(user_id)
    if not await ensure_subscribed(update, context):
        return

    bot_info = await context.bot.get_me()
    if not bot_info.username:
        raise RuntimeError("Telegram bot username is unavailable for referral links.")

    referral_link = f"https://t.me/{bot_info.username}?start={user_id}"
    messages = {
        "uz": f"🔗 Sizning referral havolangiz:\n{referral_link}\n\n"
              "Havola orqali yangi foydalanuvchi taklif qilsangiz, har biri uchun 1 ball olasiz.",
        "en": f"🔗 Your referral link:\n{referral_link}\n\n"
              "Earn 1 point for each new user who joins through your link.",
        "ru": f"🔗 Ваша реферальная ссылка:\n{referral_link}\n\n"
              "Получайте 1 балл за каждого нового пользователя, пришедшего по вашей ссылке.",
    }
    await update.message.reply_text(
        messages.get(lang, messages["uz"]),
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


async def referral_stats_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    lang = await _get_lang(user_id)
    if not await ensure_subscribed(update, context):
        return

    own_referrals, leaderboard = await db.get_referral_stats(user_id)
    headers = {
        "uz": f"🏆 Sizning ballaringiz: <b>{own_referrals}</b>\n"
              "🏅 <b>Eng ko'p taklif qilganlar (Top 10):</b>\n\n",
        "en": f"🏆 Your points: <b>{own_referrals}</b>\n"
              "🏅 <b>Top 10 referrers:</b>\n\n",
        "ru": f"🏆 Ваши баллы: <b>{own_referrals}</b>\n"
              "🏅 <b>Топ 10 пригласивших:</b>\n\n",
    }
    empty = {
        "uz": "Hozircha takliflar yo'q.",
        "en": "No referrals yet.",
        "ru": "Пока нет приглашённых пользователей.",
    }
    lines = []
    for rank, referrer in enumerate(leaderboard, start=1):
        display_name = html.escape(
            referrer["full_name"] or str(referrer["user_id"])
        )
        lines.append(f"{rank}. {display_name} — <b>{referrer['referrals']}</b>")

    await update.message.reply_text(
        headers.get(lang, headers["uz"]) + ("\n".join(lines) or empty.get(lang, empty["uz"])),
        parse_mode="HTML",
    )

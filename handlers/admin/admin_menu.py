"""
Admin panel — birlashgan bo'limlar.

Har bir umumiy tugma bosilganda inline "Amalni tanlang:" menyusi chiqadi va
tanlangan amal mavjud handlerga yo'naltiriladi:

  📡 Obuna va to'lov      → 💳 Karta sozlash | 📢 Kanallar
  🎁 Bonus va referral    → 🎁 Promokodlar  | 🏆 Referral statistika
  📢 Xabar va adminlar    → 📨 Ommaviy xabar| 👮‍♂️ Adminlar
"""
from types import SimpleNamespace

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import ContextTypes

import strings as s


def _kbd(rows) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton(label, callback_data=data) for label, data in row] for row in rows]
    )


PAY_KEYBOARD = _kbd([
    [("💳 Karta sozlash", "adm_act_card")],
    [("📢 Kanallar", "adm_act_channels")],
])
BONUS_KEYBOARD = _kbd([
    [("🎁 Promokodlar", "adm_act_promo")],
    [("🏆 Referral statistika", "adm_act_refstat")],
])
MSG_KEYBOARD = _kbd([
    [("📨 Ommaviy xabar", "adm_act_broadcast")],
    [("👮‍♂️ Adminlar", "adm_act_admins")],
])


async def _show_menu(update, context, title: str, keyboard):
    text = f"<b>{title}</b>\n\nAmalni tanlang:"
    if update.callback_query:
        try:
            await update.callback_query.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
            return
        except Exception:
            pass
        await update.callback_query.message.chat.send_message(
            text, parse_mode="HTML", reply_markup=keyboard
        )
        return
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=keyboard)


async def adm_menu_pay_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _show_menu(update, context, s.ADMIN_KARTA_KANALLAR["uz"], PAY_KEYBOARD)


async def adm_menu_bonus_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _show_menu(update, context, s.ADMIN_PROMO_REFERRAL["uz"], BONUS_KEYBOARD)


async def adm_menu_msg_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _show_menu(update, context, s.ADMIN_ADMINLAR_XABAR["uz"], MSG_KEYBOARD)


def _shim(query):
    """Mavjud handlerlarga callback'ni oddiy xabar sifatida ko'rsatish."""
    return SimpleNamespace(
        effective_user=query.from_user,
        message=query.message,
        callback_query=query,
        effective_chat=query.message.chat,
    )


async def adm_menu_action_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Inline amal tanlanganda tegishli handlerga yo'naltirish."""
    query = update.callback_query
    await query.answer()
    action = query.data.replace("adm_act_", "", 1)
    proxy = _shim(query)

    if action == "card":
        from handlers.admin.admin_catalog import adm_set_card_handler
        await adm_set_card_handler(proxy, context)
    elif action == "channels":
        from handlers.admin.admin_catalog import adm_channels_handler
        await adm_channels_handler(proxy, context)
    elif action == "promo":
        from handlers.admin.admin_promocodes import adm_promocodes_handler
        await adm_promocodes_handler(proxy, context)
    elif action == "refstat":
        from handlers.admin.admin_core import adm_referral_stats_handler
        await adm_referral_stats_handler(proxy, context)
    elif action == "broadcast":
        from handlers.admin.admin_core import adm_broadcast_handler
        await adm_broadcast_handler(proxy, context)
    elif action == "admins":
        from handlers.admin.admin_admins import adm_admins_handler
        await adm_admins_handler(proxy, context)

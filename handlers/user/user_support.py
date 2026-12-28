"""User ↔ Admin support (yozishma) oqimi — user tomoni."""
import html
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, LinkPreviewOptions, Update
from telegram.error import TelegramError
from telegram.ext import ContextTypes

import database as db
from handlers.user.user_core import _get_lang
import strings as s

logger = logging.getLogger(__name__)

SUPPORT_HISTORY_LIMIT = 50


def _contact_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(
            s.SUPPORT_WRITE_BTN.get(lang, s.SUPPORT_WRITE_BTN["uz"]),
            callback_data="support_write",
        )
    ]])


def _ask_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(
            s.SUPPORT_BACK_BTN.get(lang, s.SUPPORT_BACK_BTN["uz"]),
            callback_data="support_back",
        )
    ]])


def _user_link(user: dict) -> str:
    name = html.escape(user.get("full_name") or f"ID {user.get('user_id')}")
    username = user.get("username")
    if username:
        return f'<a href="https://t.me/{html.escape(username)}">{name}</a> (@{html.escape(username)})'
    return f'<a href="tg://user?id={user.get("user_id")}">{name}</a>'


def _contact_text(lang: str) -> str:
    from config import SUPPORT_LINK
    return s.CONTACT_ADMIN_TEXT.get(lang, s.CONTACT_ADMIN_TEXT["uz"]).format(link=SUPPORT_LINK)


async def show_contact_message(message, lang: str) -> None:
    """'Admin bilan bog'lanish' xabari + 'Bot orqali yozish' tugmasi."""
    await message.reply_text(
        _contact_text(lang),
        parse_mode="HTML",
        reply_markup=_contact_keyboard(lang),
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


async def support_write_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """'✍️ Bot orqali yozish' tugmasi — tarix (bo'lsa) + matn so'raladi."""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = await _get_lang(user_id)

    for key in (
        "adm_action", "user_action", "awaiting_deposit_amount",
        "user_search_active", "awaiting_search", "admin_search_active",
        "country_search_origin",
    ):
        context.user_data.pop(key, None)
    context.user_data["smm_waiting_link"] = False
    context.user_data["smm_waiting_quantity"] = False
    context.user_data["support_waiting"] = True

    history = await db.get_support_messages(user_id, limit=SUPPORT_HISTORY_LIMIT)
    history_text = _format_history(lang, history)
    ask_text = s.SUPPORT_ASK_TEXT.get(lang, s.SUPPORT_ASK_TEXT["uz"])
    body = f"{history_text}\n\n{ask_text}" if history_text else ask_text

    try:
        await query.message.edit_text(
            body,
            parse_mode="HTML",
            reply_markup=_ask_keyboard(lang),
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )
    except TelegramError:
        await query.message.reply_text(
            body,
            parse_mode="HTML",
            reply_markup=_ask_keyboard(lang),
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )


async def support_back_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """'🔙 Orqaga' — admin lichkasi xabariga qaytish."""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    lang = await _get_lang(user_id)
    context.user_data.pop("support_waiting", None)

    try:
        await query.message.edit_text(
            _contact_text(lang),
            parse_mode="HTML",
            reply_markup=_contact_keyboard(lang),
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )
    except TelegramError:
        pass


def _format_history(lang: str, messages: list[dict]) -> str:
    """Yozishma tarixini matn ko'rinishida qaytaradi (eskisidan yangisiga)."""
    if not messages:
        return ""
    lines = [s.SUPPORT_HISTORY_TITLE.get(lang, s.SUPPORT_HISTORY_TITLE["uz"])]
    for msg in messages:
        role = (
            s.SUPPORT_ROLE_ADMIN if msg.get("sender") == "admin"
            else s.SUPPORT_ROLE_USER
        ).get(lang, s.SUPPORT_ROLE_USER["uz"])
        text = html.escape(msg.get("text") or "")
        lines.append(f"{role}\n{text}")
    return "\n\n".join(lines)


def _sent_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            s.SUPPORT_WRITE_AGAIN_BTN.get(lang, s.SUPPORT_WRITE_AGAIN_BTN["uz"]),
            callback_data="support_write",
        )],
        [InlineKeyboardButton(
            s.SUPPORT_BACK_BTN.get(lang, s.SUPPORT_BACK_BTN["uz"]),
            callback_data="support_back",
        )],
    ])


async def support_message_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """User yozgan support xabarini qabul qilib adminlarga yetkazadi."""
    user_id = update.effective_user.id
    lang = await _get_lang(user_id)
    text = (update.message.text or "").strip()

    if not text:
        await update.message.reply_text(
            s.SUPPORT_EMPTY_MSG.get(lang, s.SUPPORT_EMPTY_MSG["uz"])
        )
        return

    context.user_data.pop("support_waiting", None)
    await db.add_support_message(user_id, "user", text)

    # Adminlarga yetkazish
    await _notify_admins(context, user_id, text)

    # Javob: tarix + tasdiq + tugmalar
    messages = await db.get_support_messages(user_id, limit=SUPPORT_HISTORY_LIMIT)
    history = _format_history(lang, messages)
    sent_text = s.SUPPORT_SENT_TEXT.get(lang, s.SUPPORT_SENT_TEXT["uz"])
    body = f"{history}\n\n{sent_text}" if history else sent_text
    await update.message.reply_text(
        body,
        parse_mode="HTML",
        reply_markup=_sent_keyboard(lang),
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


async def _notify_admins(context: ContextTypes.DEFAULT_TYPE, user_id: int, text: str) -> None:
    """Barcha adminlarga yangi xabar + 'Javob berish' tugmasi."""
    from handlers.admin.admin_core import get_all_admin_ids

    user = await db.get_user(user_id) or {"user_id": user_id, "full_name": f"ID {user_id}"}
    user_link = _user_link(user)
    msg_text = s.SUPPORT_ADMIN_NEW_MSG.get("uz", s.SUPPORT_ADMIN_NEW_MSG["uz"]).format(
        user_link=user_link,
        user_id=user_id,
        text=html.escape(text),
    )
    kbd = InlineKeyboardMarkup([[
        InlineKeyboardButton(
            s.SUPPORT_REPLY_BTN.get("uz", s.SUPPORT_REPLY_BTN["uz"]),
            callback_data=f"support_reply_{user_id}",
        )
    ]])
    for admin_id in await get_all_admin_ids():
        try:
            await context.bot.send_message(
                admin_id,
                msg_text,
                parse_mode="HTML",
                reply_markup=kbd,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
        except Exception:
            logger.warning("Support xabar admin %s ga yuborilmadi", admin_id)

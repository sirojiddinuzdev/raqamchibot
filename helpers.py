"""
helpers.py — Ko'p tilli klaviaturalar va yordamchi funksiyalar
"""
from telegram import (
    Bot,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)
from telegram.error import TelegramError
import logging
import database as db
from strings import (
    MENU_BUY, MENU_BALANCE, MENU_HISTORY, MENU_CONTACT, MENU_BACK, MENU_CANCEL,
    MENU_ADMIN, LANG_BTN, LANG_FLAGS, SUB_BTN, SEARCH, MENU_REFERRAL,
    MENU_REFERRAL_STATS,
    MENU_PROFIL,
    MENU_BUYURMALAR,
    MENU_PROMO,
    ADMIN_KARTA_KANALLAR,
    ADMIN_PROMO_REFERRAL,
    ADMIN_ADMINLAR_XABAR,
    NAKRUTKA_BACK_BTN,
    NAKRUTKA_ORDERS_BTN,
    SMM_PLATFORMS,
    MENU_NAKRUTKA,
)

logger = logging.getLogger(__name__)


async def check_user_subscribed(bot: Bot, user_id: int, channels: list[dict]) -> list[dict]:
    """
    Foydalanuvchi obuna bo'lmagan kanallar ro'yxatini qaytaradi.
    """
    not_subscribed = []
    for ch in channels:
        try:
            member = await bot.get_chat_member(chat_id=ch["channel_id"], user_id=user_id)
            if member.status in ("left", "kicked"):
                if not await db.has_join_request(user_id, ch["channel_id"]):
                    not_subscribed.append(ch)
        except TelegramError as e:
            if not await db.has_join_request(user_id, ch["channel_id"]):
                logger.warning(f"Kanal tekshirishda xatolik {ch['channel_id']}: {e}")
                not_subscribed.append(ch)
    return not_subscribed


def build_subscribe_keyboard(not_subscribed: list[dict], check_callback: str = "check_sub", lang: str = "uz") -> InlineKeyboardMarkup:
    """Obuna bo'lish uchun inline URL tugmalar"""
    buttons = []
    for ch in not_subscribed:
        buttons.append([
            InlineKeyboardButton(
                f"📢 {ch['channel_name']}",
                url=ch["channel_link"]
            )
        ])
    buttons.append([
        InlineKeyboardButton(SUB_BTN.get(lang, SUB_BTN["uz"]), callback_data=check_callback)
    ])
    return InlineKeyboardMarkup(buttons)


# ─── Reply Klaviaturalar (pastda turuvchi tugmalar) ───────────

# Tugma ranglari: Telegram Bot API 7.6+ (style): primary=ko'k, success=yashil, danger=qizil
BTN_GREEN = "success"
BTN_BLUE = "primary"
BTN_RED = "danger"


def _btn(text: str, style: str | None = None) -> KeyboardButton:
    """Rangli reply tugma (Telegram style ni qo'llab-quvvatlashiga qarab)."""
    if style:
        try:
            return KeyboardButton(text, style=style)
        except TypeError:
            pass
    return KeyboardButton(text)


def main_menu_keyboard(is_admin: bool = False, lang: str = "uz") -> ReplyKeyboardMarkup:
    """Foydalanuvchi asosiy menyusi — tuzilish o'zgarmaydi, faqat ranglar."""
    keys = [
        [
            _btn(MENU_NAKRUTKA.get(lang, MENU_NAKRUTKA["uz"]), BTN_GREEN),
            _btn(MENU_BUY.get(lang, MENU_BUY["uz"]), BTN_GREEN),
        ],
        [
            _btn(MENU_BALANCE.get(lang, MENU_BALANCE["uz"]), BTN_BLUE),
            _btn(MENU_PROFIL.get(lang, MENU_PROFIL["uz"]), BTN_BLUE),
        ],
        [
            _btn(MENU_BUYURMALAR.get(lang, MENU_BUYURMALAR["uz"]), BTN_RED),
            _btn(MENU_CONTACT.get(lang, MENU_CONTACT["uz"]), BTN_RED),
        ],
    ]
    if is_admin:
        keys.append([_btn(MENU_ADMIN.get(lang, MENU_ADMIN["uz"]), BTN_RED)])

    return ReplyKeyboardMarkup(keys, resize_keyboard=True)


def admin_main_keyboard() -> ReplyKeyboardMarkup:
    """Admin asosiy menyusi — mantiqiy ranglar bilan."""
    return ReplyKeyboardMarkup(
        [
            # Ko'rish/tahlil — ko'k
            [_btn("📊 Statistika", BTN_BLUE), _btn("📢 Xabar va adminlar", BTN_BLUE)],
            # Sotuv/xizmatlar — yashil
            [_btn(MENU_NAKRUTKA["uz"], BTN_GREEN), _btn("🌍 Davlatlar", BTN_GREEN)],
            # Bonus va pul — yashil
            [_btn(ADMIN_PROMO_REFERRAL["uz"], BTN_GREEN), _btn("➖ Balans ➕", BTN_GREEN)],
            # Sozlash/qidiruv — ko'k
            [_btn(ADMIN_KARTA_KANALLAR["uz"], BTN_BLUE), _btn(SEARCH["uz"], BTN_BLUE)],
            # Xavfli/o'chirish — qizil
            [_btn("💾 Zahira nusxa", BTN_RED)],
            # Orqaga — qizil
            [_btn("🔙 Bosh menyuga", BTN_RED)],
        ],
        resize_keyboard=True
    )


def back_to_main_keyboard(lang: str = "uz") -> ReplyKeyboardMarkup:
    """Faqat orqaga tugmasi"""
    return ReplyKeyboardMarkup(
        [[MENU_BACK.get(lang, MENU_BACK["uz"])]],
        resize_keyboard=True,
    )


def cancel_keyboard(lang: str = "uz") -> ReplyKeyboardMarkup:
    """Bekor qilish tugmasi (amalinga bekor yoki tugagunicha ko'rinib turadi)"""
    return ReplyKeyboardMarkup(
        [[MENU_CANCEL.get(lang, MENU_CANCEL["uz"])]],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


def lang_select_keyboard() -> InlineKeyboardMarkup:
    """Til tanlash inline klaviaturasi (barcha tillarda ko'rinadi)"""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🇺🇿 O'zbekcha", callback_data="set_lang_uz"),
            InlineKeyboardButton("🇬🇧 English", callback_data="set_lang_en"),
            InlineKeyboardButton("🇷🇺 Русский", callback_data="set_lang_ru"),
        ]
    ])


def paginated_keyboard(
    items: list[tuple[str, str]],
    page: int,
    per_page: int = 14,
    prefix: str = "page",
    back_callback: str | None = None,
    lang: str = "uz"
) -> InlineKeyboardMarkup:
    """Sahifalangan inline klaviatura"""
    total = len(items)
    start = page * per_page
    end = min(start + per_page, total)
    page_items = items[start:end]

    buttons = []
    for cb_data, label in page_items:
        buttons.append([InlineKeyboardButton(label, callback_data=cb_data)])

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"page_{prefix}_{page - 1}"))
    if end < total:
        nav.append(InlineKeyboardButton("➡️", callback_data=f"page_{prefix}_{page + 1}"))
    if nav:
        buttons.append(nav)

    if back_callback:
        buttons.append([InlineKeyboardButton("🔙", callback_data=back_callback)])

    return InlineKeyboardMarkup(buttons)


def smm_main_keyboard(lang: str = "uz") -> InlineKeyboardMarkup:
    """Nakrutka asosiy menyusi — barcha mavjud platformalar"""
    def btn(key):
        return InlineKeyboardButton(
            SMM_PLATFORMS[key].get(lang, SMM_PLATFORMS[key]["uz"]),
            callback_data=f"smm_platform_{key}",
        )
    return InlineKeyboardMarkup([
        [btn("telegram"), btn("instagram")],
        [btn("whatsapp"), btn("facebook")],
        [btn("tiktok"), btn("youtube")],
        [btn("twitter"), btn("discord")],
        [btn("vk"), btn("spotify")],
        [btn("linkedin"), btn("web")],
        [btn("android")],
        [InlineKeyboardButton(
            NAKRUTKA_ORDERS_BTN.get(lang, NAKRUTKA_ORDERS_BTN["uz"]),
            callback_data="smm_orders_0",
        )],
    ])


def smm_back_keyboard(lang: str = "uz") -> InlineKeyboardMarkup:
    """Orqaga qaytish tugmasi"""
    return InlineKeyboardMarkup([[InlineKeyboardButton(NAKRUTKA_BACK_BTN.get(lang, NAKRUTKA_BACK_BTN["uz"]), callback_data="smm_back_to_main")]])


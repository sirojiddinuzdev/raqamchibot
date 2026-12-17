"""
Raqamchi Bot — Asosiy fayl
Python-telegram-bot v22 (PTB) kutubxonasi
"""
import logging
import io
import math
from datetime import time
from zoneinfo import ZoneInfo
from telegram import Update, BotCommand
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ChatJoinRequestHandler,
    ApplicationHandlerStop,
    filters,
    ContextTypes,
)

from config import BOT_TOKEN, ADMIN_IDS, EXCHANGE_RATE, SPIDER_API_KEY
import database as db
from countries import get_country_name
from spider_api import SpiderAPI
from handlers.user import (
    start_handler,
    set_lang_callback,
    change_lang_handler,
    check_subscription_callback,
    chat_join_request_handler,
    back_to_main_handler,
    my_balance_handler,
    history_handler,
    contact_admin_handler,
    referral_link_handler,
    referral_stats_handler,
    deposit_handler,
    buy_number_handler,
    country_page_callback,
    select_country_callback,
    top_10_countries_handler,
    cancel_buy_callback,
    confirm_buy_callback,
    get_code_callback,
    purchase_receipt_privacy_callback,
    schedule_pending_purchase_receipts,
    cancel_deposit_callback,
    start_deposit_callback,
    deposit_check_handler,
)
from handlers.user.user_promocode import user_promo_handler
from handlers.qidiruv import (
    search_menu_handler,
    user_search_text_handler,
    admin_search_edit_callback,
    admin_search_delete_callback,
    admin_search_add_callback,
)
from handlers.admin import (
    admin_panel,
    adm_stats_handler,
    adm_stats_period_callback,
    adm_referral_stats_handler,
    adm_users_handler,
    adm_add_balance_handler,
    adm_sub_balance_handler,
    prompt_user_id_handler,
    adm_balance_menu_handler,
    adm_users_page_callback,
    adm_channels_handler,
    adm_add_channel_callback,
    adm_remove_channel_callback,
    adm_del_channel_callback,
    adm_countries_handler,
    adm_add_country_list_callback,
    adm_edit_country_list_callback,
    adm_clist_page_callback,
    adm_pick_country_callback,
    adm_remove_country_list_callback,
    adm_del_country_callback,
    adm_back_to_catalog_callback,
    adm_country_page_callback,
    adm_firstpage_handler,
    adm_firstpage_page_callback,
    adm_firstpage_toggle_callback,
    adm_firstpage_clear_callback,
    adm_set_card_handler,
    adm_broadcast_handler,
    adm_confirm_dep_callback,
    adm_auto_confirm_dep_callback,
    adm_reject_dep_callback,
    adm_admins_handler,
    adm_add_admin_callback,
    adm_remove_admin_callback,
    adm_del_admin_callback,
    adm_backup_handler,
    adm_download_backup_callback,
    adm_restore_backup_callback,
    adm_receive_db_document_handler,
)
from handlers.admin.admin_promocodes import (
    adm_promocodes_handler,
    adm_add_promo_callback,
    adm_del_promo_callback,
    adm_del_promo_confirm_callback,
    adm_promo_back_callback,
)

# Logging
logging.basicConfig(
    format="%(asctime)s — %(name)s — %(levelname)s — %(message)s",
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("bot.log", encoding="utf-8"),
    ]
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)
spider = SpiderAPI(SPIDER_API_KEY)


# ─── Admin komandasi ──────────────────────────────────────────

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await admin_panel(update, context)


async def broadcast_command_handler(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    """Ommaviy xabar holatida slash bilan boshlangan matnni oddiy xabar sifatida qabul qiladi."""
    if (
        not update.effective_user
        or context.user_data.get("adm_action") != "broadcast"
    ):
        return

    from handlers.admin.admin_core import is_admin
    if not await is_admin(update.effective_user.id):
        return

    from handlers.admin.admin_text_handler import admin_text_handler
    await admin_text_handler(update, context)
    raise ApplicationHandlerStop


# ─── Asosiy text handler (holatlarni boshqarish uchun) ────────

async def universal_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Matn handlerlarini to'g'ri yo'naltirish"""
    if not update.effective_user:
        return

    user_id = update.effective_user.id
    text = update.message.text or ""
    from handlers.admin.admin_core import is_admin

    # Cancel tugmasi — barcha tillarda
    CANCEL_TEXTS = {"❌ Bekor qilish", "❌ Cancel", "❌ Отмена"}

    # Bekor qilishni faol oqimlar matnni o'z inputi deb qabul qilishidan oldin
    # boshqaramiz. Admin oqimida esa maxsus tozalash va navigatsiya saqlanadi.
    if text in CANCEL_TEXTS:
        if await is_admin(user_id):
            from handlers.admin import cancel_admin_flow
            await cancel_admin_flow(update, context)
        else:
            await back_to_main_handler(update, context)
        return

    # Admin action lari uchun
    if await is_admin(user_id):
        adm_action = context.user_data.get("adm_action", "")
        if adm_action:
            from handlers.admin import admin_text_handler
            await admin_text_handler(update, context)
            return

    if context.user_data.get("user_search_active"):
        await user_search_text_handler(update, context)
        return

    # Foydalanuvchi summa kiritayotganda
    if context.user_data.get("awaiting_deposit_amount"):
        try:
            amount_text = text.replace(" ", "").replace(",", "").replace(".", "")
            amount = int(amount_text)
            if amount < 1000:
                from handlers.user.user_core import _get_lang
                lang = await _get_lang(user_id)
                mins = {"uz": "❌ Eng kam to'lov summasi 1,000 so'm.", "en": "❌ Minimum deposit is 1,000 UZS.", "ru": "❌ Минимальная сумма пополнения 1,000 сум."}
                await update.message.reply_text(mins.get(lang, mins["uz"]))
                return
            context.user_data["deposit_amount"] = amount
            context.user_data.pop("awaiting_deposit_amount", None)
            from handlers.user.user_deposit import start_deposit_process
            await start_deposit_process(update, context)
            return
        except ValueError:
            from handlers.user.user_core import _get_lang
            lang = await _get_lang(user_id)
            errs = {"uz": "❌ Noto'g'ri summa. Faqat raqamlardan foydalaning.", "en": "❌ Invalid amount. Use numbers only.", "ru": "❌ Неверная сумма. Используйте только цифры."}
            await update.message.reply_text(errs.get(lang, errs["uz"]))
            return

    # Foydalanuvchi chek yuborish holatida
    if context.user_data.get("awaiting_deposit_check"):
        from handlers.user.user_core import _get_lang
        lang = await _get_lang(user_id)
        photo_prompts = {"uz": "📸 Iltimos, chek <b>rasmini</b> yoki faylini yuboring.", "en": "📸 Please send a <b>photo</b> or file of your receipt.", "ru": "📸 Пожалуйста, отправьте <b>фото</b> или файл чека."}
        await update.message.reply_text(photo_prompts.get(lang, photo_prompts["uz"]), parse_mode="HTML")
        return

    # Foydalanuvchi promo kod kiritishi
    user_action = context.user_data.get("user_action")
    if user_action == "use_promo":
        from handlers.user.user_promocode import user_promo_text_handler
        await user_promo_text_handler(update, context)
        return


async def universal_media_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Media (rasm/video/ovozli) handler"""
    if not update.effective_user:
        return
    user_id = update.effective_user.id
    
    # Chek kutilayotgan bo'lsa
    if context.user_data.get("awaiting_deposit_check"):
        if update.message.photo or update.message.document:
            from handlers.user.user_deposit import deposit_check_handler
            await deposit_check_handler(update, context)
        else:
            await update.message.reply_text("❌ Iltimos, to'lov chekini rasm yoki fayl ko'rinishida yuboring.")
        return
        
    # Agar admin xabar yozish holatida bo'lsa
    adm_action = context.user_data.get("adm_action")
    if adm_action:
        if adm_action == "broadcast":
            from handlers.admin.admin_text_handler import admin_text_handler
            await admin_text_handler(update, context)
        else:
            await update.message.reply_text("❌ Iltimos, faqat matn yuboring.")
        return
        
    # Agar foydalanuvchi summa kiritishi kerak bo'lsa
    if context.user_data.get("awaiting_deposit_amount"):
        await update.message.reply_text("❌ Iltimos, summani matn ko'rinishida raqamlar bilan yuboring.")
        return
        
    # Agar foydalanuvchi promo kod kiritishi kerak bo'lsa
    if context.user_data.get("user_action") == "use_promo":
        await update.message.reply_text("❌ Iltimos, promokodni matn ko'rinishida yuboring.")
        return


async def universal_document_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """To'lov cheklarini zaxira nusxa hujjatlaridan ajratib yo'naltirish."""
    if context.user_data.get("awaiting_deposit_check"):
        await deposit_check_handler(update, context)
        return

    await adm_receive_db_document_handler(update, context)


# ─── Bot buyruqlarini sozlash ─────────────────────────────────

async def daily_backup_job(context: ContextTypes.DEFAULT_TYPE):
    try:
        backup = await db.export_backup()
    except Exception:
        logger.exception("Failed to export daily PostgreSQL backup")
        return

    from handlers.admin.admin_core import get_all_admin_ids
    admins = await get_all_admin_ids()
        
    for admin in admins:
        try:
            await context.bot.send_document(
                chat_id=admin,
                document=io.BytesIO(backup),
                filename="database_backup.json",
                caption="💾 Kunlik PostgreSQL baza nusxasi.",
            )
        except Exception:
            logger.exception("Failed to send daily backup to admin %s", admin)


async def daily_country_price_sync_job(context: ContextTypes.DEFAULT_TYPE):
    """Sync original UZS prices for active countries and notify admins of changes."""
    try:
        settings = await db.get_settings()
        active_codes = [
            key.removeprefix("country_")
            for key in settings
            if key.startswith("country_") and not key.endswith("_original")
        ]
        if not active_codes:
            logger.info("Skipping country price sync: no countries are on sale")
            return

        api_countries = await spider.get_countries()
        if not api_countries:
            raise RuntimeError("Spider API returned no country prices")

        prices = {}
        for code in active_codes:
            api_price = api_countries.get(code)
            if api_price is None:
                logger.warning("Spider API did not return a price for %s", code)
                continue
            try:
                price_uzs = float(api_price) * EXCHANGE_RATE
                if not math.isfinite(price_uzs) or price_uzs < 0:
                    raise ValueError(f"Invalid API price: {api_price!r}")
                prices[code] = int(price_uzs)
            except (TypeError, ValueError, OverflowError):
                logger.warning("Ignoring invalid Spider API price for %s: %r", code, api_price)

        if not prices:
            raise RuntimeError("Spider API returned no valid prices for active countries")

        changes = await db.update_country_original_prices(prices)
        if not changes:
            logger.info("Country original prices are already up to date")
            return

        from handlers.admin.admin_core import get_all_admin_ids

        lines = []
        for change in changes:
            old_price = change["old_price"]
            old_label = (
                f"{old_price:,} so'm" if old_price is not None else "Noma'lum"
            )
            lines.append(
                f"• {get_country_name(change['country'])} ({change['country']}): "
                f"<b>{old_label}</b> → <b>{change['new_price']:,} so'm</b>"
            )
        header = "🔄 <b>Asl narxlar yangilandi</b>\n\n"
        chunks = []
        current = header
        for line in lines:
            if len(current) + len(line) + 1 > 3500 and current != header:
                chunks.append(current)
                current = header
            current += f"{line}\n"
        chunks.append(current)

        admins = await get_all_admin_ids()
        if not admins:
            logger.error("Country price changes were saved but no admins are configured")
            return

        for admin_id in admins:
            for message in chunks:
                try:
                    await context.bot.send_message(
                        chat_id=admin_id,
                        text=message,
                        parse_mode="HTML",
                    )
                except Exception:
                    logger.exception(
                        "Failed to notify admin %s about country price changes",
                        admin_id,
                    )
    except Exception:
        logger.exception("Daily country original-price sync failed")


async def post_init(application: Application):
    await db.init_db()
    logger.info("✅ Ma'lumotlar bazasi ishga tushdi")
    await schedule_pending_purchase_receipts(application.job_queue)

    t = time(hour=23, minute=59, tzinfo=ZoneInfo("Asia/Tashkent"))
    application.job_queue.run_daily(daily_backup_job, time=t)
    logger.info("✅ Kunlik zahira (23:59) jadvalga qo'shildi")

    sync_time = time(hour=0, minute=1, tzinfo=ZoneInfo("Asia/Tashkent"))
    application.job_queue.run_daily(daily_country_price_sync_job, time=sync_time)
    logger.info("✅ Davlatlarning asl narxlarini API bilan sinxronlash (00:01) jadvalga qo'shildi")

    commands = [
        BotCommand("start", "Botni ishga tushirish"),
        BotCommand("til", "Tilni o'zgartirish"),
        BotCommand("admin", "Admin bilan bog'lanish"),
    ]
    await application.bot.set_my_commands(commands)
    logger.info("✅ Bot buyruqlari o'rnatildi")


async def post_shutdown(application: Application):
    await db.close_db()


# ─── Asosiy funksiya ──────────────────────────────────────────

def main():
    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )

    # Ommaviy xabar paytida /start kabi komandalar command handlerlarga o'tmasin.
    app.add_handler(
        MessageHandler(filters.COMMAND, broadcast_command_handler),
        group=-1,
    )

    # ── Buyruqlar ──
    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CommandHandler("til", change_lang_handler))
    app.add_handler(CommandHandler("admin", contact_admin_handler))
    app.add_handler(MessageHandler(filters.Regex("^(👨‍💻 Admin Panel|🔙 Orqaga)$"), admin_command))

    # ── Reply Keyboard matnlari (Foydalanuvchi) ──
    app.add_handler(ChatJoinRequestHandler(chat_join_request_handler))

    # ── Reply Keyboard matnlari (Foydalanuvchi) — 3 tilda ──
    # Raqam sotib olish (uz/en/ru)
    app.add_handler(MessageHandler(filters.Regex("^📱 (Raqam sotib olish|Buy Number|Купить номер)$"), buy_number_handler))
    # Hisobni to'ldirish
    app.add_handler(MessageHandler(filters.Regex("^💳 (Hisobni to'ldirish|Top up balance|Пополнить баланс)$"), deposit_handler))
    # Hisobim
    app.add_handler(MessageHandler(filters.Regex("^💰 (Hisobim|My balance|Мой баланс)$"), my_balance_handler))
    # Xaridlar tarixi
    app.add_handler(MessageHandler(filters.Regex("^📜 (Tarix|History|История)$"), history_handler))
    # Admin bilan bog'lanish
    app.add_handler(MessageHandler(filters.Regex("^📞"), contact_admin_handler))
    # Bosh menyuga
    app.add_handler(MessageHandler(filters.Regex("^🔙 (Bosh menyuga|Back to menu|В главное меню)$"), back_to_main_handler))
    # Promokod
    app.add_handler(MessageHandler(filters.Regex("^🎁 (Promokod|Promo code|Промокод)$"), user_promo_handler))
    # Til almashtirish
    app.add_handler(MessageHandler(filters.Regex("^🌐"), change_lang_handler))
    # Qidiruv — tugma user yoki admin panelidan bosilganiga qarab yo'naltiriladi
    app.add_handler(MessageHandler(
        filters.Regex(r"^(🔍 Qidiruv|🔍 Search|🔍 Поиск)$"),
        search_menu_handler,
    ))
    app.add_handler(MessageHandler(
        filters.Regex(r"^(🔗 Referral havola|🔗 Referral link|🔗 Реферальная ссылка)$"),
        referral_link_handler,
    ))
    app.add_handler(MessageHandler(
        filters.Regex(r"^(🏆 Referral statistika|🏆 Referral statistics|🏆 Статистика рефералов)$"),
        referral_stats_handler,
    ))

    # ── Reply Keyboard matnlari (Admin) ──
    app.add_handler(MessageHandler(filters.Regex("^📊 Statistika$"), adm_stats_handler))
    app.add_handler(MessageHandler(
        filters.Regex("^👥 Referral statistika$"),
        adm_referral_stats_handler,
    ))
    app.add_handler(MessageHandler(filters.Regex("^👥 Foydalanuvchilar$"), adm_users_handler))
    app.add_handler(MessageHandler(filters.Regex("^➖ Balans ➕$"), adm_balance_menu_handler))
    app.add_handler(MessageHandler(
        filters.Regex("^(💸 Balans qo'shish|💸 Balans ayirish)$"),
        prompt_user_id_handler
    ))
    app.add_handler(MessageHandler(filters.Regex("^📢 Kanallar$"), adm_channels_handler))
    app.add_handler(MessageHandler(filters.Regex("^🌍 Davlatlar$"), adm_countries_handler))
    app.add_handler(MessageHandler(filters.Regex("^💳 Karta sozlash$"), adm_set_card_handler))
    app.add_handler(MessageHandler(filters.Regex("^📨 Ommaviy xabar$"), adm_broadcast_handler))
    app.add_handler(MessageHandler(filters.Regex("^👮‍♂️ Adminlar$"), adm_admins_handler))
    app.add_handler(MessageHandler(filters.Regex("^💾 Zahira nusxa$"), adm_backup_handler))
    app.add_handler(MessageHandler(filters.Regex("^🎁 Promokodlar$"), adm_promocodes_handler))

    # ── Qolgan Inline Callback lar ──
    app.add_handler(CallbackQueryHandler(set_lang_callback, pattern=r"^set_lang_"))
    app.add_handler(CallbackQueryHandler(check_subscription_callback, pattern="^check_sub$"))
    app.add_handler(CallbackQueryHandler(country_page_callback, pattern=r"^page_country_\d+$"))
    app.add_handler(CallbackQueryHandler(country_page_callback, pattern=r"^show_countries$"))
    app.add_handler(CallbackQueryHandler(top_10_countries_handler, pattern=r"^top_cheap_countries$"))
    app.add_handler(CallbackQueryHandler(top_10_countries_handler, pattern=r"^page_topcheap_\d+$"))
    app.add_handler(CallbackQueryHandler(select_country_callback, pattern=r"^select_country_"))
    app.add_handler(CallbackQueryHandler(cancel_buy_callback, pattern="^cancel_buy$"))
    app.add_handler(CallbackQueryHandler(confirm_buy_callback, pattern="^confirm_buy$"))
    app.add_handler(CallbackQueryHandler(get_code_callback, pattern=r"^get_code_"))
    app.add_handler(CallbackQueryHandler(
        purchase_receipt_privacy_callback,
        pattern=r"^purchase_receipt_(private|public)_\d+$",
    ))
    app.add_handler(CallbackQueryHandler(cancel_deposit_callback, pattern="^cancel_deposit$"))
    app.add_handler(CallbackQueryHandler(start_deposit_callback, pattern="^start_deposit$"))
    app.add_handler(CallbackQueryHandler(user_promo_handler, pattern="^start_promo$"))
    app.add_handler(CallbackQueryHandler(history_handler, pattern=r"^history_page_\d+$"))
    app.add_handler(CallbackQueryHandler(
        adm_stats_period_callback, pattern=r"^stats_(today|7d|30d|all)$"
    ))
    app.add_handler(CallbackQueryHandler(adm_users_page_callback, pattern=r"^adm_users_page_\d+$"))

    app.add_handler(CallbackQueryHandler(adm_add_balance_handler, pattern=r"^adm_add_bal_\d+$"))
    app.add_handler(CallbackQueryHandler(adm_sub_balance_handler, pattern=r"^adm_sub_bal_\d+$"))
    app.add_handler(CallbackQueryHandler(adm_add_channel_callback, pattern="^adm_add_channel$"))
    app.add_handler(CallbackQueryHandler(adm_remove_channel_callback, pattern="^adm_remove_channel$"))
    app.add_handler(CallbackQueryHandler(adm_del_channel_callback, pattern=r"^adm_del_ch_"))
    app.add_handler(CallbackQueryHandler(adm_add_country_list_callback, pattern="^adm_add_country_list$"))
    app.add_handler(CallbackQueryHandler(adm_edit_country_list_callback, pattern="^adm_edit_country_list$"))
    app.add_handler(CallbackQueryHandler(adm_edit_country_list_callback, pattern=r"^page_adm_edit_\d+$"))
    app.add_handler(CallbackQueryHandler(adm_clist_page_callback, pattern=r"^page_adm_clist_\d+$"))
    app.add_handler(CallbackQueryHandler(adm_pick_country_callback, pattern=r"^adm_pick_country_"))
    app.add_handler(CallbackQueryHandler(adm_remove_country_list_callback, pattern="^adm_remove_country_list$"))
    app.add_handler(CallbackQueryHandler(adm_remove_country_list_callback, pattern=r"^page_adm_del_\d+$"))
    app.add_handler(CallbackQueryHandler(adm_del_country_callback, pattern=r"^adm_del_country_"))
    app.add_handler(CallbackQueryHandler(
        admin_search_edit_callback, pattern=r"^admin_search_edit_[A-Z]{2}$"
    ))
    app.add_handler(CallbackQueryHandler(
        admin_search_delete_callback, pattern=r"^admin_search_delete_[A-Z]{2}$"
    ))
    app.add_handler(CallbackQueryHandler(
        admin_search_add_callback, pattern=r"^admin_search_add_[A-Z]{2}$"
    ))
    app.add_handler(CallbackQueryHandler(adm_back_to_catalog_callback, pattern="^adm_back_to_catalog$"))
    app.add_handler(CallbackQueryHandler(adm_country_page_callback, pattern=r"^adm_country_page_\d+$"))
    app.add_handler(CallbackQueryHandler(adm_firstpage_handler, pattern=r"^adm_firstpage$"))
    app.add_handler(CallbackQueryHandler(adm_firstpage_page_callback, pattern=r"^adm_firstpage_page_\d+$"))
    app.add_handler(CallbackQueryHandler(adm_firstpage_toggle_callback, pattern=r"^adm_firstpage_toggle_"))
    app.add_handler(CallbackQueryHandler(adm_firstpage_clear_callback, pattern=r"^adm_firstpage_clear$"))
    app.add_handler(CallbackQueryHandler(adm_confirm_dep_callback, pattern=r"^confirm_dep_"))
    app.add_handler(CallbackQueryHandler(adm_auto_confirm_dep_callback, pattern=r"^auto_confirm_dep_"))
    app.add_handler(CallbackQueryHandler(adm_reject_dep_callback, pattern=r"^reject_dep_"))
    app.add_handler(CallbackQueryHandler(adm_add_admin_callback, pattern="^adm_add_admin$"))
    app.add_handler(CallbackQueryHandler(adm_remove_admin_callback, pattern="^adm_remove_admin$"))
    app.add_handler(CallbackQueryHandler(adm_del_admin_callback, pattern=r"^adm_del_adm_\d+$"))
    
    app.add_handler(CallbackQueryHandler(adm_download_backup_callback, pattern="^adm_download_backup$"))
    app.add_handler(CallbackQueryHandler(adm_restore_backup_callback, pattern="^adm_restore_backup$"))
    
    app.add_handler(CallbackQueryHandler(adm_add_promo_callback, pattern="^adm_add_promo$"))
    app.add_handler(CallbackQueryHandler(adm_del_promo_callback, pattern="^adm_del_promo$"))
    app.add_handler(CallbackQueryHandler(adm_del_promo_confirm_callback, pattern=r"^adm_del_promo_"))
    app.add_handler(CallbackQueryHandler(adm_promo_back_callback, pattern="^adm_promo_back$"))

    # ── Matn va media kiritish uchun handlerlar ──
    app.add_handler(MessageHandler(
        filters.Document.ALL, 
        universal_document_handler
    ))
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        universal_text_handler
    ))
    app.add_handler(MessageHandler(
        ~filters.TEXT & ~filters.COMMAND,
        universal_media_handler
    ))

    logger.info("🤖 Raqamchi Bot ishga tushdi!")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    main()

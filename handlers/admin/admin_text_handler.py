import asyncio
import math
from telegram import LinkPreviewOptions, Update
from telegram.ext import ContextTypes
import html

import database as db
from config import ADMIN_IDS
from helpers import admin_main_keyboard,cancel_keyboard
from handlers.admin.admin_core import is_admin
import strings as s


def _reset_admin_flow(context: ContextTypes.DEFAULT_TYPE):
    """Qolgan admin holatlarini faqat kerakli ma'lumotlar bilan tozalash."""
    for key in [
        "adm_action",
        "target_country",
        "target_country_name",
        "country_selection_mode",
        "country_search_origin",
        "admin_search_active",
        "api_countries",
        "target_user",
        "target_dep_id",
        "temp_channel_id",
        "temp_channel_name",
        "temp_card_number",
        "awaiting_search",
        "user_search_active",
        "awaiting_deposit_amount",
        "awaiting_deposit_check",
        "deposit_session_id",
        "deposit_amount",
        "user_action",
        "pending_country",
        "pending_price",
        "pending_country_name",
        "support_target_user",
    ]:
        context.user_data.pop(key, None)


async def cancel_admin_flow(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    """Faol admin kiritish oqimini istalgan bosqichda xavfsiz bekor qilish."""
    user_id = update.effective_user.id
    action = context.user_data.get("adm_action")
    search_origin = bool(context.user_data.get("country_search_origin"))
    selection_mode = context.user_data.get("country_selection_mode")
    api_countries = context.user_data.get("api_countries")

    _reset_admin_flow(context)
    await update.message.reply_text(
        s.BUY_CANCELLED.get(
            await db.get_user_lang(user_id),
            s.BUY_CANCELLED["uz"],
        ),
        reply_markup=admin_main_keyboard(),
    )

    if action == "set_country_price" and not search_origin:
        if selection_mode == "edit":
            from handlers.admin.admin_catalog import show_edit_country_list
            await show_edit_country_list(update.message, context)
        else:
            if api_countries is not None:
                context.user_data["api_countries"] = api_countries
            from handlers.admin.admin_catalog import show_country_add_list
            await show_country_add_list(update.message, context)


async def admin_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Adminning turli inputlarini qabul qilish"""
    user_id = update.effective_user.id
    if not await is_admin(user_id):
        return

    text = update.message.text
    if text in s.MENU_CANCEL.values():
        await cancel_admin_flow(update, context)
        return

    action = context.user_data.get("adm_action")
    if not action:
        return

    if action == "broadcast":
        # Xabarni vaqtincha saqlab, tasdiqlash so'raymiz
        context.user_data["broadcast_draft"] = update.message
        from handlers.admin.admin_broadcast import show_broadcast_confirm
        await show_broadcast_confirm(update, context)

    elif action == "search_user":
        try:
            uid = int(text.strip())
        except ValueError:
            await update.message.reply_text(
                "❌ Noto'g'ri ID. Faqat raqam kiriting. Qaytadan ID kiriting:",
                reply_markup=cancel_keyboard(),
            )
            return

        u = await db.get_user(uid)
        if not u:
            await update.message.reply_text(
                "❌ Bunday ID topilmadi. Qaytadan ID kiriting:",
                reply_markup=cancel_keyboard(),
            )
            return

        username = f"@{html.escape(u['username'])}" if u.get("username") else "—"
        msg = (
            f"👤 <b>Foydalanuvchi ma'lumotlari:</b>\n\n"
            f"ID: <code>{u['user_id']}</code>\n"
            f"Ism: {html.escape(u['full_name'] or '')}\n"
            f"Username: {username}\n"
            f"Balans: {int(u['balance']):,} so'm\n\n"
            "Amalni tanlang yoki boshqa ID kiriting:"
        )
        from telegram import InlineKeyboardMarkup, InlineKeyboardButton
        kbd = InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ Balans qo'shish", callback_data=f"adm_add_bal_{uid}"),
             InlineKeyboardButton("➖ Balans ayirish", callback_data=f"adm_sub_bal_{uid}")]
        ])
        context.user_data["adm_action"] = "search_user"
        await update.message.reply_text(
            msg,
            parse_mode="HTML",
            reply_markup=kbd,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )

    elif action == "search_country":
        from handlers.qidiruv import admin_search_text_handler
        await admin_search_text_handler(update, context)

    elif action in ["add_balance", "sub_balance", "confirm_deposit"]:
        uid = context.user_data.get("target_user")
        try:
            clean_text = text.replace(",", "").replace(" ", "").replace(".", "")
            amount = float(clean_text)
            if not uid or not math.isfinite(amount) or amount <= 0:
                raise ValueError
        except ValueError:
            await update.message.reply_text(
                "❌ Noto'g'ri summa kiritildi. Musbat raqamda qaytadan kiriting:",
                reply_markup=cancel_keyboard(),
            )
            return

        if action == "add_balance":
            await db.update_balance(uid, amount)
            await update.message.reply_text(f"✅ ID {uid} hisobiga {int(amount):,} so'm qo'shildi.", reply_markup=admin_main_keyboard())
            await _notify_balance_added(context, uid, amount)
        elif action == "sub_balance":
            await db.update_balance(uid, -amount)
            await update.message.reply_text(f"✅ ID {uid} hisobidan {int(amount):,} so'm ayirildi.", reply_markup=admin_main_keyboard())
            await _notify_balance_subtracted(context, uid, amount)
        elif action == "confirm_deposit":
            await db.update_balance(uid, amount)
            await update.message.reply_text(f"✅ To'lov tasdiqlandi. ID {uid} hisobiga {int(amount):,} so'm qo'shildi.", reply_markup=admin_main_keyboard())
            try:
                await context.bot.send_message(
                    chat_id=uid,
                    text=f"✅ <b>Hisobingiz to'ldirildi!</b>\n💰 Qo'shildi: {int(amount):,} so'm",
                    parse_mode="HTML",
                    link_preview_options=LinkPreviewOptions(is_disabled=True),
                )
            except Exception:
                pass

            # Delete buttons from all admins
            dep_id = context.user_data.get("target_dep_id")
            if dep_id and "deposits" in context.bot_data and dep_id in context.bot_data["deposits"]:
                admin_msgs = context.bot_data["deposits"][dep_id]["admin_msgs"]
                for admin_id, msg_id in admin_msgs:
                    try:
                        await context.bot.edit_message_caption(
                            chat_id=admin_id,
                            message_id=msg_id,
                            caption=f"✅ Bu to'lov admin {update.effective_user.first_name} (@{update.effective_user.username or 'yoq'}) tomonidan tasdiqlandi.\n💰 Summa: {int(amount):,} so'm."
                        )
                    except Exception:
                        pass
                for admin_id, msg_id in context.bot_data["deposits"][dep_id].get("amount_prompt_msgs", []):
                    try:
                        await context.bot.edit_message_reply_markup(
                            chat_id=admin_id,
                            message_id=msg_id,
                            reply_markup=None,
                        )
                    except Exception:
                        pass
                del context.bot_data["deposits"][dep_id]

        context.user_data.pop("adm_action", None)
        context.user_data.pop("target_user", None)
        context.user_data.pop("target_dep_id", None)

    elif action == "reject_deposit":
        uid = context.user_data.get("target_user")
        reason = text if text.lower() != "izohsiz" else "Izohsiz"
        dep_id = context.user_data.get("target_dep_id")
        if dep_id and "deposits" in context.bot_data and dep_id in context.bot_data["deposits"]:
            deposit_id = context.bot_data["deposits"][dep_id].get("deposit_id")
            if deposit_id:
                await db.update_deposit_status(deposit_id, "rejected")
        await update.message.reply_text(f"❌ To'lov rad etildi. Sabab: {reason}", reply_markup=admin_main_keyboard())
        try:
            await context.bot.send_message(
                chat_id=uid,
                text=f"❌ <b>Sizning to'lovingiz qabul qilinmadi!</b>\n\nSabab: {html.escape(reason)}",
                parse_mode="HTML",
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
        except Exception:
            pass
        
        # Delete buttons from all admins
        dep_id = context.user_data.get("target_dep_id")
        if dep_id and "deposits" in context.bot_data and dep_id in context.bot_data["deposits"]:
            admin_msgs = context.bot_data["deposits"][dep_id]["admin_msgs"]
            for admin_id, msg_id in admin_msgs:
                try:
                    await context.bot.edit_message_caption(
                        chat_id=admin_id,
                        message_id=msg_id,
                        caption=f"❌ Bu to'lov admin {update.effective_user.first_name} (@{update.effective_user.username or 'yoq'}) tomonidan rad etildi.\nSabab: {reason}"
                    )
                except Exception:
                    pass
            del context.bot_data["deposits"][dep_id]
        
        context.user_data.pop("adm_action", None)
        context.user_data.pop("target_user", None)
        context.user_data.pop("target_dep_id", None)

    elif action == "add_channel":
        context.user_data["temp_channel_id"] = text
        context.user_data["adm_action"] = "add_channel_name"
        await update.message.reply_text("Kanalning ko'rinadigan nomini kiriting (masalan: Asosiy kanal):", reply_markup=cancel_keyboard())

    elif action == "add_channel_name":
        context.user_data["temp_channel_name"] = text
        context.user_data["adm_action"] = "add_channel_link"
        await update.message.reply_text("Kanalning havolasini (linkini) kiriting (masalan: https://t.me/kanal):", reply_markup=cancel_keyboard())

    elif action == "add_channel_link":
        channel_id = context.user_data.get("temp_channel_id")
        channel_name = context.user_data.get("temp_channel_name")
        channel_link = text
        await db.add_channel(channel_id, channel_name, channel_link)
        await update.message.reply_text("✅ Kanal qo'shildi.", reply_markup=admin_main_keyboard())
        context.user_data.pop("adm_action", None)
        context.user_data.pop("temp_channel_id", None)
        context.user_data.pop("temp_channel_name", None)

    elif action == "set_card_number":
        context.user_data["temp_card_number"] = text
        context.user_data["adm_action"] = "set_card_owner"
        await update.message.reply_text("Karta egasining ism-familiyasini kiriting:", reply_markup=cancel_keyboard())

    elif action == "set_card_owner":
        card_number = context.user_data.get("temp_card_number")
        card_owner = text
        await db.set_setting("card_number", card_number)
        await db.set_setting("card_owner", card_owner)
        await update.message.reply_text("✅ Karta ma'lumotlari saqlandi.", reply_markup=admin_main_keyboard())
        context.user_data.pop("adm_action", None)
        context.user_data.pop("temp_card_number", None)

    elif action == "set_country_price":
        try:
            search_origin = context.user_data.get("country_search_origin", False)
            clean_text = text.replace(",", "").replace(" ", "").replace(".", "")
            price = int(clean_text)
            c_code = context.user_data.get("target_country")
            c_name = context.user_data.get("target_country_name")
            selection_mode = context.user_data.get("country_selection_mode", "add")
            if not c_code or not c_name:
                raise ValueError("Tanlangan davlat topilmadi")
            await db.set_setting(f"country_{c_code}", str(price))
            
            # Asl narxni ham saqlab qo'yamiz (keyinchalik foyda hisoblash uchun)
            api_countries = context.user_data.get("api_countries", {})
            api_price = api_countries.get(c_code)
            if api_price:
                from config import EXCHANGE_RATE
                api_price_uzs = int(float(api_price) * EXCHANGE_RATE)
                await db.set_setting(f"country_{c_code}_original", str(api_price_uzs))

            success_text = (
                f"✅ <b>{c_name}</b> davlatining narxi {price:,} so'mga tahrirlandi."
                if selection_mode == "edit"
                else f"✅ <b>{c_name}</b> davlati {price:,} so'm narxda sotuvga qo'shildi."
            )
            await update.message.reply_text(
                success_text,
                parse_mode="HTML",
                reply_markup=admin_main_keyboard()
                if selection_mode == "edit" or search_origin
                else None,
            )
            
            context.user_data.pop("adm_action", None)
            context.user_data.pop("target_country", None)
            context.user_data.pop("target_country_name", None)

            if search_origin:
                context.user_data.pop("country_search_origin", None)
                context.user_data.pop("admin_search_active", None)
                context.user_data.pop("country_selection_mode", None)
                context.user_data.pop("api_countries", None)
            elif selection_mode == "edit":
                from handlers.admin.admin_catalog import show_edit_country_list
                await show_edit_country_list(update.message, context)
            else:
                from handlers.admin.admin_catalog import show_country_add_list
                await show_country_add_list(update.message, context)
            
        except ValueError:
            search_origin = context.user_data.get("country_search_origin", False)
            await update.message.reply_text(
                "❌ Noto'g'ri narx kiritildi. Qaytadan kiriting:",
                reply_markup=(
                    None
                    if search_origin
                    else cancel_keyboard(await db.get_user_lang(user_id))
                ),
            )

    elif action == "add_promo":
        format_hint = (
            "❌ Noto'g'ri format. Summa 0 dan katta, soni esa kamida 1 bo'lishi kerak.\n"
            "Masalan: <code>START2024 5000 100</code> yoki <code>5000 10</code>"
        )
        try:
            parts = text.split()
            if len(parts) == 3:
                code = parts[0].upper()
                amount = float(parts[1])
                max_uses = int(parts[2])
            elif len(parts) == 2:
                import string, random
                code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
                amount = float(parts[0])
                max_uses = int(parts[1])
            else:
                await update.message.reply_text(format_hint, parse_mode="HTML", reply_markup=cancel_keyboard())
                return

            if not math.isfinite(amount) or amount <= 0 or max_uses <= 0:
                await update.message.reply_text(format_hint, parse_mode="HTML", reply_markup=cancel_keyboard())
                return
        except ValueError:
            await update.message.reply_text(format_hint, parse_mode="HTML", reply_markup=cancel_keyboard())
            return

        try:
            await db.create_promocode(code, amount, max_uses)
        except Exception as e:
            await update.message.reply_text(
                f"❌ Promokod saqlanmadi (bunday kod mavjud bo'lishi mumkin): {html.escape(str(e))}",
                reply_markup=cancel_keyboard(),
            )
            return

        await update.message.reply_text(
            f"✅ <b>Promokod yaratildi!</b>\n\n"
            f"🔖 Kod: <code>{html.escape(code)}</code>\n"
            f"💰 Summa: {int(amount):,} so'm\n"
            f"👥 Foydalanishlar soni: {max_uses} marta",
            parse_mode="HTML",
            reply_markup=admin_main_keyboard()
        )
        context.user_data.pop("adm_action", None)

    elif action == "smm_set_price":
        from handlers.admin.admin_smm import admin_smm_setprice_text
        await admin_smm_setprice_text(update, context)

    elif action == "smm_check_order":
        from handlers.admin.admin_smm import admin_smm_check_order_text
        await admin_smm_check_order_text(update, context)

    elif action == "smm_set_markup":
        from handlers.admin.admin_smm import admin_smm_markup_text
        await admin_smm_markup_text(update, context)

    elif action == "support_reply":
        await _support_reply_text(update, context)

    elif action == "add_admin":
        try:
            aid = int(text.strip())
            
            val = await db.get_setting("dynamic_admins")
            admins = [int(x) for x in val.split(",") if x.strip()] if val else []
            
            if aid in ADMIN_IDS or aid in admins:
                await update.message.reply_text("❌ Ushbu foydalanuvchi allaqachon admin.", reply_markup=admin_main_keyboard())
            else:
                admins.append(aid)
                new_val = ",".join(map(str, admins))
                await db.set_setting("dynamic_admins", new_val)
                
                # Try sending message to new admin
                try:
                    await context.bot.send_message(
                        chat_id=aid,
                        text="🎉 Siz botga admin qilib tayinlandingiz! Bosh menyuni ochish uchun /start ni bosing."
                    )
                except Exception:
                    pass
                
                await update.message.reply_text(f"✅ ID {aid} admin qilib tayinlandi.", reply_markup=admin_main_keyboard())
        except ValueError:
            await update.message.reply_text("❌ ID raqam bo'lishi kerak.", reply_markup=admin_main_keyboard())
            
        context.user_data.pop("adm_action", None)


async def _notify_balance_added(context: ContextTypes.DEFAULT_TYPE, uid: int, amount: float) -> None:
    """Balans qo'shilganda userga xabar + 'Hisobim' inline tugmasi."""
    try:
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        user = await db.get_user(uid)
        if not user:
            return
        lang = await db.get_user_lang(uid)
        text = s.BALANCE_ADDED_TEXT.get(lang, s.BALANCE_ADDED_TEXT["uz"]).format(
            amount=f"{int(amount):,}",
            balance=f"{int(user['balance']):,}",
        )
        kbd = InlineKeyboardMarkup([[
            InlineKeyboardButton(
                s.BALANCE_ADDED_BTN.get(lang, s.BALANCE_ADDED_BTN["uz"]),
                callback_data="my_balance",
            )
        ]])
        await context.bot.send_message(
            chat_id=uid,
            text=text,
            parse_mode="HTML",
            reply_markup=kbd,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )
    except Exception:
        pass


async def _notify_balance_subtracted(context: ContextTypes.DEFAULT_TYPE, uid: int, amount: float) -> None:
    """Balansdan mablag' ayirilganda userga xabar + 'Hisobim' inline tugmasi."""
    try:
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        user = await db.get_user(uid)
        if not user:
            return
        lang = await db.get_user_lang(uid)
        text = s.BALANCE_SUBTRACTED_TEXT.get(lang, s.BALANCE_SUBTRACTED_TEXT["uz"]).format(
            amount=f"{int(amount):,}",
            balance=f"{int(user['balance']):,}",
        )
        kbd = InlineKeyboardMarkup([[
            InlineKeyboardButton(
                s.BALANCE_ADDED_BTN.get(lang, s.BALANCE_ADDED_BTN["uz"]),
                callback_data="my_balance",
            )
        ]])
        await context.bot.send_message(
            chat_id=uid,
            text=text,
            parse_mode="HTML",
            reply_markup=kbd,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )
    except Exception:
        pass


async def support_reply_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin '↩️ Javob berish' tugmasini bosganda — javob matni so'raladi."""
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

    query = update.callback_query
    if not await is_admin(query.from_user.id):
        await query.answer("Ruxsat yo'q.", show_alert=True)
        return
    await query.answer()

    try:
        target_uid = int(query.data.replace("support_reply_", ""))
    except ValueError:
        return

    user = await db.get_user(target_uid)
    if not user:
        await query.answer("Foydalanuvchi topilmadi.", show_alert=True)
        return

    context.user_data["adm_action"] = "support_reply"
    context.user_data["support_target_user"] = target_uid

    name = html.escape(user.get("full_name") or f"ID {target_uid}")
    username = user.get("username")
    if username:
        link = f'<a href="https://t.me/{html.escape(username)}">{name}</a>'
    else:
        link = f'<a href="tg://user?id={target_uid}">{name}</a>'

    ask = s.SUPPORT_ADMIN_ASK.get("uz", s.SUPPORT_ADMIN_ASK["uz"]).format(
        user_link=link, user_id=target_uid
    )
    # Reply menyusi "❌ Bekor qilish" tugmasiga almashtiriladi;
    # javob yuborilgach yoki bekor qilingach avvalgi admin menyusiga qaytadi.
    await query.message.reply_text(
        ask,
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


async def support_reply_cancel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Javob berishni bekor qilish — admin menyu holati tiklanadi."""
    query = update.callback_query
    if not await is_admin(query.from_user.id):
        await query.answer("Ruxsat yo'q.", show_alert=True)
        return
    await query.answer()
    context.user_data.pop("adm_action", None)
    context.user_data.pop("support_target_user", None)
    try:
        await query.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    await query.message.chat.send_message(
        "👨‍💻 Admin panel:", reply_markup=admin_main_keyboard()
    )


async def _support_reply_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin javob matnini kiritganda — userga yuboradi va menyuni tiklaydi."""
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

    admin_id = update.effective_user.id
    target_uid = context.user_data.get("support_target_user")
    if not target_uid:
        return
    reply_text = (update.message.text or "").strip()
    if not reply_text:
        await update.message.reply_text("❌ Bo'sh javob yuborilmadi. Matn kiriting:")
        return

    context.user_data.pop("adm_action", None)
    context.user_data.pop("support_target_user", None)

    await db.add_support_message(target_uid, "admin", reply_text)
    await db.mark_support_read(target_uid)

    lang = await db.get_user_lang(target_uid)
    user_msg = s.SUPPORT_USER_GOT_REPLY.get(lang, s.SUPPORT_USER_GOT_REPLY["uz"]).format(
        text=html.escape(reply_text)
    )
    kbd = InlineKeyboardMarkup([[
        InlineKeyboardButton(
            s.SUPPORT_WRITE_AGAIN_BTN.get(lang, s.SUPPORT_WRITE_AGAIN_BTN["uz"]),
            callback_data="support_write",
        )
    ]])
    try:
        await context.bot.send_message(
            chat_id=target_uid,
            text=user_msg,
            parse_mode="HTML",
            reply_markup=kbd,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )
    except Exception:
        pass

    await update.message.reply_text(
        s.SUPPORT_ADMIN_REPLIED.get("uz", s.SUPPORT_ADMIN_REPLIED["uz"]),
        reply_markup=admin_main_keyboard(),
    )

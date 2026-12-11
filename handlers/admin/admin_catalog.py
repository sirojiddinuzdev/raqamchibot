from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

import database as db
from helpers import cancel_keyboard, paginated_keyboard
from config import SPIDER_API_KEY, EXCHANGE_RATE
from spider_api import SpiderAPI
from countries import get_country_name
from handlers.admin.admin_core import is_admin

spider = SpiderAPI(SPIDER_API_KEY)


def _clamp_page(page: int, total: int, per_page: int) -> int:
    if total <= 0:
        return 0
    last_page = (total - 1) // per_page
    return min(max(int(page), 0), last_page)


async def adm_countries_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    preserve_page: bool = False,
):
    """🌍 Davlatlar tugmasi (Admin panel)"""
    user_id = update.effective_user.id
    if not await is_admin(user_id):
        return

    async with db.get_connection() as dbase:
        async with await dbase.execute("SELECT key, value FROM settings WHERE key LIKE 'country_%'") as cur:
            rows = await cur.fetchall()

    rows = [r for r in rows if not r[0].endswith("_original")]
    rows.sort(key=lambda r: get_country_name(r[0].replace("country_", "")))

    settings = await db.get_settings()

    if not update.callback_query and not preserve_page:
        context.user_data["adm_country_page"] = 0
        
    page = context.user_data.get("adm_country_page", 0)
    per_page = 20
    
    start_idx = page * per_page
    end_idx = start_idx + per_page
    page_rows = rows[start_idx:end_idx]

    text = f"🌍 <b>Sotuvdagi davlatlar ro'yxati (Botda) - {page+1}-sahifa:</b>\n\n"
    
    if not rows:
        text += "Hozircha davlatlar qo'shilmagan."
    else:
        for k, v in page_rows:
            c_code = k.replace("country_", "")
            c_name = get_country_name(c_code)
            original_price = settings.get(f"country_{c_code}_original")
            api_price_uzs = (
                f"{int(float(original_price)):,} so'm"
                if original_price is not None
                else "Noma'lum"
            )
            sale_price = f"{int(float(v)):,.0f} so'm" if v else "0 so'm"
            text += f"• {c_name} ({c_code}): Asl: <b>{api_price_uzs}</b> | Sotuv: <b>{sale_price}</b>\n"

    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton("⬅️ Oldingi", callback_data=f"adm_country_page_{page - 1}"))
    if end_idx < len(rows):
        nav_buttons.append(InlineKeyboardButton("Keyingi ➡️", callback_data=f"adm_country_page_{page + 1}"))

    kbd_buttons = []
    if nav_buttons:
        kbd_buttons.append(nav_buttons)

    kbd_buttons.extend([
        [InlineKeyboardButton("➕ Davlat qo'shish", callback_data="adm_add_country_list")],
        [InlineKeyboardButton("✏️ Tahrirlash", callback_data="adm_edit_country_list")],
        [InlineKeyboardButton("➖ Davlatni o'chirish", callback_data="adm_remove_country_list")],
        [InlineKeyboardButton("📌 Xarid 1-sahifasini sozlash", callback_data="adm_firstpage")]
    ])
    
    kbd = InlineKeyboardMarkup(kbd_buttons)
    
    if update.callback_query:
        await update.callback_query.message.edit_text(text, parse_mode="HTML", reply_markup=kbd)
    else:
        await update.message.reply_text(text, parse_mode="HTML", reply_markup=kbd)

async def adm_country_page_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    page = int(query.data.split("_")[-1])
    context.user_data["adm_country_page"] = page
    await adm_countries_handler(update, context)

async def adm_back_to_catalog_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await adm_countries_handler(update, context)


async def _get_country_add_items(context: ContextTypes.DEFAULT_TYPE) -> list[tuple[str, str]]:
    api_countries = context.user_data.get("api_countries", {})
    async with db.get_connection() as dbase:
        async with await dbase.execute(
            "SELECT key FROM settings WHERE key LIKE 'country_%' AND key NOT LIKE '%_original'"
        ) as cur:
            sold_codes = {
                key.removeprefix("country_") for (key,) in await cur.fetchall()
            }

    countries = []
    for code, price in api_countries.items():
        name = get_country_name(code)
        price_uzs = int(float(price) * EXCHANGE_RATE)
        sold_mark = "✅ " if code in sold_codes else ""
        countries.append((
            name.casefold(),
            f"adm_pick_country_{code}",
            f"{sold_mark}{name} ({price_uzs:,} so'm)",
        ))

    countries.sort(key=lambda item: item[0])
    return [(callback, label) for _, callback, label in countries]


async def show_country_add_list(message, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["country_selection_mode"] = "add"
    items = await _get_country_add_items(context)
    page = _clamp_page(context.user_data.get("adm_clist_page", 0), len(items), 15)
    context.user_data["adm_clist_page"] = page
    keyboard = paginated_keyboard(
        items, page, per_page=15, prefix="adm_clist", back_callback="adm_back_to_catalog"
    )
    await message.reply_text(
        "🌍 <b>Qo'shish uchun davlatni tanlang:</b>\n✅ — davlat sotuvda mavjud",
        parse_mode="HTML",
        reply_markup=keyboard,
    )


async def _show_first_page_countries(query, context: ContextTypes.DEFAULT_TYPE, page: int = 0):
    async with db.get_connection() as dbase:
        async with await dbase.execute(
            "SELECT key FROM settings WHERE key LIKE 'country_%' AND key NOT LIKE '%_original'"
        ) as cur:
            rows = await cur.fetchall()

    countries = sorted(
        (key.replace("country_", "") for (key,) in rows),
        key=lambda code: get_country_name(code).casefold(),
    )
    selected_setting = await db.get_setting("purchase_first_page_order")
    selected = [code for code in (selected_setting or "").split(",") if code in countries]

    per_page = 14
    page_countries = countries[page * per_page:(page + 1) * per_page]
    buttons = []
    for code in page_countries:
        name = get_country_name(code)
        if code in selected:
            label = f"✅ {selected.index(code) + 1}. {name}"
        else:
            label = f"▫️ {name}"
        buttons.append([InlineKeyboardButton(label, callback_data=f"adm_firstpage_toggle_{code}")])

    navigation = []
    if page > 0:
        navigation.append(InlineKeyboardButton("⬅️", callback_data=f"adm_firstpage_page_{page - 1}"))
    if (page + 1) * per_page < len(countries):
        navigation.append(InlineKeyboardButton("➡️", callback_data=f"adm_firstpage_page_{page + 1}"))
    if navigation:
        buttons.append(navigation)

    buttons.append([InlineKeyboardButton("🧹 Tanlovni tozalash", callback_data="adm_firstpage_clear")])
    buttons.append([InlineKeyboardButton("🔙 Davlatlar katalogiga", callback_data="adm_back_to_catalog")])
    selected_names = [get_country_name(code) for code in selected]
    selected_text = "\n".join(
        f"{index}. {name}" for index, name in enumerate(selected_names, start=1)
    ) or "Hozircha tanlanmagan"
    await query.message.edit_text(
        "📌 <b>Xarid ro'yxatining 1-sahifasida ko'rinadigan davlatlarni tanlang.</b>\n"
        "Tanlangan davlatlar bosilgan tartibda chiqadi; qolganlari alifbo tartibida joylashadi "
        "(1-sahifa 14 ta davlat bilan to'ldiriladi).\n\n"
        f"<b>Tanlanganlar ({len(selected)}/14):</b>\n{selected_text}",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(buttons),
    )


async def adm_firstpage_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return
    context.user_data["adm_firstpage"] = 0
    await _show_first_page_countries(query, context)


async def adm_firstpage_page_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return
    page = int(query.data.rsplit("_", 1)[-1])
    context.user_data["adm_firstpage"] = page
    await _show_first_page_countries(query, context, page)


async def adm_firstpage_toggle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not await is_admin(query.from_user.id):
        await query.answer()
        return

    code = query.data.removeprefix("adm_firstpage_toggle_")
    async with db.get_connection() as dbase:
        async with await dbase.execute(
            "SELECT key FROM settings WHERE key LIKE 'country_%' AND key NOT LIKE '%_original'"
        ) as cur:
            active_codes = {
                key.replace("country_", "") for (key,) in await cur.fetchall()
            }
    current = await db.get_setting("purchase_first_page_order")
    selected = [
        item for item in (current or "").split(",")
        if item in active_codes
    ]
    if code in selected:
        selected.remove(code)
    elif len(selected) >= 14:
        await query.answer("1-sahifaga ko'pi bilan 14 ta davlat tanlanadi.", show_alert=True)
        return
    else:
        selected.append(code)

    await db.set_setting("purchase_first_page_order", ",".join(selected))
    await query.answer()
    await _show_first_page_countries(
        query, context, context.user_data.get("adm_firstpage", 0)
    )


async def adm_firstpage_clear_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not await is_admin(query.from_user.id):
        return
    await db.set_setting("purchase_first_page_order", "")
    await _show_first_page_countries(
        query, context, context.user_data.get("adm_firstpage", 0)
    )


async def adm_add_country_list_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    context.user_data["country_selection_mode"] = "add"
    await query.message.edit_text("⏳ API dan davlatlar olinmoqda...")
    api_countries = await spider.get_countries()

    if not api_countries:
        await query.message.edit_text("❌ API bilan ulanishda xatolik yoki davlatlar yo'q.")
        return

    context.user_data["api_countries"] = api_countries
    context.user_data["adm_clist_page"] = 0
    items = await _get_country_add_items(context)
    kbd = paginated_keyboard(items, 0, per_page=15, prefix="adm_clist", back_callback="adm_back_to_catalog")
    await query.message.edit_text(
        "🌍 <b>Qo'shish uchun davlatni tanlang:</b>\n✅ — davlat sotuvda mavjud",
        parse_mode="HTML",
        reply_markup=kbd
    )


async def adm_clist_page_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["country_selection_mode"] = "add"
    page = int(query.data.split("_")[-1])
    context.user_data["adm_clist_page"] = page

    items = await _get_country_add_items(context)

    kbd = paginated_keyboard(items, page, per_page=15, prefix="adm_clist", back_callback="adm_back_to_catalog")
    try:
        await query.message.edit_reply_markup(reply_markup=kbd)
    except Exception:
        pass


async def adm_pick_country_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    code = query.data.replace("adm_pick_country_", "")
    name = get_country_name(code)

    if (
        context.user_data.get("country_selection_mode") != "edit"
        and await db.get_setting(f"country_{code}") is not None
    ):
        await query.answer(f"{name} allaqachon sotuvda.", show_alert=True)
        return

    await query.answer()
    context.user_data["adm_action"] = "set_country_price"
    context.user_data["target_country"] = code
    context.user_data["target_country_name"] = name
    
    api_price = context.user_data.get("api_countries", {}).get(code)
    if api_price:
        api_price_uzs = f"{int(float(api_price) * EXCHANGE_RATE):,} so'm"
    else:
        api_price_uzs = "Noma'lum"

    current_sale_price = ""
    if context.user_data.get("country_selection_mode") == "edit":
        sale_price = await db.get_setting(f"country_{code}")
        if sale_price is not None:
            current_sale_price = (
                f"Amaldagi sotuv narxi: <b>{int(float(sale_price)):,} so'm</b>\n"
            )

    await query.message.delete()
    await query.message.chat.send_message(
        f"🌍 Siz <b>{name}</b> ({code}) ni tanladingiz.\n"
        f"{current_sale_price}"
        f"Asl narxi (API dagi): <b>{api_price_uzs}</b>\n\n"
        f"Sotish narxini so'mda kiriting (masalan: 15000):",
        parse_mode="HTML",
        reply_markup=cancel_keyboard()
    )

async def show_edit_country_list(message, context: ContextTypes.DEFAULT_TYPE, *, edit: bool = False):
    """Tahrirlash ro'yxatini saqlangan sahifada ko'rsatish."""
    context.user_data["country_selection_mode"] = "edit"
    per_page = 14

    async with db.get_connection() as dbase:
        async with await dbase.execute("SELECT key FROM settings WHERE key LIKE 'country_%'") as cur:
            rows = await cur.fetchall()

    rows = [r for r in rows if not r[0].endswith("_original")]
    rows.sort(key=lambda r: get_country_name(r[0].replace("country_", "")))

    send = message.edit_text if edit else message.reply_text
    if not rows:
        context.user_data["adm_edit_page"] = 0
        await send("❌ Hozircha davlatlar qo'shilmagan.")
        return

    async with db.get_connection() as dbase:
        async with await dbase.execute(
            "SELECT key, value FROM settings WHERE key LIKE 'country_%'"
        ) as cur:
            settings_rows = await cur.fetchall()

    country_prices = {}
    original_prices = {}
    for key, value in settings_rows:
        code = key.removeprefix("country_")
        if code.endswith("_original"):
            original_prices[code.removesuffix("_original")] = value
        else:
            country_prices[code] = value

    items = []
    for k in rows:
        code = k[0].replace("country_", "")
        name = get_country_name(code)
        original_price = original_prices.get(code)
        original_label = (
            f"{int(float(original_price)):,} so'm" if original_price is not None else "Noma'lum"
        )
        sale_label = f"{int(float(country_prices[code])):,} so'm"
        label = f"{name} | Asl: {original_label} | Sotuv: {sale_label}"
        items.append((f"adm_pick_country_{code}", label))

    page = _clamp_page(context.user_data.get("adm_edit_page", 0), len(items), per_page)
    context.user_data["adm_edit_page"] = page
    kbd = paginated_keyboard(items, page, per_page=per_page, prefix="adm_edit", back_callback="adm_back_to_catalog")

    await send(
        "✏️ <b>Narxini tahrirlash uchun davlatni tanlang:</b>\n"
        "<i>Asl narx | Sotuv narxi</i>",
        parse_mode="HTML",
        reply_markup=kbd
    )


async def adm_edit_country_list_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data.startswith("page_adm_edit_"):
        context.user_data["adm_edit_page"] = int(query.data.split("_")[-1])
    else:
        context.user_data["adm_edit_page"] = 0
    await show_edit_country_list(query.message, context, edit=True)


async def show_remove_country_list(
    message,
    context: ContextTypes.DEFAULT_TYPE,
    *,
    edit: bool = False,
    notice: str | None = None,
):
    """O'chirish ro'yxatini saqlangan sahifada ko'rsatish."""
    per_page = 14

    async with db.get_connection() as dbase:
        async with await dbase.execute("SELECT key FROM settings WHERE key LIKE 'country_%'") as cur:
            rows = await cur.fetchall()

    rows = [r for r in rows if not r[0].endswith("_original")]
    rows.sort(key=lambda r: get_country_name(r[0].replace("country_", "")))

    send = message.edit_text if edit else message.reply_text
    if not rows:
        context.user_data["adm_del_page"] = 0
        text = "❌ Hozircha davlatlar qo'shilmagan."
        if notice:
            text = f"{notice}\n\n{text}"
        await send(text, parse_mode="HTML")
        return

    items = []
    for k in rows:
        code = k[0].replace("country_", "")
        name = get_country_name(code)
        items.append((f"adm_del_country_{code}", name))

    page = _clamp_page(context.user_data.get("adm_del_page", 0), len(items), per_page)
    context.user_data["adm_del_page"] = page
    kbd = paginated_keyboard(items, page, per_page=per_page, prefix="adm_del", back_callback="adm_back_to_catalog")

    text = "❌ <b>O'chirish uchun davlatni tanlang:</b>"
    if notice:
        text = f"{notice}\n\n{text}"
    await send(text, parse_mode="HTML", reply_markup=kbd)


async def adm_remove_country_list_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data.startswith("page_adm_del_"):
        context.user_data["adm_del_page"] = int(query.data.split("_")[-1])
    else:
        context.user_data["adm_del_page"] = 0
    await show_remove_country_list(query.message, context, edit=True)


async def adm_del_country_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    code = query.data.replace("adm_del_country_", "")
    name = get_country_name(code)

    await db.del_setting(f"country_{code}")
    first_page_order = await db.get_setting("purchase_first_page_order")
    selected = [
        item for item in (first_page_order or "").split(",")
        if item != code
    ]
    await db.set_setting("purchase_first_page_order", ",".join(selected))
    await show_remove_country_list(
        query.message,
        context,
        edit=True,
        notice=f"✅ <b>{name}</b> sotuvdan olib tashlandi.",
    )


async def adm_channels_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """📢 Kanallar tugmasi (Admin)"""
    user_id = update.effective_user.id
    if not await is_admin(user_id):
        return

    channels = await db.get_channels()
    text = "📢 <b>Majburiy obuna kanallari:</b>\n\n"
    for ch in channels:
        text += f"• {ch['channel_name']} (<code>{ch['channel_id']}</code>)\n"

    kbd = InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ Kanal qo'shish", callback_data="adm_add_channel")],
        [InlineKeyboardButton("➖ Kanalni o'chirish", callback_data="adm_remove_channel")]
    ])
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=kbd)


async def adm_add_channel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["adm_action"] = "add_channel"
    await query.message.delete()
    await query.message.chat.send_message(
        "➕ Yangi kanal ID sini yoki username sini kiriting (masalan: @kanal_nomi yoki -100...):",
        reply_markup=cancel_keyboard()
    )


async def adm_remove_channel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    channels = await db.get_channels()
    if not channels:
        await query.message.edit_text("❌ Kanallar yo'q.")
        return

    kbd = []
    for ch in channels:
        kbd.append([InlineKeyboardButton(ch["channel_name"], callback_data=f"adm_del_ch_{ch['id']}")])

    await query.message.edit_text("❌ Qaysi kanalni olib tashlamoqchisiz?", reply_markup=InlineKeyboardMarkup(kbd))


async def adm_del_channel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chid = int(query.data.split("_")[-1])
    await db.del_channel(chid)
    await query.message.edit_text("✅ Kanal olib tashlandi.")


async def adm_set_card_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """💳 Karta sozlash (Admin)"""
    user_id = update.effective_user.id
    if not await is_admin(user_id):
        return

    card_num = await db.get_setting("card_number")
    card_owner = await db.get_setting("card_owner")

    context.user_data["adm_action"] = "set_card_number"
    await update.message.reply_text(
        f"Joriy karta: {card_num}\nEgasi: {card_owner}\n\n"
        f"Yangi karta raqamini kiriting (masalan: 8600 0000 0000 0000):",
        reply_markup=cancel_keyboard()
    )

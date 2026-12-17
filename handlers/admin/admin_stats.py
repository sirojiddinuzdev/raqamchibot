import html

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import BadRequest
from telegram.ext import ContextTypes

import database as db
from handlers.admin.admin_core import is_admin

# Davr tugmalari: callback -> (kun soni, yorliq)
STATS_PERIODS = {
    "stats_today": (1, "Bugun"),
    "stats_7d": (7, "7 kun"),
    "stats_30d": (30, "30 kun"),
    "stats_all": (None, "Jami"),
}
DEFAULT_STATS_PERIOD = "stats_7d"


def _money(value: float) -> str:
    return f"{int(value):,} so'm"


def _conversion(stats: dict) -> float:
    total = stats["total_users"] or 0
    buyers = stats["buyers"] or 0
    return buyers / total * 100 if total else 0.0


def _stats_keyboard(active: str) -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(
            f"• {label} •" if key == active else label,
            callback_data=key,
        )
        for key, (_, label) in STATS_PERIODS.items()
    ]
    return InlineKeyboardMarkup([buttons])


async def _build_stats_text(period_key: str) -> str:
    period_days = STATS_PERIODS[period_key][0]
    stats = await db.get_stats(period_days)
    title = STATS_PERIODS[period_key][1]

    lines = [
        f"📊 <b>Bot statistikasi</b> ({title})\n",
        f"👥 Foydalanuvchilar: <b>{stats['total_users']:,}</b>"
        f" (davrda yangi: <b>+{stats['new_users']:,}</b>)",
        f"🛒 Sotilgan raqamlar: <b>{stats['purchases']:,}</b> ta"
        f" ({stats['buyers']:,} xaridor)",
        f"🎯 Konversiya: <b>{_conversion(stats):.1f}%</b>"
        " <i>(xaridor / jami foydalanuvchi)</i>",
        f"💰 Tushum: <b>{_money(stats['revenue'])}</b>",
        f"💵 Tan narx: <b>{_money(stats['cost'])}</b>",
        f"📈 Sof foyda: <b>{_money(stats['profit'])}</b>",
        f"🧾 O'rtacha chek: <b>{_money(stats['avg_check'])}</b>",
    ]

    if stats["top_countries"]:
        lines.append("\n👑 <b>Top davlatlar:</b>")
        for index, row in enumerate(stats["top_countries"], start=1):
            name = html.escape(row["country_name"] or row["country"] or "?")
            lines.append(
                f"{index}. {name} ({html.escape(row['country'] or '')}) — "
                f"<b>{row['count']:,}</b> ta, foyda {_money(row['profit'])}"
            )
    else:
        lines.append("\n👑 Top davlatlar: hozircha xarid yo'q.")

    if stats["top_users"]:
        lines.append("\n🏅 <b>Top xaridorlar:</b>")
        for index, row in enumerate(stats["top_users"], start=1):
            name = row["username"] or row["full_name"] or str(row["user_id"])
            lines.append(
                f"{index}. {html.escape(name)} "
                f"(<code>{row['user_id']}</code>) — {_money(row['spent'])}"
            )

    deposits = stats["deposits"]
    lines.append(
        "\n💳 <b>Depozitlar:</b>\n"
        f"✅ Tasdiqlangan: <b>{deposits['confirmed']['count']:,}</b> ta"
        f" ({_money(deposits['confirmed']['amount'])})\n"
        f"⏳ Kutilayotgan: <b>{deposits['pending']['count']:,}</b> ta"
        f" ({_money(deposits['pending']['amount'])})\n"
        f"❌ Rad etilgan: <b>{deposits['rejected']['count']:,}</b> ta"
    )
    return "\n".join(lines)


async def adm_stats_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """📊 Statistika tugmasi."""
    user_id = update.effective_user.id
    if not await is_admin(user_id):
        return

    period_key = DEFAULT_STATS_PERIOD
    context.user_data["stats_period"] = period_key
    await update.message.reply_text(
        await _build_stats_text(period_key),
        parse_mode="HTML",
        reply_markup=_stats_keyboard(period_key),
    )


async def adm_stats_period_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    """Davr tugmalari: Bugun / 7 kun / 30 kun / Jami."""
    query = update.callback_query
    if not await is_admin(query.from_user.id):
        await query.answer("Ruxsat yo'q.", show_alert=True)
        return
    await query.answer()

    period_key = query.data
    if period_key not in STATS_PERIODS:
        return
    context.user_data["stats_period"] = period_key

    try:
        await query.message.edit_text(
            await _build_stats_text(period_key),
            parse_mode="HTML",
            reply_markup=_stats_keyboard(period_key),
        )
    except BadRequest as exc:
        if "Message is not modified" not in str(exc):
            raise

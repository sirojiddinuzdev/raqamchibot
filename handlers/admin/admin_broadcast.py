"""
Ommaviy xabar — tasdiqlash, fonda yuborish va progress.

Oqim:
  1. Admin xabarni kiritadi (matn yoki media — farqi yo'q)
  2. Qabul qiluvchilar soni va taxminiy vaqt bilan tasdiqlash so'raladi
  3. Tasdiqlangach yuborish `asyncio.create_task` bilan fonda ketadi
     (admin panel band bo'lmaydi), progress har 3 daqiqada yangilanadi
"""
import asyncio
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import TelegramError
from telegram.ext import ContextTypes

import database as db
from helpers import admin_main_keyboard
from handlers.admin.admin_core import is_admin

logger = logging.getLogger(__name__)

PROGRESS_INTERVAL_SECONDS = 180  # 3 daqiqa
SEND_DELAY_SECONDS = 0.05  # ~20 ta xabar/sekund


# ─── Tasdiqlash ─────────────────────────────────────────────

async def show_broadcast_confirm(update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Xabarni saqlab, qabul qiluvchilar soni va taxminiy vaqtni ko'rsatib tasdiq so'raydi."""
    draft = context.user_data.get("broadcast_draft")
    users_count = await db.get_users_count()

    text = (
        "📨 <b>Ommaviy xabar — tasdiqlash</b>\n\n"
        f"👥 Qabul qiluvchilar: <b>{users_count}</b> ta\n"
        f"⏱ Taxminiy vaqt: <b>{_fmt_duration(users_count)}</b>\n\n"
        "Xabarni yuborishni tasdiqlaysizmi?"
    )
    reply_markup = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Yuborish", callback_data="broadcast_confirm"),
            InlineKeyboardButton("❌ Bekor qilish", callback_data="broadcast_cancel"),
        ]
    ])
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=reply_markup)


async def broadcast_confirm_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tasdiqlanganda — fonda yuborishni boshlaydi, admin panel band bo'lmaydi."""
    query = update.callback_query
    if not await is_admin(query.from_user.id):
        await query.answer("Ruxsat yo'q.", show_alert=True)
        return

    draft = context.user_data.pop("broadcast_draft", None)
    context.user_data.pop("adm_action", None)
    if draft is None:
        await query.answer("❌ Xabar topilmadi, qaytadan boshlang.", show_alert=True)
        return

    await query.answer()
    try:
        await query.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    # Tasdiqlangach darhol admin panel qaytariladi (bekor tugmasi qolmasin)
    try:
        await query.message.chat.send_message(
            "👨‍💻 Admin panel:", reply_markup=admin_main_keyboard()
        )
    except Exception:
        pass
    await start_broadcast_job(update, context, draft)


async def broadcast_cancel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not await is_admin(query.from_user.id):
        await query.answer("Ruxsat yo'q.", show_alert=True)
        return
    context.user_data.pop("broadcast_draft", None)
    context.user_data.pop("adm_action", None)
    await query.answer()
    try:
        await query.message.edit_text("❌ Ommaviy xabar bekor qilindi.")
    except Exception:
        pass
    await query.message.chat.send_message(
        "👨‍💻 Admin panel:", reply_markup=admin_main_keyboard()
    )


# ─── Fonda yuborish ─────────────────────────────────────────

async def start_broadcast_job(update, context: ContextTypes.DEFAULT_TYPE, draft_message) -> None:
    """Yuborishni fonda boshlash; handler darhol qaytadi (admin panel band bo'lmaydi)."""
    if draft_message is None:
        await update.effective_chat.send_message("❌ Xabar topilmadi, qaytadan boshlang.")
        return

    users = await db.get_all_users()
    total = len(users)

    start_text = (
        "🚀 <b>Ommaviy xabar yuborish boshlandi!</b>\n\n"
        f"👥 Qabul qiluvchilar: <b>{total}</b> ta\n"
        f"⏱ Taxminiy vaqt: <b>{_fmt_duration(total)}</b>\n\n"
        "📊 Progress har 3 daqiqada yangilanadi."
    )
    progress_msg = await update.effective_chat.send_message(start_text, parse_mode="HTML")

    state = {"total": total, "sent": 0, "failed": 0, "done": False}
    job_key = _job_name(progress_msg.chat_id)

    context.job_queue.run_repeating(
        _progress_job,
        interval=PROGRESS_INTERVAL_SECONDS,
        first=PROGRESS_INTERVAL_SECONDS,
        name=job_key,
        data={
            "chat_id": progress_msg.chat_id,
            "message_id": progress_msg.message_id,
            "state": state,
        },
    )
    state["job_key"] = job_key

    asyncio.create_task(
        _broadcast_worker(context, draft_message, progress_msg, users, state),
        name=f"broadcast_worker_{progress_msg.chat_id}",
    )


def _job_name(chat_id: int) -> str:
    return f"broadcast_progress_{chat_id}"


def _stop_progress_job(context: ContextTypes.DEFAULT_TYPE, state: dict) -> None:
    jq = getattr(context, "job_queue", None)
    job_key = state.get("job_key")
    if not jq or not job_key:
        return
    for job in jq.get_jobs_by_name(job_key):
        job.schedule_removal()


async def _broadcast_worker(context, draft_message, progress_msg, users, state) -> None:
    """Xabarni yuborish (fonda). Matn ham, media ham `copy` bilan ketadi."""
    try:
        for user in users:
            uid = user["user_id"]
            try:
                await draft_message.copy(uid)
                state["sent"] += 1
            except TelegramError:
                state["failed"] += 1
            except Exception:
                logger.exception("Xabar yuborishda xatolik: %s", uid)
                state["failed"] += 1
            await asyncio.sleep(SEND_DELAY_SECONDS)
    except Exception:
        logger.exception("Ommaviy xabar paytida kutilmagan xatolik")
    finally:
        state["done"] = True
        _stop_progress_job(context, state)
        await _send_final(progress_msg, state)


async def _progress_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Har 3 daqiqada progress xabarini tahrirlaydi."""
    data = context.job.data
    state = data["state"]
    if state.get("done"):
        context.job.schedule_removal()
        return
    try:
        await context.bot.edit_message_text(
            chat_id=data["chat_id"],
            message_id=data["message_id"],
            text=_progress_text(state),
            parse_mode="HTML",
        )
    except Exception as exc:
        logger.debug("Broadcast progress edit skipped: %s", exc)


def _progress_text(state: dict) -> str:
    total = state["total"]
    sent = state["sent"]
    failed = state["failed"]
    percent = (sent / total * 100) if total else 100
    return (
        "📤 <b>Ommaviy xabar yuborilmoqda...</b>\n\n"
        f"📤 Yuborildi: <b>{sent}</b> / {total} ta ({percent:.1f}%)\n"
        f"❌ Yuborilmadi: {failed} ta\n\n"
        "📊 Progress har 3 daqiqada yangilanadi."
    )


async def _send_final(progress_msg, state) -> None:
    text = (
        "✅ <b>Ommaviy xabar yuborish tugadi!</b>\n\n"
        f"📤 Yuborildi: <b>{state['sent']}</b> ta\n"
        f"❌ Yuborilmadi: <b>{state['failed']}</b> ta\n"
        f"👥 Jami: <b>{state['total']}</b> ta"
    )
    try:
        await progress_msg.edit_text(text, parse_mode="HTML")
    except Exception:
        pass
    try:
        await progress_msg.chat.send_message("👨‍💻 Admin panel:", reply_markup=admin_main_keyboard())
    except Exception:
        pass


def _fmt_duration(user_count: int) -> str:
    """Taxminiy yuborish vaqti (0.05s/xabar + tarmoq)."""
    seconds = user_count * SEND_DELAY_SECONDS
    if seconds < 60:
        return f"{max(1, int(seconds))} soniya"
    minutes = seconds / 60
    if minutes < 60:
        return f"~{int(minutes)} daqiqa"
    return f"~{minutes:.1f} soat"

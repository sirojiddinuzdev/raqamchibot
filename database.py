"""PostgreSQL database access for the bot."""

import json
import logging
import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, AsyncGenerator
from zoneinfo import ZoneInfo

from psycopg import AsyncConnection
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "")
_pool: AsyncConnectionPool | None = None

BACKUP_TABLES = (
    "users",
    "purchases",
    "deposits",
    "channels",
    "promocodes",
    "promocode_uses",
    "join_requests",
    "smm_orders",
    "support_messages",
    "settings",
)

_BACKUP_ORDER_BY = {
    "users": "user_id",
    "purchases": "id",
    "deposits": "id",
    "channels": "id",
    "promocodes": "id",
    "promocode_uses": "user_id, promocode_id",
    "join_requests": "user_id, chat_id",
    "smm_orders": "id",
    "support_messages": "id",
    "settings": "key",
}

_SEQUENCE_TABLES = ("purchases", "deposits", "channels", "promocodes", "smm_orders", "support_messages")


@asynccontextmanager
async def get_connection() -> AsyncGenerator[AsyncConnection[Any], None]:
    """Acquire a pooled PostgreSQL connection for one transaction."""
    if _pool is None:
        raise RuntimeError("Database pool is not initialized; call init_db() first.")

    async with _pool.connection() as connection:
        yield connection


async def _initialize_database() -> None:
    """Open the PostgreSQL pool and apply the idempotent initial schema."""
    global _pool

    if not DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL is required. Configure a PostgreSQL connection URL."
        )

    if _pool is None:
        _pool = AsyncConnectionPool(
            DATABASE_URL,
            min_size=1,
            max_size=10,
            open=False,
        )
        try:
            await _pool.open(wait=True)
        except Exception:
            await _pool.close()
            _pool = None
            raise

    async with get_connection() as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version    INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT (CURRENT_TIMESTAMP::text)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id     BIGINT PRIMARY KEY,
                username    TEXT,
                full_name   TEXT,
                balance     DOUBLE PRECISION DEFAULT 0.0,
                is_banned   INTEGER DEFAULT 0,
                joined_at   TEXT DEFAULT (
                    to_char(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')
                ),
                referred_by BIGINT,
                lang        TEXT DEFAULT 'uz'
            )
        """)
        await db.execute(
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS "
            "referral_confirmed BOOLEAN NOT NULL DEFAULT TRUE"
        )
        await db.execute("""
            CREATE TABLE IF NOT EXISTS purchases (
                id             BIGSERIAL PRIMARY KEY,
                user_id        BIGINT,
                country        TEXT,
                country_name   TEXT,
                number         TEXT,
                hash_code      TEXT,
                price          DOUBLE PRECISION,
                code           TEXT,
                password       TEXT,
                status         TEXT DEFAULT 'pending',
                bought_at      TEXT DEFAULT (
                    to_char(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')
                ),
                original_price DOUBLE PRECISION DEFAULT 0.0,
                receipt_status TEXT NOT NULL DEFAULT 'not_requested',
                receipt_deadline TIMESTAMPTZ
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS deposits (
                id           BIGSERIAL PRIMARY KEY,
                user_id      BIGINT,
                amount       DOUBLE PRECISION,
                check_file   TEXT,
                admin_msg    TEXT,
                status       TEXT DEFAULT 'pending',
                created_at   TEXT DEFAULT (
                    to_char(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')
                ),
                confirmed_at TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS channels (
                id           BIGSERIAL PRIMARY KEY,
                channel_id   TEXT UNIQUE,
                channel_name TEXT,
                channel_link TEXT,
                added_at     TEXT DEFAULT (
                    to_char(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')
                )
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS promocodes (
                id         BIGSERIAL PRIMARY KEY,
                code       TEXT UNIQUE,
                amount     DOUBLE PRECISION,
                uses       INTEGER DEFAULT 0,
                max_uses   INTEGER DEFAULT 1,
                expires_at TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS promocode_uses (
                user_id      BIGINT,
                promocode_id BIGINT,
                UNIQUE(user_id, promocode_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS join_requests (
                user_id BIGINT,
                chat_id TEXT,
                UNIQUE(user_id, chat_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS smm_orders (
                id            BIGSERIAL PRIMARY KEY,
                user_id       BIGINT,
                service_id    INTEGER,
                service_name  TEXT,
                platform      TEXT,
                link          TEXT,
                quantity      BIGINT,
                api_cost      DOUBLE PRECISION DEFAULT 0.0,
                sale_price    DOUBLE PRECISION DEFAULT 0.0,
                smm_order_id  TEXT,
                status        TEXT DEFAULT 'pending',
                remains       BIGINT,
                created_at    TEXT DEFAULT (
                    to_char(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')
                ),
                status_checked_at TEXT,
                completion_notified BOOLEAN NOT NULL DEFAULT FALSE,
                stale_alerted BOOLEAN NOT NULL DEFAULT FALSE
            )
        """)
        await db.execute(
            "ALTER TABLE smm_orders ADD COLUMN IF NOT EXISTS remains BIGINT"
        )
        await db.execute(
            "ALTER TABLE smm_orders ADD COLUMN IF NOT EXISTS "
            "completion_notified BOOLEAN NOT NULL DEFAULT FALSE"
        )
        await db.execute(
            "ALTER TABLE smm_orders ADD COLUMN IF NOT EXISTS "
            "stale_alerted BOOLEAN NOT NULL DEFAULT FALSE"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_smm_orders_user_id ON smm_orders (user_id)"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_smm_orders_smm_order_id "
            "ON smm_orders (smm_order_id)"
        )

        await db.execute("""
            CREATE TABLE IF NOT EXISTS support_messages (
                id         BIGSERIAL PRIMARY KEY,
                user_id    BIGINT NOT NULL,
                sender     TEXT NOT NULL,
                text       TEXT NOT NULL,
                created_at TEXT DEFAULT (
                    to_char(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS')
                ),
                read_by_admin BOOLEAN NOT NULL DEFAULT FALSE
            )
        """)
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_support_messages_user_id "
            "ON support_messages (user_id)"
        )

        # Keep databases created by earlier PostgreSQL schema versions upgradeable.
        await db.execute(
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS lang TEXT DEFAULT 'uz'"
        )
        await db.execute(
            "ALTER TABLE purchases ADD COLUMN IF NOT EXISTS "
            "original_price DOUBLE PRECISION DEFAULT 0.0"
        )
        await db.execute(
            "ALTER TABLE purchases ADD COLUMN IF NOT EXISTS "
            "receipt_status TEXT NOT NULL DEFAULT 'not_requested'"
        )
        await db.execute(
            "ALTER TABLE purchases ADD COLUMN IF NOT EXISTS "
            "receipt_deadline TIMESTAMPTZ"
        )

        await db.execute("""
            INSERT INTO settings (key, value) VALUES
                ('card_number', '8600 0000 0000 0000'),
                ('card_owner', 'Bot Admin'),
                ('support_link', 'https://t.me/admin'),
                ('welcome_msg', 'Xush kelibsiz! 👋')
            ON CONFLICT (key) DO NOTHING
        """)
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_purchases_user_id ON purchases (user_id)"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_users_referred_by ON users (referred_by)"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_purchases_status ON purchases (status)"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_purchases_bought_at ON purchases (bought_at)"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_deposits_user_id ON deposits (user_id)"
        )
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_deposits_status ON deposits (status)"
        )
        await db.execute(
            "INSERT INTO schema_migrations (version) VALUES (1) "
            "ON CONFLICT (version) DO NOTHING"
        )

    logger.info("PostgreSQL database is ready")


async def init_db() -> None:
    try:
        await _initialize_database()
    except Exception:
        await close_db()
        raise


async def close_db() -> None:
    """Close the PostgreSQL pool during application shutdown."""
    global _pool

    if _pool is not None:
        await _pool.close()
        _pool = None


async def get_user(user_id: int) -> dict | None:
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute("SELECT * FROM users WHERE user_id = %s", (user_id,))
            row = await cur.fetchone()
            return dict(row) if row else None


async def create_user(
    user_id: int, username: str, full_name: str, referred_by: int | None = None
) -> bool:
    async with get_connection() as db:
        cursor = await db.execute(
            """INSERT INTO users (
                   user_id, username, full_name, referred_by, referral_confirmed
               )
               VALUES (%s, %s, %s, %s, %s) ON CONFLICT (user_id) DO NOTHING""",
            (
                user_id,
                username,
                full_name,
                referred_by,
                referred_by is None,
            ),
        )
        return cursor.rowcount > 0


async def confirm_referral(user_id: int) -> int | None:
    """Confirm a new referral once the invited user passes subscription checks."""
    async with get_connection() as db:
        row = await (await db.execute(
            """UPDATE users
               SET referral_confirmed = TRUE
               WHERE user_id = %s
                 AND referred_by IS NOT NULL
                 AND referral_confirmed = FALSE
               RETURNING referred_by""",
            (user_id,),
        )).fetchone()
        return row[0] if row else None


async def get_referral_count(user_id: int) -> int:
    async with get_connection() as db:
        row = await (await db.execute(
            """SELECT COUNT(*) FROM users
               WHERE referred_by = %s AND referral_confirmed = TRUE""",
            (user_id,),
        )).fetchone()
        return row[0] if row else 0


async def get_user_referrals(user_id: int, limit: int = 50) -> list[dict]:
    """Foydalanuvchi taklif qilgan odamlar ro'yxati (yangilari birinchi)."""
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                """SELECT user_id, username, full_name, joined_at, referral_confirmed
                   FROM users
                   WHERE referred_by = %s
                   ORDER BY joined_at DESC
                   LIMIT %s""",
                (user_id, limit),
            )
            return [dict(r) for r in await cur.fetchall()]


async def get_user_lang(user_id: int) -> str:
    async with get_connection() as db:
        row = await (await db.execute(
            "SELECT lang FROM users WHERE user_id = %s", (user_id,)
        )).fetchone()
        return row[0] if row and row[0] else "uz"


async def set_user_lang(user_id: int, lang: str) -> None:
    async with get_connection() as db:
        await db.execute(
            "UPDATE users SET lang = %s WHERE user_id = %s", (lang, user_id)
        )


async def update_balance(user_id: int, delta: float) -> None:
    async with get_connection() as db:
        await db.execute(
            "UPDATE users SET balance = balance + %s WHERE user_id = %s",
            (delta, user_id),
        )


async def decrease_balance(user_id: int, amount: float) -> bool:
    async with get_connection() as db:
        cur = await db.execute(
            "UPDATE users SET balance = balance - %s "
            "WHERE user_id = %s AND balance >= %s",
            (amount, user_id, amount),
        )
        return cur.rowcount > 0


async def set_balance(user_id: int, amount: float) -> None:
    async with get_connection() as db:
        await db.execute(
            "UPDATE users SET balance = %s WHERE user_id = %s", (amount, user_id)
        )


async def get_all_users() -> list[dict]:
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute("SELECT * FROM users")
            return [dict(row) for row in await cur.fetchall()]


async def get_users_page(limit: int = 10, offset: int = 0) -> list[dict]:
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                "SELECT * FROM users ORDER BY joined_at DESC LIMIT %s OFFSET %s",
                (limit, offset),
            )
            return [dict(row) for row in await cur.fetchall()]


async def get_users_count() -> int:
    async with get_connection() as db:
        row = await (await db.execute("SELECT COUNT(*) FROM users")).fetchone()
        return row[0] if row else 0


async def get_referral_stats(user_id: int) -> tuple[int, list[dict]]:
    async with get_connection() as db:
        user_count = await (await db.execute(
            """SELECT COUNT(*) FROM users
               WHERE referred_by = %s AND referral_confirmed = TRUE""",
            (user_id,),
        )).fetchone()
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                """SELECT referrer.user_id, referrer.username, referrer.full_name,
                          COUNT(invited.user_id) AS referrals
                   FROM users AS referrer
                   JOIN users AS invited
                     ON invited.referred_by = referrer.user_id
                    AND invited.referral_confirmed = TRUE
                   GROUP BY referrer.user_id, referrer.username, referrer.full_name
                   ORDER BY referrals DESC, referrer.user_id ASC
                   LIMIT 10"""
            )
            leaderboard = [dict(row) for row in await cur.fetchall()]
    return (user_count[0] if user_count else 0), leaderboard


async def get_admin_referral_stats() -> tuple[int, list[dict]]:
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                """WITH referral_counts AS (
                       SELECT referrer.user_id, referrer.username, referrer.full_name,
                              COUNT(invited.user_id) AS referrals
                       FROM users AS referrer
                       JOIN users AS invited
                         ON invited.referred_by = referrer.user_id
                        AND invited.referral_confirmed = TRUE
                       GROUP BY referrer.user_id, referrer.username, referrer.full_name
                   )
                   SELECT COALESCE(SUM(referrals), 0) AS total_referrals
                   FROM referral_counts"""
            )
            total = await cur.fetchone()
            await cur.execute(
                """WITH referral_counts AS (
                       SELECT referrer.user_id, referrer.username, referrer.full_name,
                              COUNT(invited.user_id) AS referrals
                       FROM users AS referrer
                       JOIN users AS invited
                         ON invited.referred_by = referrer.user_id
                        AND invited.referral_confirmed = TRUE
                       GROUP BY referrer.user_id, referrer.username, referrer.full_name
                   )
                   SELECT user_id, username, full_name, referrals
                   FROM referral_counts
                   ORDER BY referrals DESC, user_id ASC
                   LIMIT 10"""
            )
            leaderboard = [dict(row) for row in await cur.fetchall()]
    return (total["total_referrals"] if total else 0), leaderboard


async def get_settings() -> dict:
    async with get_connection() as db:
        rows = await (await db.execute("SELECT key, value FROM settings")).fetchall()
        return {key: value for key, value in rows}


async def add_join_request(user_id: int, chat_id: str) -> None:
    async with get_connection() as db:
        await db.execute(
            "INSERT INTO join_requests (user_id, chat_id) VALUES (%s, %s) "
            "ON CONFLICT (user_id, chat_id) DO NOTHING",
            (user_id, str(chat_id)),
        )


async def has_join_request(user_id: int, chat_id: str) -> bool:
    chat_str = str(chat_id)
    variations = [chat_str]
    if not chat_str.startswith("-100"):
        if chat_str.startswith("-"):
            variations.append(f"-100{chat_str[1:]}")
        else:
            variations.append(f"-100{chat_str}")

    async with get_connection() as db:
        for channel_id in variations:
            row = await (await db.execute(
                "SELECT 1 FROM join_requests WHERE user_id = %s AND chat_id = %s",
                (user_id, channel_id),
            )).fetchone()
            if row is not None:
                return True
        return False


async def create_purchase(
    user_id: int,
    country: str,
    country_name: str,
    number: str,
    hash_code: str,
    price: float,
    original_price: float = 0.0,
) -> int:
    async with get_connection() as db:
        row = await (await db.execute(
            """INSERT INTO purchases
               (user_id, country, country_name, number, hash_code, price, original_price)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               RETURNING id""",
            (user_id, country, country_name, number, hash_code, price, original_price),
        )).fetchone()
        return row[0]


async def set_purchase_code(purchase_id: int, code: str, password: str) -> None:
    async with get_connection() as db:
        await db.execute(
            "UPDATE purchases SET code = %s, password = %s, status = 'completed' "
            "WHERE id = %s",
            (code, password, purchase_id),
        )


async def get_purchase(purchase_id: int) -> dict | None:
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute("SELECT * FROM purchases WHERE id = %s", (purchase_id,))
            row = await cur.fetchone()
            return dict(row) if row else None


async def start_purchase_receipt_prompt(
    purchase_id: int, user_id: int
) -> datetime | None:
    async with get_connection() as db:
        row = await (await db.execute(
            """UPDATE purchases
               SET receipt_status = 'awaiting',
                   receipt_deadline = CURRENT_TIMESTAMP + INTERVAL '5 minutes'
               WHERE id = %s AND user_id = %s
                 AND code IS NOT NULL AND receipt_status = 'not_requested'
               RETURNING receipt_deadline""",
            (purchase_id, user_id),
        )).fetchone()
        return row[0] if row else None


async def reset_purchase_receipt_prompt(purchase_id: int) -> None:
    async with get_connection() as db:
        await db.execute(
            """UPDATE purchases
               SET receipt_status = 'not_requested', receipt_deadline = NULL
               WHERE id = %s AND receipt_status = 'awaiting'""",
            (purchase_id,),
        )


async def get_pending_purchase_receipts() -> list[dict]:
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                """SELECT id, user_id, receipt_deadline FROM purchases
                   WHERE receipt_status = 'awaiting'"""
            )
            return [dict(row) for row in await cur.fetchall()]


async def claim_purchase_receipt(
    purchase_id: int, user_id: int, expired_only: bool = False
) -> dict | None:
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                """UPDATE purchases
                   SET receipt_status = 'posting'
                   WHERE id = %s AND user_id = %s AND receipt_status = 'awaiting'
                     AND (
                         (%s = TRUE AND receipt_deadline <= CURRENT_TIMESTAMP)
                         OR (%s = FALSE AND receipt_deadline > CURRENT_TIMESTAMP)
                     )
                   RETURNING *""",
                (purchase_id, user_id, expired_only, expired_only),
            )
            row = await cur.fetchone()
            return dict(row) if row else None


async def finish_purchase_receipt(purchase_id: int) -> None:
    async with get_connection() as db:
        await db.execute(
            """UPDATE purchases
               SET receipt_status = 'posted', receipt_deadline = NULL
               WHERE id = %s AND receipt_status = 'posting'""",
            (purchase_id,),
        )


async def release_purchase_receipt(purchase_id: int) -> None:
    async with get_connection() as db:
        await db.execute(
            """UPDATE purchases
               SET receipt_status = 'awaiting'
               WHERE id = %s AND receipt_status = 'posting'""",
            (purchase_id,),
        )


async def get_user_purchases(user_id: int) -> list[dict]:
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                "SELECT * FROM purchases WHERE user_id = %s "
                "ORDER BY bought_at DESC LIMIT 20",
                (user_id,),
            )
            return [dict(row) for row in await cur.fetchall()]


async def get_user_purchase_history(
    user_id: int, offset: int = 0, limit: int = 11
) -> list[dict]:
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                "SELECT * FROM purchases WHERE user_id = %s AND status = 'completed' "
                "ORDER BY bought_at DESC, id DESC LIMIT %s OFFSET %s",
                (user_id, limit, offset),
            )
            return [dict(row) for row in await cur.fetchall()]


async def create_deposit(user_id: int, amount: float, check_file: str) -> int:
    async with get_connection() as db:
        row = await (await db.execute(
            "INSERT INTO deposits (user_id, amount, check_file) "
            "VALUES (%s, %s, %s) RETURNING id",
            (user_id, amount, check_file),
        )).fetchone()
        return row[0]


async def update_deposit_status(deposit_id: int, status: str) -> None:
    async with get_connection() as db:
        confirmed_at = (
            datetime.now(timezone.utc).strftime(_DATE_FORMAT)
            if status == "confirmed"
            else None
        )
        await db.execute(
            "UPDATE deposits SET status = %s, confirmed_at = %s WHERE id = %s",
            (status, confirmed_at, deposit_id),
        )


async def get_channels() -> list[dict]:
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute("SELECT * FROM channels")
            return [dict(row) for row in await cur.fetchall()]


async def add_channel(channel_id: str, channel_name: str, channel_link: str) -> None:
    async with get_connection() as db:
        await db.execute(
            """INSERT INTO channels (channel_id, channel_name, channel_link)
               VALUES (%s, %s, %s)
               ON CONFLICT (channel_id) DO UPDATE SET
                   channel_name = EXCLUDED.channel_name,
                   channel_link = EXCLUDED.channel_link""",
            (channel_id, channel_name, channel_link),
        )


async def del_channel(channel_id: int) -> None:
    async with get_connection() as db:
        await db.execute("DELETE FROM channels WHERE id = %s", (channel_id,))


async def get_setting(key: str) -> str | None:
    async with get_connection() as db:
        row = await (await db.execute(
            "SELECT value FROM settings WHERE key = %s", (key,)
        )).fetchone()
        return row[0] if row else None


async def set_setting(key: str, value: str) -> None:
    async with get_connection() as db:
        await db.execute(
            """INSERT INTO settings (key, value) VALUES (%s, %s)
               ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value""",
            (key, value),
        )


async def update_country_original_prices(prices: dict[str, int]) -> list[dict]:
    """Update API original prices for countries currently on sale."""
    changes = []
    async with get_connection() as db:
        rows = await (await db.execute(
            """SELECT key, value FROM settings
               WHERE key LIKE 'country_%' AND key NOT LIKE '%_original'"""
        )).fetchall()
        original_rows = await (await db.execute(
            """SELECT key, value FROM settings
               WHERE key LIKE 'country_%_original'"""
        )).fetchall()
        original_prices = {
            key.removeprefix("country_").removesuffix("_original"): value
            for key, value in original_rows
        }

        for key, _sale_price in rows:
            country_code = key.removeprefix("country_")
            if country_code not in prices:
                continue

            new_price = prices[country_code]
            try:
                old_price = int(float(original_prices.get(country_code)))
            except (TypeError, ValueError, OverflowError):
                old_price = None

            if old_price != new_price:
                await db.execute(
                    """INSERT INTO settings (key, value) VALUES (%s, %s)
                       ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value""",
                    (f"country_{country_code}_original", str(new_price)),
                )
                if old_price is not None:
                    changes.append({
                        "country": country_code,
                        "old_price": old_price,
                        "new_price": new_price,
                    })
    return changes


async def del_setting(key: str) -> None:
    async with get_connection() as db:
        await db.execute("DELETE FROM settings WHERE key = %s", (key,))


TASHKENT_TZ = ZoneInfo("Asia/Tashkent")

# Sana TEXT sifatida 'YYYY-MM-DD HH:MM:SS' (UTC) ko'rinishida saqlanadi,
# shuning uchun chegara ham aynan shu formatda hisoblanadi.
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def period_cutoff(period_days: int | None) -> str | None:
    """Toshkent kalendar kunlari bo'yicha davr boshlanishini UTC matnida qaytaradi."""
    if period_days is None:
        return None
    now = datetime.now(TASHKENT_TZ)
    start_local = (now - timedelta(days=period_days - 1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return start_local.astimezone(timezone.utc).strftime(_DATE_FORMAT)


def _purchase_cost_sql(alias: str = "p") -> str:
    """Tarixiy tan narxni oladi; eski yozuvlarda u yo'q bo'lsa joriy narxga tayanadi."""
    return (
        "SUM(CASE WHEN {p}.original_price > 0 THEN {p}.original_price "
        "ELSE COALESCE(CASE WHEN s.value ~ '^[0-9]+(\\.[0-9]+)?$' "
        "THEN s.value::double precision ELSE 0 END, 0) END)"
    ).format(p=alias)


async def get_stats(period_days: int | None = None) -> dict:
    """Davr bo'yicha statistika: xaridlar, tushum, tan narx, foyda, depozitlar."""
    cutoff = period_cutoff(period_days)
    extra_filter = "" if cutoff is None else "AND p.bought_at >= %s"
    params: tuple = () if cutoff is None else (cutoff,)

    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                f"""SELECT COUNT(*) AS count,
                           COUNT(DISTINCT p.user_id) AS buyers,
                           COALESCE(SUM(p.price), 0) AS revenue,
                           COALESCE({_purchase_cost_sql("p")}, 0) AS cost
                    FROM purchases p
                    LEFT JOIN settings s
                      ON s.key = 'country_' || p.country || '_original'
                    WHERE p.status = 'completed' {extra_filter}""",
                params,
            )
            summary = dict(await cur.fetchone())

            await cur.execute(
                f"""SELECT p.country, p.country_name,
                           COUNT(*) AS count,
                           COALESCE(SUM(p.price), 0) AS revenue,
                           COALESCE({_purchase_cost_sql("p")}, 0) AS cost
                    FROM purchases p
                    LEFT JOIN settings s
                      ON s.key = 'country_' || p.country || '_original'
                    WHERE p.status = 'completed' {extra_filter}
                    GROUP BY p.country, p.country_name
                    ORDER BY count DESC, p.country
                    LIMIT 5""",
                params,
            )
            top_countries = [dict(row) for row in await cur.fetchall()]

            await cur.execute(
                f"""SELECT p.user_id, u.username, u.full_name,
                           COUNT(*) AS count,
                           COALESCE(SUM(p.price), 0) AS spent
                    FROM purchases p
                    LEFT JOIN users u ON u.user_id = p.user_id
                    WHERE p.status = 'completed' {extra_filter}
                    GROUP BY p.user_id, u.username, u.full_name
                    ORDER BY spent DESC, p.user_id
                    LIMIT 5""",
                params,
            )
            top_users = [dict(row) for row in await cur.fetchall()]

            await cur.execute("SELECT COUNT(*) AS count FROM users")
            total_users = (await cur.fetchone())["count"]

            user_filter = "" if cutoff is None else "WHERE joined_at >= %s"
            await cur.execute(
                f"SELECT COUNT(*) AS count FROM users {user_filter}",
                params if user_filter else (),
            )
            new_users = (await cur.fetchone())["count"]

            dep_filter = "" if cutoff is None else "WHERE created_at >= %s"
            await cur.execute(
                f"""SELECT status, COUNT(*) AS count,
                           COALESCE(SUM(amount), 0) AS amount
                    FROM deposits {dep_filter}
                    GROUP BY status""",
                params,
            )
            deposits = {
                row["status"] or "pending": {
                    "count": row["count"],
                    "amount": float(row["amount"]),
                }
                for row in await cur.fetchall()
            }
            for status in ("pending", "confirmed", "rejected"):
                deposits.setdefault(status, {"count": 0, "amount": 0.0})

    count = summary["count"] or 0
    revenue = float(summary["revenue"] or 0)
    cost = float(summary["cost"] or 0)
    for row in top_countries:
        row["revenue"] = float(row["revenue"])
        row["cost"] = float(row["cost"])
        row["profit"] = row["revenue"] - row["cost"]
    for row in top_users:
        row["spent"] = float(row["spent"])

    return {
        "period_days": period_days,
        "purchases": count,
        "buyers": summary["buyers"] or 0,
        "revenue": revenue,
        "cost": cost,
        "profit": revenue - cost,
        "avg_check": revenue / count if count else 0.0,
        "total_users": total_users,
        "new_users": new_users,
        "top_countries": top_countries,
        "top_users": top_users,
        "deposits": deposits,
    }


async def create_promocode(code: str, amount: float, max_uses: int) -> None:
    async with get_connection() as db:
        await db.execute(
            "INSERT INTO promocodes (code, amount, max_uses) VALUES (%s, %s, %s)",
            (code, amount, max_uses),
        )


async def get_promocode(code: str) -> dict | None:
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute("SELECT * FROM promocodes WHERE code = %s", (code,))
            row = await cur.fetchone()
            return dict(row) if row else None


async def get_all_promocodes() -> list[dict]:
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute("SELECT * FROM promocodes")
            return [dict(row) for row in await cur.fetchall()]


async def delete_promocode(code: str) -> None:
    async with get_connection() as db:
        await db.execute("DELETE FROM promocodes WHERE code = %s", (code,))


async def use_promocode(user_id: int, code: str) -> dict:
    async with get_connection() as db:
        row = await (await db.execute(
            "SELECT id, amount, uses, max_uses FROM promocodes "
            "WHERE code = %s FOR UPDATE",
            (code,),
        )).fetchone()
        if not row:
            return {"success": False, "msg": "❌ Promokod topilmadi."}

        pid, amount, uses, max_uses = row
        if uses >= max_uses:
            return {
                "success": False,
                "msg": "❌ Promokod allaqachon ishlatib bo'lingan.",
            }

        existing_use = await (await db.execute(
            "SELECT 1 FROM promocode_uses WHERE user_id = %s AND promocode_id = %s",
            (user_id, pid),
        )).fetchone()
        if existing_use:
            return {
                "success": False,
                "msg": "❌ Siz bu promokodni oldin ishlatgansiz.",
            }

        await db.execute(
            "INSERT INTO promocode_uses (user_id, promocode_id) VALUES (%s, %s)",
            (user_id, pid),
        )
        await db.execute("UPDATE promocodes SET uses = uses + 1 WHERE id = %s", (pid,))
        await db.execute(
            "UPDATE users SET balance = balance + %s WHERE user_id = %s",
            (amount, user_id),
        )
        return {"success": True, "amount": amount}


async def export_backup() -> bytes:
    """Return a versioned JSON backup of all application data."""
    async with get_connection() as db:
        tables = {}
        for table in BACKUP_TABLES:
            async with db.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    f"SELECT * FROM {table} ORDER BY {_BACKUP_ORDER_BY[table]}"
                )
                tables[table] = [dict(row) for row in await cur.fetchall()]

    payload = {
        "format": "raqamchi-postgresql-backup",
        "version": 1,
        "tables": tables,
    }
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode(
        "utf-8"
    )


async def restore_backup(payload: Any) -> None:
    """Atomically replace application tables from a validated JSON backup."""
    if not isinstance(payload, dict) or payload.get("format") != "raqamchi-postgresql-backup":
        raise ValueError("Unsupported database backup format.")
    if type(payload.get("version")) is not int or payload["version"] != 1:
        raise ValueError("Unsupported database backup version.")
    tables = payload.get("tables")
    if not isinstance(tables, dict):
        raise ValueError("Backup is missing one or more database tables.")
    # Eski nusxalarda smm_orders jadvali bo'lmasligi mumkin — uni bo'sh ro'yxat
    # sifatida qabul qilamiz.
    if any(t not in tables for t in BACKUP_TABLES if t != "smm_orders"):
        raise ValueError("Backup is missing one or more database tables.")
    tables = {
        t: tables.get(t, []) if t == "smm_orders" else tables[t]
        for t in BACKUP_TABLES
    }
    if any(not isinstance(tables[table], list) for table in BACKUP_TABLES):
        raise ValueError("Backup table data must be a list.")

    async with get_connection() as db:
        for table in BACKUP_TABLES:
            async with db.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    f"SELECT column_name FROM information_schema.columns "
                    f"WHERE table_schema = current_schema() AND table_name = %s",
                    (table,),
                )
                allowed_columns = {row["column_name"] for row in await cur.fetchall()}
            if not allowed_columns:
                raise RuntimeError(f"Database table {table!r} does not exist.")

            for record in tables[table]:
                record_columns = set(record) if isinstance(record, dict) else set()
                valid_columns = record_columns == allowed_columns or (
                    table == "users"
                    and "referral_confirmed" in allowed_columns
                    and record_columns
                    == allowed_columns - {"referral_confirmed"}
                ) or (
                    table == "purchases"
                    and {"receipt_status", "receipt_deadline"}.issubset(
                        allowed_columns
                    )
                    and record_columns
                    == allowed_columns - {"receipt_status", "receipt_deadline"}
                ) or (
                    table == "smm_orders"
                    and "remains" in allowed_columns
                    and record_columns == allowed_columns - {"remains"}
                )
                if (
                    not isinstance(record, dict)
                    or not record
                    or not valid_columns
                ):
                    raise ValueError(f"Invalid record in backup table {table!r}.")

        for table in reversed(BACKUP_TABLES):
            await db.execute(f"DELETE FROM {table}")

        for table in BACKUP_TABLES:
            for record in tables[table]:
                columns = list(record)
                column_sql = ", ".join(columns)
                placeholders = ", ".join(["%s"] * len(columns))
                values = tuple(record[column] for column in columns)
                await db.execute(
                    f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})",
                    values,
                )

        for table in _SEQUENCE_TABLES:
            await db.execute(
                f"""SELECT setval(
                    pg_get_serial_sequence('{table}', 'id'),
                    COALESCE(MAX(id), 1),
                    MAX(id) IS NOT NULL
                ) FROM {table}"""
            )


async def restore_sqlite_backup(data: bytes) -> None:
    """Atomically replace application tables from a SQLite database file."""
    if not data:
        raise ValueError("SQLite backup is empty.")

    sqlite_db = sqlite3.connect(":memory:")
    try:
        try:
            sqlite_db.deserialize(data)
        except sqlite3.Error as error:
            raise ValueError("Invalid SQLite backup file.") from error

        sqlite_tables = {
            row[0]
            for row in sqlite_db.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        backup_data: dict[str, tuple[list[str], list[tuple[Any, ...]]]] = {}
        required_columns = {
            "users": {"user_id"},
            "purchases": {"id"},
            "deposits": {"id"},
            "channels": {"id"},
            "promocodes": {"id"},
            "promocode_uses": {"user_id", "promocode_id"},
            "join_requests": {"user_id", "chat_id"},
            "smm_orders": {"id"},
            "settings": {"key"},
        }

        for table in BACKUP_TABLES:
            if table not in sqlite_tables:
                if table == "smm_orders":
                    backup_data[table] = ([], [])
                    continue
                raise ValueError(f"SQLite backup is missing table {table!r}.")

            columns = [
                row[1] for row in sqlite_db.execute(f"PRAGMA table_info({table})")
            ]
            if not required_columns[table].issubset(columns):
                raise ValueError(f"SQLite table {table!r} has an unsupported schema.")
            rows = sqlite_db.execute(f"SELECT * FROM {table}").fetchall()
            backup_data[table] = (columns, rows)
    finally:
        sqlite_db.close()

    async with get_connection() as db:
        for table, (columns, _) in backup_data.items():
            async with db.cursor(row_factory=dict_row) as cur:
                await cur.execute(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_schema = current_schema() AND table_name = %s",
                    (table,),
                )
                allowed_columns = {row["column_name"] for row in await cur.fetchall()}
            if not allowed_columns or not set(columns).issubset(allowed_columns):
                raise ValueError(f"SQLite table {table!r} has unsupported columns.")

        for table in reversed(BACKUP_TABLES):
            await db.execute(f"DELETE FROM {table}")

        for table in BACKUP_TABLES:
            columns, rows = backup_data[table]
            if not rows:
                continue
            column_sql = ", ".join(columns)
            placeholders = ", ".join(["%s"] * len(columns))
            query = f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})"
            async with db.cursor() as cur:
                await cur.executemany(query, rows)

        for table in _SEQUENCE_TABLES:
            await db.execute(
                f"""SELECT setval(
                    pg_get_serial_sequence('{table}', 'id'),
                    COALESCE(MAX(id), 1),
                    MAX(id) IS NOT NULL
                ) FROM {table}"""
            )


# ─── SMM (Nakrutka) funksiyalari ──────────────────────────────

async def get_smm_orders_page(
    limit: int = 10, offset: int = 0, user_id: int | None = None
) -> list[dict]:
    """SMM buyurtmalar tarixini olish (oxirgisi birinchi)."""
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            if user_id is None:
                await cur.execute(
                    "SELECT * FROM smm_orders ORDER BY id DESC LIMIT %s OFFSET %s",
                    (limit, offset),
                )
            else:
                await cur.execute(
                    "SELECT * FROM smm_orders WHERE user_id = %s "
                    "ORDER BY id DESC LIMIT %s OFFSET %s",
                    (user_id, limit, offset),
                )
            return [dict(r) for r in await cur.fetchall()]


async def get_smm_order_by_smm_id(smm_order_id: str) -> dict | None:
    """SMM API order id bo'yicha buyurtmani topish."""
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                "SELECT * FROM smm_orders WHERE smm_order_id = %s", (str(smm_order_id),)
            )
            row = await cur.fetchone()
            return dict(row) if row else None


async def get_smm_order(order_id: int) -> dict | None:
    """Lokal id bo'yicha bitta SMM buyurtmani topish."""
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                "SELECT * FROM smm_orders WHERE id = %s", (int(order_id),)
            )
            row = await cur.fetchone()
            return dict(row) if row else None


async def count_user_purchases(user_id: int) -> int:
    """Foydalanuvchi sotib olgan (completed) raqamlar soni."""
    async with get_connection() as db:
        row = await (await db.execute(
            "SELECT COUNT(*) FROM purchases WHERE user_id = %s AND status = 'completed'",
            (user_id,),
        )).fetchone()
        return int(row[0]) if row else 0


async def count_smm_orders(user_id: int | None = None) -> int:
    """SMM buyurtmalar soni (ixtiyoriy user bo'yicha)."""
    async with get_connection() as db:
        if user_id is None:
            row = await (await db.execute(
                "SELECT COUNT(*) FROM smm_orders"
            )).fetchone()
        else:
            row = await (await db.execute(
                "SELECT COUNT(*) FROM smm_orders WHERE user_id = %s", (user_id,)
            )).fetchone()
        return int(row[0]) if row else 0


async def create_smm_order(
    user_id: int,
    service_id: int,
    service_name: str,
    platform: str,
    link: str,
    quantity: int,
    api_cost: float,
    sale_price: float,
    smm_order_id: str,
    status: str = "pending",
) -> int:
    """Yangi SMM buyurtma yozuvi. Yangi yozuvning id sini qaytaradi."""
    async with get_connection() as db:
        async with db.cursor() as cur:
            await cur.execute(
                """INSERT INTO smm_orders
                   (user_id, service_id, service_name, platform, link,
                    quantity, api_cost, sale_price, smm_order_id, status)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                   RETURNING id""",
                (
                    user_id, service_id, service_name, platform, link,
                    quantity, api_cost, sale_price, str(smm_order_id), status,
                ),
            )
            row = await cur.fetchone()
            return row[0]


async def update_smm_order_status(
    smm_order_id: str, status: str, remains: int | None = None
) -> None:
    """SMM buyurtma holatini yangilash."""
    async with get_connection() as db:
        if remains is None:
            await db.execute(
                "UPDATE smm_orders SET status = %s, "
                "status_checked_at = %s WHERE smm_order_id = %s",
                (
                    status,
                    datetime.now(timezone.utc).strftime(_DATE_FORMAT),
                    str(smm_order_id),
                ),
            )
        else:
            await db.execute(
                "UPDATE smm_orders SET status = %s, remains = %s, "
                "status_checked_at = %s WHERE smm_order_id = %s",
                (
                    status, int(remains),
                    datetime.now(timezone.utc).strftime(_DATE_FORMAT),
                    str(smm_order_id),
                ),
            )


async def get_smm_stats(period_days: int | None = None) -> dict:
    """SMM nakrutka statistikasi: buyurtmalar, tushum, tan narx, foyda."""
    cutoff = period_cutoff(period_days)
    extra = "" if cutoff is None else "WHERE created_at >= %s"
    params: tuple = () if cutoff is None else (cutoff,)

    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                f"""SELECT COUNT(*) AS count,
                           COUNT(DISTINCT user_id) AS buyers,
                           COALESCE(SUM(sale_price), 0) AS revenue,
                           COALESCE(SUM(api_cost), 0) AS cost
                    FROM smm_orders {extra}""",
                params,
            )
            summary = dict(await cur.fetchone())

            await cur.execute(
                f"""SELECT platform, COUNT(*) AS count,
                           COALESCE(SUM(sale_price), 0) AS revenue,
                           COALESCE(SUM(api_cost), 0) AS cost
                    FROM smm_orders {extra}
                    GROUP BY platform ORDER BY count DESC LIMIT 10""",
                params,
            )
            by_platform = [dict(r) for r in await cur.fetchall()]

            await cur.execute(
                f"""SELECT service_name, COUNT(*) AS count,
                           COALESCE(SUM(sale_price), 0) AS revenue
                    FROM smm_orders {extra}
                    GROUP BY service_name ORDER BY count DESC LIMIT 5""",
                params,
            )
            top_services = [dict(r) for r in await cur.fetchall()]

            await cur.execute(
                f"""SELECT status, COUNT(*) AS count FROM smm_orders {extra}
                    GROUP BY status""",
                params,
            )
            statuses = {
                r["status"] or "pending": r["count"] for r in await cur.fetchall()
            }

    count = summary["count"] or 0
    revenue = float(summary["revenue"] or 0)
    cost = float(summary["cost"] or 0)
    for row in by_platform:
        row["revenue"] = float(row["revenue"])
        row["cost"] = float(row["cost"])
        row["profit"] = row["revenue"] - row["cost"]
    for row in top_services:
        row["revenue"] = float(row["revenue"])

    return {
        "orders": count,
        "buyers": summary["buyers"] or 0,
        "revenue": revenue,
        "cost": cost,
        "profit": revenue - cost,
        "avg_check": revenue / count if count else 0.0,
        "by_platform": by_platform,
        "top_services": top_services,
        "statuses": statuses,
    }


# ─── SMM Narxlar (xizmat bo'yicha admin narxi) ────────────────
# Kalit: smm_service_price_{service_id}, qiymat: so'm (1 ta uchun)

async def get_smm_service_price(service_id: int) -> float | None:
    """Xizmat uchun saqlangan admin narxini olish (so'm/1 ta)."""
    val = await get_setting(f"smm_service_price_{service_id}")
    if val is not None:
        try:
            return float(val)
        except (TypeError, ValueError):
            return None
    return None


async def set_smm_service_price(service_id: int, price: float) -> None:
    """Xizmat uchun admin narxini saqlash."""
    await set_setting(f"smm_service_price_{service_id}", str(price))


async def del_smm_service_price(service_id: int) -> None:
    """Xizmat narxini o'chirish (asl narxga qaytish)."""
    await del_setting(f"smm_service_price_{service_id}")


async def get_all_smm_service_prices() -> dict[int, float]:
    """Barcha saqlangan xizmat narxlarini olish."""
    settings = await get_settings()
    result = {}
    prefix = "smm_service_price_"
    for key, val in settings.items():
        if key.startswith(prefix):
            try:
                result[int(key[len(prefix):])] = float(val)
            except (ValueError, TypeError):
                continue
    return result


async def set_smm_service_meta(service_id: int, platform: str, name: str) -> None:
    """Narx belgilangan xizmat nomi va platformasini saqlash (admin ro'yxati uchun)."""
    await set_setting(
        f"smm_service_info_{int(service_id)}",
        json.dumps({"platform": platform, "name": name}, ensure_ascii=False),
    )


async def del_smm_service_meta(service_id: int) -> None:
    await del_setting(f"smm_service_info_{int(service_id)}")


async def get_all_smm_service_meta() -> dict[int, dict]:
    """Narx belgilangan xizmatlarning meta ma'lumotlari (platform, nom)."""
    settings = await get_settings()
    result: dict[int, dict] = {}
    prefix = "smm_service_info_"
    for key, val in settings.items():
        if key.startswith(prefix):
            try:
                sid = int(key[len(prefix):])
                data = json.loads(val) if val else {}
            except (ValueError, TypeError):
                continue
            result[sid] = {
                "platform": data.get("platform", ""),
                "name": data.get("name", ""),
            }
    return result


# ─── SMM ustama (markup) va asl narxlar tarixi ────────────────

SMM_DEFAULT_MARKUP = 30.0


async def get_smm_markup() -> float:
    """Standart ustama foizi (asl narxga qo'shiladi). Default 30%."""
    val = await get_setting("smm_markup_percent")
    if val is not None:
        try:
            return float(val)
        except (TypeError, ValueError):
            pass
    return SMM_DEFAULT_MARKUP


async def set_smm_markup(percent: float) -> None:
    await set_setting("smm_markup_percent", str(percent))


async def get_smm_original_prices() -> dict[int, float]:
    """Saqlangan asl (API) narxlar: service_id -> so'm/1 ta."""
    settings = await get_settings()
    result: dict[int, float] = {}
    prefix = "smm_service_orig_"
    for key, val in settings.items():
        if key.startswith(prefix):
            try:
                result[int(key[len(prefix):])] = float(val)
            except (ValueError, TypeError):
                continue
    return result


async def set_smm_original_price(service_id: int, price: float) -> None:
    await set_setting(f"smm_service_orig_{int(service_id)}", str(price))


async def sync_smm_original_prices(prices: dict[int, float]) -> list[dict]:
    """Asl narxlarni yangilaydi va o'zgarganlar ro'yxatini qaytaradi.

    Har bir element: {"service_id", "old", "new"} (old=None bo'lsa yangi xizmat).
    """
    current = await get_smm_original_prices()
    changes: list[dict] = []
    for service_id, new_price in prices.items():
        old_price = current.get(service_id)
        if old_price is None:
            changes.append({"service_id": service_id, "old": None, "new": new_price})
        elif abs(old_price - new_price) > 1e-6:
            changes.append({"service_id": service_id, "old": old_price, "new": new_price})
    if not prices:
        return changes

    async with get_connection() as db:
        async with db.cursor() as cur:
            for service_id, new_price in prices.items():
                await cur.execute(
                    """INSERT INTO settings (key, value) VALUES (%s, %s)
                       ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value""",
                    (f"smm_service_orig_{int(service_id)}", str(new_price)),
                )
    return changes


# ─── SMM sotuvdan o'chirilgan xizmatlar ───────────────────────

async def get_disabled_smm_services() -> set[int]:
    """Sotuvdan o'chirilgan xizmatlar id lar to'plami."""
    val = await get_setting("smm_disabled_services")
    if not val:
        return set()
    try:
        return {int(x) for x in val.split(",") if x.strip()}
    except (ValueError, TypeError):
        return set()


async def add_disabled_smm_service(service_id: int) -> None:
    disabled = await get_disabled_smm_services()
    disabled.add(int(service_id))
    await set_setting("smm_disabled_services", ",".join(str(x) for x in sorted(disabled)))


async def remove_disabled_smm_service(service_id: int) -> None:
    disabled = await get_disabled_smm_services()
    disabled.discard(int(service_id))
    await set_setting("smm_disabled_services", ",".join(str(x) for x in sorted(disabled)))


# ─── SMM yakunlanish xabari ──────────────────────────────────

async def get_unnotified_smm_orders(limit: int = 50) -> list[dict]:
    """Yakunlangan, lekin userga xabar hali yuborilmagan buyurtmalar."""
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                """SELECT * FROM smm_orders
                   WHERE completion_notified = FALSE
                     AND LOWER(COALESCE(status, 'pending')) IN ('completed', 'partial', 'canceled')
                   ORDER BY id
                   LIMIT %s""",
                (limit,),
            )
            return [dict(r) for r in await cur.fetchall()]


async def get_pending_smm_orders(limit: int = 50) -> list[dict]:
    """Hali yakunlanmagan (pending) buyurtmalar — holatini tekshirish uchun."""
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                """SELECT * FROM smm_orders
                   WHERE LOWER(COALESCE(status, 'pending')) = 'pending'
                   ORDER BY id
                   LIMIT %s""",
                (limit,),
            )
            return [dict(r) for r in await cur.fetchall()]


async def mark_smm_order_notified(order_id: int) -> None:
    """Yakunlanish xabari yuborilganini belgilash (takroriy xabar ketmasin)."""
    async with get_connection() as db:
        await db.execute(
            "UPDATE smm_orders SET completion_notified = TRUE WHERE id = %s",
            (int(order_id),),
        )


async def get_stale_pending_smm_orders(hours: int = 24, limit: int = 20) -> list[dict]:
    """24 soatdan ko'p vaqt davomida pending bo'lib turgan buyurtmalar."""
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                """SELECT * FROM smm_orders
                   WHERE LOWER(COALESCE(status, 'pending')) = 'pending'
                     AND stale_alerted = FALSE
                     AND created_at < %s
                   ORDER BY id
                   LIMIT %s""",
                (
                    (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime(
                        _DATE_FORMAT
                    ),
                    limit,
                ),
            )
            return [dict(r) for r in await cur.fetchall()]


async def mark_smm_order_stale_alerted(order_id: int) -> None:
    """24 soatlik admin ogohlantirishi yuborilganini belgilash."""
    async with get_connection() as db:
        await db.execute(
            "UPDATE smm_orders SET stale_alerted = TRUE WHERE id = %s",
            (int(order_id),),
        )


# ─── Support (user ↔ admin yozishma) ─────────────────────────

async def add_support_message(user_id: int, sender: str, text: str) -> int:
    """Yozishmaga xabar qo'shish (sender: 'user' | 'admin')."""
    async with get_connection() as db:
        row = await (await db.execute(
            "INSERT INTO support_messages (user_id, sender, text) "
            "VALUES (%s, %s, %s) RETURNING id",
            (int(user_id), sender, text),
        )).fetchone()
        return row[0]


async def get_support_messages(user_id: int, limit: int = 50) -> list[dict]:
    """Foydalanuvchining yozishma tarixi (eskisidan yangisiga)."""
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                """SELECT * FROM (
                       SELECT * FROM support_messages
                       WHERE user_id = %s
                       ORDER BY id DESC
                       LIMIT %s
                   ) sub ORDER BY id ASC""",
                (int(user_id), limit),
            )
            return [dict(r) for r in await cur.fetchall()]


async def count_unread_support() -> int:
    """Adminlar o'qimagan user xabarlari soni."""
    async with get_connection() as db:
        row = await (await db.execute(
            "SELECT COUNT(*) FROM support_messages "
            "WHERE sender = 'user' AND read_by_admin = FALSE"
        )).fetchone()
        return row[0] if row else 0


async def get_unread_support_messages(limit: int = 100) -> list[dict]:
    """Adminlar o'qimagan user xabarlari (yangisidan eskisiga)."""
    async with get_connection() as db:
        async with db.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                "SELECT * FROM support_messages "
                "WHERE sender = 'user' AND read_by_admin = FALSE "
                "ORDER BY id DESC LIMIT %s",
                (limit,),
            )
            return [dict(r) for r in await cur.fetchall()]


async def mark_support_read(user_id: int) -> None:
    """Foydalanuvchining user xabarlarini o'qilgan deb belgilash."""
    async with get_connection() as db:
        await db.execute(
            "UPDATE support_messages SET read_by_admin = TRUE "
            "WHERE user_id = %s AND sender = 'user' AND read_by_admin = FALSE",
            (int(user_id),),
        )

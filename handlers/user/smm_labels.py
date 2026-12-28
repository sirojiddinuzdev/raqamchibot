"""Nakrutka xizmat nomlarini inline tugmalar uchun qisqartirish.

Telefonda inline tugma matni uzun bo'lsa kesilib qoladi, shuning uchun
xizmat nomlari qisqartiriladi (Instagram -> INSTA, subscribers -> subs va h.k.)
va qavs ichidagi eng muhim ma'lumot (masalan "30 kun kafolat" -> "30kun")
qo'shib beriladi. Xizmat emojisi saqlanadi — qaysi turdagi xizmat ekani
tugmadan darhol ko'rinadi.
"""
import re

_ABBR = (
    (r"\btelegram\b", "TG"),
    (r"\binstagram\b", "INSTA"),
    (r"\bIG\b", "INSTA"),
    (r"\byoutube\b", "YT"),
    (r"\btiktok\b", "TT"),
    (r"\bfacebook\b", "FB"),
    (r"\bwhatsapp\b", "WA"),
    (r"\btwitter\b", "TW"),
    (r"\bspotify\b", "SP"),
    (r"\blinkedin\b", "LI"),
    (r"\bandroid\b", "AND"),
    (r"\bvkontakte\b", "VK"),
    (r"\bsubscribers\b", "subs"),
    (r"\bsubscriber\b", "subs"),
    (r"\bfollowers\b", "foll"),
    (r"\bfollower\b", "foll"),
    (r"\bcomments\b", "comm"),
    (r"\bcomment\b", "comm"),
    (r"\breactions\b", "react"),
    (r"\breaction\b", "react"),
    (r"\bobunachilar\b", "obunachi"),
)

# Qisqartmalar izohi. TG va INSTA hammaga tanish — izohga kirmaydi.
ABBR_LEGEND = {
    "YT": "YouTube",
    "TT": "TikTok",
    "WA": "WhatsApp",
    "FB": "Facebook",
    "TW": "Twitter",
    "SP": "Spotify",
    "LI": "LinkedIn",
    "AND": "Android",
    "VK": "VKontakte",
    "subs": "obunachi",
    "foll": "kuzatuvchi",
    "comm": "komment",
    "react": "reaksiya",
}

_SEPARATOR = re.compile(r"[\[\(\|→—–]")  # asosiy ma'lumot shu yerdan boshlanadi
_BRACKETS = re.compile(r"[\[\(]([^\]\)]+)[\]\)]")

_EMOJI_RANGES = (
    (0x1F000, 0x1FAFF),
    (0x2600, 0x27BF),
    (0x2B00, 0x2BFF),
    (0x2190, 0x21FF),
)

_SYMBOL_SKIP_RANGES = (
    (0x2190, 0x21FF),   # strelkalar
    (0x2B00, 0x2BFF),   # turli belgilar
    (0xFE00, 0xFE0F),   # variation selector
)


def _is_emoji(ch: str) -> bool:
    code = ord(ch)
    # 0xFE0F — variation selector (⚠️ kabi emojilarning ajralmas qismi)
    return any(lo <= code <= hi for lo, hi in _EMOJI_RANGES) or code in (0x200D, 0xFE0F)


def _extract_emojis(text: str) -> str:
    """Nom BOSHIDAGI emojilarni oladi (oxiridagi ogohlantirish belgilari emas).

    Masalan "⚠️ TikTok Comments ... ⚠️" -> "⚠️",
    "❤️ Instagram Likes" -> "❤️".
    """
    head = (text or "").lstrip()
    emo = ""
    for ch in head:
        if _is_emoji(ch):
            emo += ch
        elif ch == " " and emo:
            continue
        else:
            break
    if emo and any(ord(c) > 0x2000 for c in emo):
        return emo
    return ""


def _strip_symbols(text: str) -> str:
    return "".join(
        ch
        for ch in text
        if not (
            _is_emoji(ch)
            or any(lo <= ord(ch) <= hi for lo, hi in _SYMBOL_SKIP_RANGES)
        )
    )


def _apply_abbr(text: str) -> str:
    for pattern, replacement in _ABBR:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return text


def _cut(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text[:limit]
    space = cut.rfind(" ")
    if space >= 6:
        cut = cut[:space]
    return cut.rstrip(" -–—|,.")


def _pick_suffix(brackets: list[str]) -> str:
    """Qavs ichidan eng qisqa/muhim qismni tanlaydi (masalan '30kun')."""
    for bracket in brackets:
        match = re.search(r"(\d+)\s*(kun|days?|d)\b", bracket, re.IGNORECASE)
        if match:
            unit = "kun" if match.group(2).lower() == "kun" else "d"
            return f"{match.group(1)}{unit}"
    if brackets:
        bracket = _strip_symbols(brackets[0])
        bracket = _apply_abbr(bracket)
        bracket = re.sub(r"\s+", " ", bracket).strip()
        if 1 <= len(bracket) <= 10:
            return bracket
    return ""


_REACTION_HINT = re.compile(r"\breactions?\b|реакци\w*|reaksiya\w*", re.IGNORECASE)

_SPEC_SEGMENT = re.compile(
    r"(\bMQ\b|\bMax\b|\bMin\b|\bDay\b|\bSpeed\b|\bHours?\b|\bInstant\b|\bRefill\b|"
    r"\bCancel\b|\bHQ\b|\bREAL\b|\bP/D\b|\d+\s*%|\d+\s*-\s*\d+|\bR\d{2}\b|\bStart\b|"
    r"\bEnable\b|\bProfiles\b|\bNo\b)",
    re.IGNORECASE,
)

_REACTION_WORDS = (
    (r"\blove\b", "❤️"),
    (r"\bangry\b", "😡"),
    (r"\bhaha\b|\blaugh\w*", "😂"),
    (r"\bwow\b", "😮"),
    (r"\bcare\b", "🥰"),
    (r"\bsad\b", "😢"),
    (r"\bdislike\b", "👎"),
    (r"\blike\b", "👍"),
    (r"\bfire\b", "🔥"),
    (r"\bcelebrate\b", "👏"),
    (r"\bsupport\b", "🫴"),
    (r"\bfunny\b", "😁"),
    (r"\binsightful\b", "💡"),
    (r"\bpositive\b", "👍"),
    (r"\bnegative\b", "👎"),
    (r"\b(?:tasodifiy|random)\b", "🎲"),
)

_BRACKET_RE = re.compile(r"[\[\(]([^\]\)]+)[\]\)]")
_MAX_REACTION_EMOJIS = 6


def is_reaction_service(name: str, category: str = "") -> bool:
    """Reaksiya (like/emoji reaksiya) xizmati ekanligini aniqlaydi."""
    return bool(
        _REACTION_HINT.search(name or "")
        or _REACTION_HINT.search(category or "")
    )


def _is_emoji_base(ch: str, next_ch: str = "") -> bool:
    code = ord(ch)
    if code in (0x200D, 0xFE0F, 0x20E3) or 0x1F3FB <= code <= 0x1F3FF:
        return False
    if ch in "#*0123456789":
        return next_ch in ("\uFE0F", "\u20E3")
    return any(lo <= code <= hi for lo, hi in _EMOJI_RANGES)


def _emoji_clusters(text: str) -> list[str]:
    """Emojilarni butun (ZWJ, ❤️‍🔥 kabi) holda ro'yxat qilib ajratadi."""
    clusters: list[str] = []
    cur = ""
    after_zwj = False
    chars = list(text or "")
    for i, ch in enumerate(chars):
        code = ord(ch)
        nxt = chars[i + 1] if i + 1 < len(chars) else ""
        if ch == "\u200d":
            if cur:
                cur += ch
                after_zwj = True
            continue
        if code in (0xFE0F, 0x20E3) or 0x1F3FB <= code <= 0x1F3FF:
            if cur:
                cur += ch
            continue
        if _is_emoji_base(ch, nxt):
            if cur and after_zwj:
                cur += ch
            else:
                if cur:
                    clusters.append(cur)
                cur = ch
            after_zwj = False
        else:
            if cur:
                clusters.append(cur)
                cur = ""
            after_zwj = False
    if cur:
        clusters.append(cur)
    return clusters


def _dedup_emojis(emojis: list[str], limit: int = _MAX_REACTION_EMOJIS) -> str:
    seen = set()
    result = []
    for e in emojis:
        if e and e not in seen:
            seen.add(e)
            result.append(e)
            if len(result) >= limit:
                break
    return "".join(result)


def extract_reaction_emojis(name: str, category: str = "", limit: int = 5) -> str:
    """Reaksiya xizmatidan reaksiya emojisi(larini) ajratib oladi.

    Masalan: 'Telegram reactions - [🔥]' -> '🔥',
    'Facebook - Post Reaction | Love | ...' -> '❤️'.
    """
    raw = name or ""

    bracket_emojis: list[str] = []
    for content in _BRACKET_RE.findall(raw):
        bracket_emojis.extend(_emoji_clusters(content))
    found = _dedup_emojis(bracket_emojis, limit=limit)
    if found:
        return found

    segments = [seg.strip() for seg in raw.split("|")]
    non_spec = [seg for seg in segments if seg and not _SPEC_SEGMENT.search(seg)]

    for seg in non_spec:
        emojis = _emoji_clusters(seg)
        if emojis:
            return _dedup_emojis(emojis, limit=limit)

    for seg in non_spec:
        for pattern, emoji in _REACTION_WORDS:
            if re.search(pattern, seg, re.IGNORECASE):
                return emoji

    fallback = _category_emoji(category)
    return fallback or "👍"


def display_service_name(name: str, category: str = "") -> str:
    """Foydalanuvchiga ko'rsatiladigan xizmat nomi (reaksiyalarda emoji + izoh)."""
    if is_reaction_service(name, category):
        emojis = extract_reaction_emojis(name, category, limit=5)
        return f"{emojis} reak bosish"
    return name or ""


def short_service_name(name: str, max_len: int = 24, category: str = "") -> str:
    """Xizmat nomini tugmaga sig'adigan qilib qisqartiradi (emoji saqlanadi).

    Nom boshida emoji bo'lmasa, kategoriyadan xizmat turi emojisi olinadi.
    Reaksiya xizmatlarida reaksiya emojisi yoniga 'reak bosish' izohi yoziladi.
    """
    if is_reaction_service(name, category):
        emojis = extract_reaction_emojis(name, category, limit=5)
        return f"{emojis} reak bosish"

    raw = (name or "").strip()
    emojis = _extract_emojis(raw) or _category_emoji(category)
    raw = re.sub(r"\s+[-–—]\s+", " ", raw)  # "Youtube - Subscribers" -> "Youtube Subscribers"
    match = _SEPARATOR.search(raw)
    core = raw[: match.start()] if match else raw
    brackets = _BRACKETS.findall(raw)

    core = _strip_symbols(core)
    core = _apply_abbr(core)
    core = re.sub(r"\s+", " ", core).strip(" -–—|,.")

    if not core:
        core = _strip_symbols(raw)[:max_len].strip()

    budget = max_len - len(emojis)
    suffix = _pick_suffix(brackets)
    if suffix:
        suffix_budget = budget - len(suffix) - 1
        if suffix_budget < 6:
            suffix = ""
        else:
            core = f"{_cut(core, suffix_budget)} {suffix}"
    if not suffix:
        core = _cut(core, budget)
    return f"{emojis}{core}" if core else (emojis or "Xizmat")


def legend_for_labels(labels: list[str]) -> str:
    """Platforma qisqartmalari izohi (masalan "TW-Twitter qisqartmasi").

    TG va INSTA hammaga tanish — lug'atda yo'q, izohga kirmaydi.
    """
    found: list[str] = []
    for label in labels:
        for token in re.findall(r"[A-Za-z]+", label or ""):
            if token in ABBR_LEGEND and token.isupper() and token not in found:
                found.append(token)
    if not found:
        return ""
    found.sort(key=lambda t: list(ABBR_LEGEND).index(t))
    return " · ".join(f"{key}-{ABBR_LEGEND[key]} qisqartmasi" for key in found)


def _category_emoji(category: str) -> str:
    """Kategoriya nomidan xizmat turi emojisini oladi.

    Ko'rinish: "📱Telegram 👤 TG Barqaror obunachilar [Kamayishsiz]" —
    platforma nomidan KEYINGI emoji xizmat turini bildiradi (👤, 👁, ❤️ ...).
    """
    if not category:
        return ""
    text = category.lstrip()
    seen_text = False
    emo = ""
    for ch in text:
        if _is_emoji(ch):
            emo += ch
        else:
            if emo:
                if seen_text and any(ord(c) > 0x2000 for c in emo):
                    return emo
                emo = ""
            if ch.isalnum():
                seen_text = True
    return ""

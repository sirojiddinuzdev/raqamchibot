"""SMM xizmatlari uchun ogohlantirish (hint) tanlash yordamchisi."""

import strings as s

# Kalitlar tartib bo'yicha tekshiriladi: birinchi mos kelgan hint olinadi.
_RULES = (
    ("views_prev", ("oldingi post", "previous post", "old post", "последн", "предыдущ")),
    ("views_future", ("kelajak", "future", "будущ", "следующ")),
    ("monetization", ("monetiz", "monetizatsiya", "монетиз")),
    ("bot_start", ("bot uchun start", "bot start", "botga start", "старт бот")),
    ("premium", ("premium", "премиум")),
    ("report", ("report", "shikoyat", "жалоб")),
    ("live", ("jonli efir", "live stream", "live", "прям")),
    ("poll", ("poll", "ovoz", "so'rovnoma", "опрос")),
    ("comments", ("comment", "komment", "izoh", "коммент")),
    ("subscribers", ("subscription", "obuna", "подпис")),
)


def pick_hint_key(service_name: str, service_type: str = "") -> str:
    """Xizmat nomi/turiga qarab ogohlantirish kalitini tanlaydi."""
    name = (service_name or "").lower()
    stype = (service_type or "").lower()

    if stype == "subscriptions":
        return "subscribers"

    for key, needles in _RULES:
        if any(n in name for n in needles):
            return key
    return "default"


def build_hint(service_name: str, service_type: str, lang: str) -> str:
    """Tanlangan ogohlantirish matnini qaytaradi (tarjimasi yo'q bo'lsa — o'zbekcha)."""
    key = pick_hint_key(service_name, service_type)
    mapping = s.NAKRUTKA_HINTS.get(key) or s.NAKRUTKA_HINTS["default"]
    return mapping.get(lang, mapping["uz"])

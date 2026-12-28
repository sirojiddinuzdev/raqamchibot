"""
SMM API - Nakrutka xizmatlari bilan ishlash moduli

Bu modul smmsb.uz API orqali quyidagi platformalar uchun nakrutka xizmatlarini taqdim etadi:
- Telegram: Suniy a'zolar, ko'rishlar, reaksiyalar, kommentlar, guruh a'zolari taklifi
- Instagram: Followers, likes, ko'rishlar, kommentlar, story
- WhatsApp: Kanallarga obunachilar, post ko'rishlar
- TikTok, YouTube, Facebook, Twitter, Discord, VK, Veb-sayt va boshqalar

API URL: https://smmsb.uz/Topseen_app/api/v2
API kaliti .env fayliga SMM_API_KEY yuklanishi kerak.
"""

import requests
import os
import json
import re
from typing import Optional, List, Dict, Any, Union
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# ENUMLAR
# =============================================================================

class Platform(Enum):
    """Qo'llab-quvvatlanadigan platformalar"""
    TELEGRAM = "Telegram"
    INSTAGRAM = "Instagram"
    WHATSAPP = "WhatsApp"
    FACEBOOK = "Facebook"
    TIKTOK = "TikTok"
    YOUTUBE = "YouTube"
    OTHER = "Other"


class OrderType(Enum):
    """Buyurtma turlari"""
    DEFAULT = "default"           # Oddiy (followers, likes, views)
    PACKAGE = "package"           # Paket buyurtma
    COMMENTS = "comments"         # Maxsus kommentlar
    POLL = "poll"                 # So'rovnoma ovozlari
    GROUP_MEMBERS = "group"       # Guruh a'zolari taklifi
    SUBSCRIPTIONS = "subscriptions"  # Avtomatik obuna xizmatlari


class ServiceCategory(Enum):
    """Xizmat kategoriyalari"""
    FOLLOWERS = "followers"
    LIKES = "likes"
    VIEWS = "views"
    COMMENTS = "comments"
    SUBSCRIBERS = "subscribers"
    MEMBERS = "members"
    POLL_VOTES = "poll_votes"
    SHARES = "shares"
    REACTIONS = "reactions"


# =============================================================================
# SERVICE DATACLASS
# =============================================================================

@dataclass
class Service:
    """Xizmat ma'lumotlari"""
    service_id: int
    name: str
    service_type: str
    category: str
    rate: float        # API narxi (so'm biriktirilib; base 1000 bo'lsa, 1 ta = rate/1000 $)
    min_quantity: int
    max_quantity: int
    has_refill: bool
    has_cancel: bool
    base: int = 1000   # rate shu miqdorga nisbatan (1000 -> 1 ta = rate/1000)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Service':
        def _float(value, default=0.0):
            try:
                return float(value)
            except (TypeError, ValueError):
                return default

        def _int(value, default=0):
            try:
                return int(float(value))
            except (TypeError, ValueError):
                return default

        return cls(
            service_id=_int(data.get('service', 0)),
            name=str(data.get('name', '') or ''),
            service_type=str(data.get('type', 'Default') or 'Default'),
            category=str(data.get('category', '') or ''),
            rate=_float(data.get('rate', 0)),
            min_quantity=_int(data.get('min', 0)),
            max_quantity=_int(data.get('max', 0)),
            has_refill=bool(data.get('refill', False)),
            has_cancel=bool(data.get('cancel', False)),
            base=_int(data.get('base', 1000), 1000) or 1000,
        )


# =============================================================================
# ORDER STATUS DATACLASS
# =============================================================================

@dataclass
class OrderStatus:
    """Buyurtma holati"""
    charge: float        # API summasi (so'm)
    start_count: int     # Boshlang'ich miqdor
    status: str
    remains: int         # Qolgan miqdor
    currency: str        # Valyuta (API uchun USD, bizga so'm ko'rsatiladi)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'OrderStatus':
        def _float(value):
            try:
                return float(value)
            except (TypeError, ValueError):
                return 0.0

        def _int(value):
            try:
                return int(float(value))
            except (TypeError, ValueError):
                return 0

        return cls(
            charge=_float(data.get('charge', 0)),
            start_count=_int(data.get('start_count', 0)),
            status=str(data.get('status', 'Unknown') or 'Unknown'),
            remains=_int(data.get('remains', 0)),
            currency=str(data.get('currency', 'USD') or 'USD'),
        )

    @property
    def is_completed(self) -> bool:
        return self.status.lower() == 'completed'

    @property
    def is_pending(self) -> bool:
        return self.status.lower() == 'pending'

    @property
    def is_partial(self) -> bool:
        return self.status.lower() == 'partial'

    @property
    def is_canceled(self) -> bool:
        return self.status.lower() == 'canceled'


# =============================================================================
# BALANCE DATACLASS
# =============================================================================

@dataclass
class Balance:
    """Balans ma'lumotlari"""
    balance: float         # API balansi (USD)
    currency: str          # API valyutasi (USD)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Balance':
        return cls(
            balance=float(data.get('balance', 0)),
            currency=data.get('currency', 'USD')
        )


# =============================================================================
# SMM API ASOSIY KLASS
# =============================================================================

class SMMServicesAPI:
    """
    SMM API bilan ishlash uchun asosiy klass

    Misol:
        api = SMMServicesAPI(api_key="sizning_api_kalitingiz")

        # Xizmatlarni olish
        services = api.get_services()

        # Buyurtma qo'shish
        order_id = api.create_order(service_id=1, link="https://...", quantity=100)

        # Buyurtma holatini tekshirish
        status = api.get_order_status(order_id=23501)

        # Balansni tekshirish
        balance = api.get_balance()
    """

    BASE_URL = "https://smmsb.uz/Topseen_app/api/v2"

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        """
        SMM API obyektini yaratish

        Args:
            api_key: API kaliti ( environment variable yoki berilishi mumkin)
            base_url: API asosiy URL (ixtiyoriy)
        """
        self.api_key = api_key or os.getenv('SMM_API_KEY')
        self.base_url = base_url or os.getenv('SMM_API_URL', self.BASE_URL)

        if not self.api_key:
            logger.warning("SMM API kaliti topilmadi! SMM_API_KEY environment variable ni sozlang.")

    def _make_request(self, action: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        API ga so'rov yuborish

        Args:
            action: API action (services, add, status, balance)
            data: Qo'shimcha parametrlar

        Returns:
            API javobi (dict)
        """
        if not self.api_key:
            raise ValueError("API kalit kerak! SMM_API_KEY ni sozlang.")

        payload = {'key': self.api_key, 'action': action}
        if data:
            payload.update(data)

        try:
            response = requests.post(self.base_url, data=payload, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"API so'rovi xatosi: {e}")
            raise

    # =========================================================================
    # XIZMATLAR BILAN ISHLASH
    # =========================================================================

    def get_services(self) -> List[Service]:
        """
        Barcha mavjud xizmatlar ro'yxatini olish

        Returns:
            Service obyektlari ro'yxati

        Misol:
            services = api.get_services()
            for service in services:
                if 'Instagram' in service.category:
                    print(f"{service.name}: {service.rate}$")
        """
        response = self._make_request('services')

        # API massiv qaytaradi
        if isinstance(response, list):
            return [Service.from_dict(item) for item in response]
        return []

    def get_services_by_platform(self, platform: Union[Platform, str]) -> List[Service]:
        """
        Platforma bo'yicha xizmatlarni filtrlash

        Args:
            platform: Platform nomi (Platform enum yoki string)

        Returns:
            Filtrlangan Service ro'yxati
        """
        services = self.get_services()
        platform_name = platform.value if isinstance(platform, Platform) else platform

        # Platforma identifikatori: kategoriya matnida boshidagi harf yuli
        # Masalan: "✈️Telegram 👤 TG Barqaror obunachilar" -> "Telegram"
        # "📱Instagram" -> "Instagram", "💬WhatsApp" -> "WhatsApp"
        platform_token = platform_name.split()[0] if platform_name else ""

        return [s for s in services if platform_token in s.category]

    def get_services_by_category(self, category: Union[ServiceCategory, str]) -> List[Service]:
        """
        Kategoriya bo'yicha xizmatlarni filtrlash

        Args:
            category: Kategoriya nomi

        Returns:
            Filtrlangan Service ro'yxati
        """
        services = self.get_services()
        category_name = category.value if isinstance(category, ServiceCategory) else category

        return [s for s in services if category_name.lower() in s.name.lower()]

    def get_service_by_id(self, service_id: int) -> Optional[Service]:
        """
        Xizmatni ID bo'yicha olish

        Args:
            service_id: Xizmat ID raqami

        Returns:
            Service obyekti yoki None
        """
        services = self.get_services()
        for service in services:
            if service.service_id == service_id:
                return service
        return None

    # =========================================================================
    # BUYURTMA BILAN ISHLASH
    # =========================================================================

    def create_order(
        self,
        service_id: int,
        link: str,
        quantity: Optional[int] = None,
        order_type: OrderType = OrderType.DEFAULT,
        **kwargs
    ) -> int:
        """
        Yangi buyurtma qo'shish

        Args:
            service_id: Xizmat ID raqami
            link: Sahifa havolasi
            quantity: Kerakli miqdor (oddiy buyurtmalar uchun)
            order_type: Buyurtma turi
            **kwargs: Qo'shimcha parametrlar
                - comments: Kommentlar ro'yxati (komment buyurtmasi uchun)
                - answer_number: So'rovnoma javob raqami (so'rovnoma uchun)
                - groups: Guruhlar ro'yxati (guruh a'zolari uchun)

        Returns:
            Buyurtma ID raqami

        Misollar:
            # Oddiy buyurtma
            order_id = api.create_order(service_id=1, link="https://t.me/...", quantity=100)

            # Komment buyurtmasi
            order_id = api.create_order(
                service_id=5,
                link="https://t.me/...",
                order_type=OrderType.COMMENTS,
                comments=["Salom", "Yaxshi post!", "Davom eting"]
            )

            # So'rovnoma ovozlari buyurtmasi
            order_id = api.create_order(
                service_id=10,
                link="https://t.me/...",
                quantity=50,
                order_type=OrderType.POLL,
                answer_number=2
            )
        """
        data = {
            'service': service_id,
            'link': link
        }

        if order_type == OrderType.PACKAGE:
            # Paket buyurtma - faqat link va service
            pass

        elif order_type == OrderType.COMMENTS:
            comments = kwargs.get('comments', [])
            if comments:
                data['comments'] = comments

        elif order_type == OrderType.POLL:
            data['quantity'] = quantity or 0
            data['answer_number'] = kwargs.get('answer_number', 1)

        elif order_type == OrderType.GROUP_MEMBERS:
            data['quantity'] = quantity or 0
            groups = kwargs.get('groups', [])
            if groups:
                data['groups'] = groups

        elif quantity:
            # DEFAULT, SUBSCRIPTIONS va boshqa miqdorli turlar uchun
            data['quantity'] = quantity

        response = self._make_request('add', data)

        if 'order' in response:
            return int(response['order'])
        else:
            raise ValueError(f"Buyurtma yaratishda xatolik: {response}")

    def create_followers_order(self, service_id: int, link: str, quantity: int) -> int:
        """Obunachilar buyurtmasi (oddiy qisqartma)"""
        return self.create_order(service_id, link, quantity, OrderType.DEFAULT)

    def create_views_order(self, service_id: int, link: str, quantity: int) -> int:
        """Ko'rishlar buyurtmasi (oddiy qisqartma)"""
        return self.create_order(service_id, link, quantity, OrderType.DEFAULT)

    def create_likes_order(self, service_id: int, link: str, quantity: int) -> int:
        """Likelar buyurtmasi (oddiy qisqartma)"""
        return self.create_order(service_id, link, quantity, OrderType.DEFAULT)

    def create_comments_order(self, service_id: int, link: str, comments: List[str]) -> int:
        """Komment buyurtmasi"""
        return self.create_order(
            service_id, link, order_type=OrderType.COMMENTS, comments=comments
        )

    def create_poll_order(
        self, service_id: int, link: str, quantity: int, answer_number: int
    ) -> int:
        """So'rovnoma ovoz buyurtmasi"""
        return self.create_order(
            service_id, link, quantity, OrderType.POLL, answer_number=answer_number
        )

    def create_group_members_order(
        self, service_id: int, link: str, quantity: int, groups: List[str]
    ) -> int:
        """Guruh a'zolari taklif buyurtmasi"""
        return self.create_order(
            service_id, link, quantity, OrderType.GROUP_MEMBERS, groups=groups
        )

    def get_order_status(self, order_id: int) -> OrderStatus:
        """
        Buyurtma holatini tekshirish

        Args:
            order_id: Buyurtma ID raqami

        Returns:
            OrderStatus obyekti

        Misol:
            status = api.get_order_status(order_id=23501)
            print(f"Holat: {status.status}")
            print(f"Qoldi: {status.remains}")
        """
        response = self._make_request('status', {'order': order_id})
        return OrderStatus.from_dict(response)

    def get_balance(self) -> Balance:
        """
        Balansni tekshirish

        Returns:
            Balance obyekti

        Misol:
            balance = api.get_balance()
            print(f"Balans: {balance.balance} {balance.currency}")
        """
        response = self._make_request('balance')
        return Balance.from_dict(response)

    # =========================================================================
    # YORDAMCHI USULLAR
    # =========================================================================

    def calculate_cost(self, service_id: int, quantity: int) -> float:
        """
        Buyurtma narxini hisoblash

        Args:
            service_id: Xizmat ID
            quantity: Miqdor

        Returns:
            Umumiy narx (so'm)
        """
        service = self.get_service_by_id(service_id)
        if service:
            # Oddiy xizmatlarda rate — 1000 ta uchun jami narx (base = 1000),
            # paketlarda esa rate — paketning to'liq narxi.
            return service.rate * quantity / (service.base or 1000) if service.service_type.lower() != "package" else service.rate * quantity
        return 0.0

    def get_available_quantity(self, service_id: int) -> tuple:
        """
        Xizmat uchun min/max miqdorni olish

        Args:
            service_id: Xizmat ID

        Returns:
            (min, max) tuple
        """
        service = self.get_service_by_id(service_id)
        if service:
            return (service.min_quantity, service.max_quantity)
        return (0, 0)

    def validate_order(self, service_id: int, quantity: int) -> tuple:
        """
        Buyurtma parametrlarini tekshirish

        Args:
            service_id: Xizmat ID
            quantity: Miqdor

        Returns:
            (valid: bool, message: str)
        """
        service = self.get_service_by_id(service_id)
        if not service:
            return (False, "Xizmat topilmadi")

        if quantity < service.min_quantity:
            return (False, f"Minimal miqdor: {service.min_quantity}")

        if quantity > service.max_quantity:
            return (False, f"Maksimal miqdor: {service.max_quantity}")

        return (True, "OK")


# =============================================================================
# TEZKOR FUNKTSIYALAR
# =============================================================================

# Global API obyekt (singleton)
_api_instance: Optional[SMMServicesAPI] = None


def get_api() -> SMMServicesAPI:
    """Global API obyektini olish"""
    global _api_instance
    if _api_instance is None:
        _api_instance = SMMServicesAPI()
    return _api_instance


def init_api(api_key: str, base_url: Optional[str] = None) -> SMMServicesAPI:
    """API ni ishga tushirish"""
    global _api_instance
    _api_instance = SMMServicesAPI(api_key=api_key, base_url=base_url)
    return _api_instance


# Tezkor funktsiyalar
def get_services() -> List[Service]:
    return get_api().get_services()


def get_balance() -> Balance:
    return get_api().get_balance()


def create_order(service_id: int, link: str, quantity: Optional[int] = None, **kwargs) -> int:
    return get_api().create_order(service_id, link, quantity, **kwargs)


def get_order_status(order_id: int) -> OrderStatus:
    return get_api().get_order_status(order_id)


# =============================================================================
# PLATFORMANI TANLASH YORDAMCHILARI
# =============================================================================

def get_platform_from_category(category: str) -> str:
    """
    Kategoriya matndan platforma ismini ajratib olish

    Masalan:
    - "✈️Telegram 👤 TG Barqaror obunachilar" -> "Telegram"
    - "📱Instagram 👥 Instagram obunachi" -> "Instagram"
    - "💬WhatsApp WhatsApp Server xizmatlar" -> "WhatsApp"

    Args:
        category: Kategoriya matni

    Returns:
        Platforma nomi (Telegram, Instagram, WhatsApp, vb.)
    """
    # Kategoriya boshidagi emoji'larni olib tashlab, birinchi tabiiy so'zni olamiz
    # Format: [emoji]Platform_name ...
    cleaned = re.sub(r"^[^\w]+", "", category or "")
    match = re.match(r"^([A-Za-z][\w-]*)", cleaned)
    if match:
        return match.group(1)
    # Oddiy aniqlash usuli
    for plat in Platform:
        if plat.value in category:
            return plat.value
    return ""


def filter_services_by_platform(
    services: List[Service], platform_key: str
) -> List[Service]:
    """Platforma kaliti ('telegram', 'youtube' ...) bo'yicha xizmatlarni ajratadi.

    Xizmatlar API dan bir marta olinib, har bir so'rovda shu funksiya orqali
    filtrlanadi.
    """
    from strings import SMM_PLATFORM_TOKENS

    token = SMM_PLATFORM_TOKENS.get(platform_key)
    if not token:
        return []
    token_l = token.lower()
    return [s for s in services if token_l in (s.category or "").lower()]


# ─── Xizmatlar kesh ──────────────────────────────────────────
# API 'services' so'rovi ~6 soniya davom etadi, shuning uchun xizmatlar
# ro'yxatini qisqa muddatga keshlaymiz.
_services_cache: dict[str, Any] = {"data": None, "ts": 0.0}
_SERVICES_CACHE_TTL = 600.0  # 10 daqiqa


def get_services_cached(ttl: float = _SERVICES_CACHE_TTL) -> List[Service]:
    """Xizmatlar ro'yxatini keshdan (yoki API dan) qaytaradi."""
    import time

    now = time.time()
    if _services_cache["data"] is None or now - _services_cache["ts"] > ttl:
        _services_cache["data"] = get_api().get_services()
        _services_cache["ts"] = now
    return _services_cache["data"]


def invalidate_services_cache() -> None:
    _services_cache["data"] = None
    _services_cache["ts"] = 0.0


def get_service_unit_price(service: Service) -> float:
    """Xizmatning API bo'yicha 1 birlik narxi (so'm).

    Oddiy xizmatlarda rate — base (odatda 1000) ta uchun jami narx:
    1 ta = rate / base. Paket xizmatlarida esa rate — paketning to'liq
    narxi (min=max=1).
    """
    if (service.service_type or "").lower() == "package":
        return round(service.rate, 4)
    base = service.base or 1000
    return round(service.rate / base, 4)


def get_platform_keyboard(lang: str = "uz"):
    """Platforma tanlash inline klaviaturasi (helpers.py dagi haqiqiy platforma ro'yxati)"""
    from helpers import smm_main_keyboard
    return smm_main_keyboard(lang)


# =============================================================================
# TELEGRAM XIZMATLARI UCHUN YORDAMCHI KLASS
# =============================================================================

class TelegramSMM:
    """Telegram uchun SMM xizmatlari"""

    def __init__(self, api: Optional[SMMServicesAPI] = None):
        self.api = api or get_api()

    def get_services(self) -> List[Service]:
        return self.api.get_services_by_platform(Platform.TELEGRAM)

    def add_members(
        self, service_id: int, channel_link: str, quantity: int
    ) -> int:
        """Guruh/kanalga a'zolar qo'shish"""
        return self.api.create_order(service_id, channel_link, quantity)

    def add_views(
        self, service_id: int, post_link: str, quantity: int
    ) -> int:
        """Post ko'rishlarini oshirish"""
        return self.api.create_order(service_id, post_link, quantity)

    def add_reactions(
        self, service_id: int, post_link: str, quantity: int
    ) -> int:
        """Reaksiyalarni oshirish"""
        return self.api.create_order(service_id, post_link, quantity)

    def add_comments(
        self, service_id: int, post_link: str, comments: List[str]
    ) -> int:
        """Kommentlar qo'shish"""
        return self.api.create_comments_order(service_id, post_link, comments)

    def invite_members(
        self, service_id: int, target_link: str, quantity: int, groups: List[str]
    ) -> int:
        """Guruhlardan a'zolar taklif qilish"""
        return self.api.create_group_members_order(service_id, target_link, quantity, groups)


# =============================================================================
# INSTAGRAM XIZMATLARI UCHUN YORDAMCHI KLASS
# =============================================================================

class InstagramSMM:
    """Instagram uchun SMM xizmatlari"""

    def __init__(self, api: Optional[SMMServicesAPI] = None):
        self.api = api or get_api()

    def get_services(self) -> List[Service]:
        return self.api.get_services_by_platform(Platform.INSTAGRAM)

    def add_followers(self, service_id: int, profile_link: str, quantity: int) -> int:
        """Followers oshirish"""
        return self.api.create_order(service_id, profile_link, quantity)

    def add_likes(self, service_id: int, post_link: str, quantity: int) -> int:
        """Likes oshirish"""
        return self.api.create_order(service_id, post_link, quantity)

    def add_views(self, service_id: int, video_link: str, quantity: int) -> int:
        """Video ko'rishlar oshirish"""
        return self.api.create_order(service_id, video_link, quantity)

    def add_comments(self, service_id: int, post_link: str, comments: List[str]) -> int:
        """Kommentlar qo'shish"""
        return self.api.create_comments_order(service_id, post_link, comments)


# =============================================================================
# WHATSAPP XIZMATLARI UCHUN YORDAMCHI KLASS
# =============================================================================

class WhatsAppSMM:
    """WhatsApp uchun SMM xizmatlari"""

    def __init__(self, api: Optional[SMMServicesAPI] = None):
        self.api = api or get_api()

    def get_services(self) -> List[Service]:
        return self.api.get_services_by_platform(Platform.WHATSAPP)

    def add_subscribers(self, service_id: int, channel_link: str, quantity: int) -> int:
        """Kanal obunachilarini oshirish"""
        return self.api.create_order(service_id, channel_link, quantity)

    def add_views(self, service_id: int, post_link: str, quantity: int) -> int:
        """Post ko'rishlarini oshirish"""
        return self.api.create_order(service_id, post_link, quantity)


# =============================================================================
# MISOI UCHUN KOD
# =============================================================================

if __name__ == "__main__":
    # API ni ishga tushirish
    api = SMMServicesAPI(api_key=os.getenv('SMM_API_KEY'))

    print("=== SMM API Test ===\n")

    # 1. Balansni tekshirish
    try:
        balance = api.get_balance()
        print(f"Balans: {balance.balance} {balance.currency}")
    except Exception as e:
        print(f"Balans xatosi: {e}")

    # 2. Xizmatlarni olish
    try:
        services = api.get_services()
        print(f"\nJami xizmatlar: {len(services)} ta")

        # Platformalar bo'yicha guruhlash
        platforms = {}
        for service in services:
            if service.category not in platforms:
                platforms[service.category] = []
            platforms[service.category].append(service)

        print("\nPlatformalar bo'yicha:")
        for platform, svcs in platforms.items():
            print(f"  {platform}: {len(svcs)} ta xizmat")
    except Exception as e:
        print(f"Xizmatlar xatosi: {e}")

    # 3. Telegram xizmatlarini alohida ko'rish
    try:
        telegram = TelegramSMM(api)
        tg_services = telegram.get_services()
        print(f"\nTelegram xizmatlari: {len(tg_services)} ta")
        for svc in tg_services[:5]:
            # 1 ta narx: svc.rate / svc.base
            unit_price = svc.rate / svc.base if svc.base else 0
            print(f"  - {svc.name} (ID: {svc.service_id}, 1-ta: {unit_price:.2f} so'm)")
    except Exception as e:
        print(f"Telegram xatosi: {e}")
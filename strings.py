"""
strings.py — Markaziy tarjimalar fayli
Faqat foydalanuvchiga yuboriluvchi xabarlar.
Admin panel xabarlari bu yerda yo'q.
"""

# Til belgisi
LANG_FLAGS = {
    "uz": "🇺🇿 O'zbekcha",
    "en": "🇬🇧 English",
    "ru": "🇷🇺 Русский",
}

# Til tugmasi matni (tanlangan tilga qarab)
LANG_BTN = {
    "uz": "🌐 Til",
    "en": "🌐 Language",
    "ru": "🌐 Язык",
}

# Asosiy menyu tugmalar
MENU_BUY = {
    "uz": "📱 Raqam olish",
    "en": "📱 Buy Number",
    "ru": "📱 Купить номер",
}
MENU_DEPOSIT = {
    "uz": "💳 Hisobni to'ldirish",
    "en": "💳 Top up balance",
    "ru": "💳 Пополнить баланс",
}
MENU_BALANCE = {
    "uz": "💰 Hisobim",
    "en": "💰 My balance",
    "ru": "💰 Мой баланс",
}
MENU_PROFIL = {
    "uz": "👤 Profil",
    "en": "👤 Profile",
    "ru": "👤 Профиль",
}
MENU_CONTACT = {
    "uz": "📞 Admin bilan bog'lanish",
    "en": "📞 Contact admin",
    "ru": "📞 Связаться с админом",
}
MENU_PROMO = {
    "uz": "🎁 Bonuslar",
    "en": "🎁 Bonuses",
    "ru": "🎁 Бонусы",
}
MENU_REFERRAL = {
    "uz": "🔗 Referral havola",
    "en": "🔗 Referral link",
    "ru": "🔗 Реферальная ссылка",
}
MENU_NAKRUTKA = {
    "uz": "📈 Nakrutka",
    "en": "📈 Promotion (SMM)",
    "ru": "📈 Накрутка",
}
MENU_BUYURMALAR = {
    "uz": "📦 Buyurtmalarim",
    "en": "📦 My Orders",
    "ru": "📦 Мои заказы",
}
ACCOUNT_DEPOSIT_BTN = {
    "uz": "💳 Hisobni to'ldirish",
    "en": "💳 Top up balance",
    "ru": "💳 Пополнить баланс",
}
ACCOUNT_PROMO_BTN = {
    "uz": "🎁 Promokod kiritish",
    "en": "🎁 Enter promo code",
    "ru": "🎁 Ввести промокод",
}
BUY_TOP_CHEAP_BTN = {
    "uz": "🔝 Eng arzon davlatlar",
    "en": "🔝 Cheapest countries",
    "ru": "🔝 Самые дешёвые страны",
}
MENU_BACK = {
    "uz": "🔙 Bosh menyuga",
    "en": "🔙 Back to menu",
    "ru": "🔙 В главное меню",
}
MENU_CANCEL = {
    "uz": "❌ Bekor qilish",
    "en": "❌ Cancel",
    "ru": "❌ Отмена",
}
MENU_ADMIN = {
    "uz": "👨‍💻 Admin Panel",
    "en": "👨‍💻 Admin Panel",
    "ru": "👨‍💻 Admin Panel",
}
MENU_HISTORY = {
    "uz": "📜 Tarix",
    "en": "📜 History",
    "ru": "📜 История",
}
MENU_REFERRAL_STATS = {
    "uz": "🏆 Referral statistika",
    "en": "🏆 Referral statistics",
    "ru": "🏆 Статистика рефералов",
}

# Search feature strings
SEARCH = {
    "uz": "🔍 Qidiruv",
    "en": "🔍 Search",
    "ru": "🔍 Поиск",
}

# Admin birlashma tugmalar
ADMIN_KARTA_KANALLAR = {
    "uz": "📡 Obuna va to'lov",
    "en": "📡 Subs & payment",
    "ru": "📡 Подписка и оплата",
}
ADMIN_PROMO_REFERRAL = {
    "uz": "🎁 Bonus va referral",
    "en": "🎁 Bonus & referral",
    "ru": "🎁 Бонусы и рефералы",
}
ADMIN_ADMINLAR_XABAR = {
    "uz": "📢 Xabar va adminlar",
    "en": "📢 Broadcast & admins",
    "ru": "📢 Рассылка и админы",
}
SEARCH_PROMPT = {
    "uz": "🔎 Iltimos, davlat nomini kiriting:",
    "en": "🔎 Please enter a country name:",
    "ru": "🔎 Пожалуйста, введите название страны:",
}
SEARCH_NOT_FOUND = {
    "uz": "❌ Davlat topilmadi. Davlat nomini to'g'ri kiriting.",
    "en": "❌ Country not found. Please enter the correct country name.",
    "ru": "❌ Страна не найдена. Введите правильное название страны.",
}
SEARCH_NOT_ON_SALE = {
    "uz": "❌ {country} hozir sotuvda yo'q.",
    "en": "❌ {country} is not currently for sale.",
    "ru": "❌ {country} сейчас не продаётся.",
}
SEARCH_RESULT = {
    "uz": "🌍 <b>Davlat:</b> {country}\n💵 <b>Narxi:</b> {price} so'm",
    "en": "🌍 <b>Country:</b> {country}\n💵 <b>Price:</b> {price} UZS",
    "ru": "🌍 <b>Страна:</b> {country}\n💵 <b>Цена:</b> {price} сум",
}
SEARCH_BUY_BTN = {
    "uz": "✅ Sotib olish",
    "en": "✅ Buy",
    "ru": "✅ Купить",
}
SEARCH_OTHER_COUNTRIES_BTN = {
    "uz": "🌍 Boshqa davlatlar",
    "en": "🌍 Other countries",
    "ru": "🌍 Другие страны",
}
ADMIN_SEARCH_RESULT = {
    "uz": "🌍 <b>Davlat:</b> {country} (<code>{code}</code>)\n"
          "💵 <b>Asl narxi:</b> {original_price} so'm\n"
          "💰 <b>Sotuv narxi:</b> {sale_price} so'm",
    "en": "🌍 <b>Country:</b> {country} (<code>{code}</code>)\n"
          "💵 <b>Original price:</b> {original_price} UZS\n"
          "💰 <b>Sale price:</b> {sale_price} UZS",
    "ru": "🌍 <b>Страна:</b> {country} (<code>{code}</code>)\n"
          "💵 <b>Исходная цена:</b> {original_price} сум\n"
          "💰 <b>Цена продажи:</b> {sale_price} сум",
}
ADMIN_SEARCH_NOT_ON_SALE = {
    "uz": "❌ {country} hozir sotuvda yo'q.\n"
          "💵 <b>Asl narxi:</b> {original_price} so'm\n"
          "💰 <b>Sotuv narxi:</b> Sotuvda emas",
    "en": "❌ {country} is not currently for sale.\n"
          "💵 <b>Original price:</b> {original_price} UZS\n"
          "💰 <b>Sale price:</b> Not for sale",
    "ru": "❌ {country} сейчас не продаётся.\n"
          "💵 <b>Исходная цена:</b> {original_price} сум\n"
          "💰 <b>Цена продажи:</b> Не продаётся",
}
ADMIN_SEARCH_EDIT_BTN = {
    "uz": "✏️ Tahrirlash",
    "en": "✏️ Edit",
    "ru": "✏️ Изменить",
}
ADMIN_SEARCH_DELETE_BTN = {
    "uz": "🗑 O'chirish",
    "en": "🗑 Delete",
    "ru": "🗑 Удалить",
}
ADMIN_SEARCH_ADD_BTN = {
    "uz": "➕ Davlat qo'shish",
    "en": "➕ Add country",
    "ru": "➕ Добавить страну",
}
ADMIN_SEARCH_DELETED = {
    "uz": "✅ {country} sotuvdan olib tashlandi.",
    "en": "✅ {country} was removed from sale.",
    "ru": "✅ {country} удалена из продажи.",
}

# ----- START / TIL TANLASH -----

CHOOSE_LANGUAGE = {
    "uz": "Quyidagi tillardan birini tanlang:",
    "en": "Please choose one of the following languages:",
    "ru": "Выберите один из следующих языков:",
}

LANG_CHANGED = {
    "uz": "✅ Til o'zgartirildi: O'zbekcha",
    "en": "✅ Language changed: English",
    "ru": "✅ Язык изменён: Русский",
}

# ----- WELCOME / START -----

WELCOME = {
    "uz": "👋 Assalomu alaykum, {name}!\n\n"
          "🤖 Raqamchi Bot — Telegram uchun turli davlatlarning anonim va virtual akkauntlarini "
          "tezkor hamda xavfsiz sotib olish xizmati.\n"
          "Menyudan tilni almashtirishingiz mumkin 🇺🇿🇺🇸🇷🇺:",
    "en": "👋 <b>Welcome, {name}!</b>\n\n"
          "🤖 <b>Raqamchi Bot</b> — Telegram account number purchase service\n\n"
          "💰 <b>Balance:</b> {balance} UZS\n"
          "🆔 <b>ID:</b> <code>{user_id}</code>\n\n"
          "👇 Use the menu below:",
    "ru": "👋 <b>Добро пожаловать, {name}!</b>\n\n"
          "🤖 <b>Raqamchi Bot</b> — Сервис покупки номеров Telegram аккаунтов\n\n"
          "💰 <b>Баланс:</b> {balance} сум\n"
          "🆔 <b>ID:</b> <code>{user_id}</code>\n\n"
          "👇 Используйте меню ниже:",
}

SUB_REQUIRED = {
    "uz": "⚠️ <b>Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling:</b>\n\n",
    "en": "⚠️ <b>Please subscribe to the following channels to use the bot:</b>\n\n",
    "ru": "⚠️ <b>Для использования бота подпишитесь на следующие каналы:</b>\n\n",
}

SUB_BTN = {
    "uz": "✅ Obuna bo'ldim",
    "en": "✅ I subscribed",
    "ru": "✅ Я подписался",
}

SUB_NOT_YET = {
    "uz": "Siz hali obuna bo'lmagansiz",
    "en": "You haven't subscribed yet",
    "ru": "Вы ещё не подписались",
}

SUB_FAIL = {
    "uz": "❌ Siz hali barcha kanallarga obuna bo'lmadingiz yoki so'rov yubormadingiz!\n\n",
    "en": "❌ You haven't subscribed to all channels yet!\n\n",
    "ru": "❌ Вы ещё не подписались на все каналы!\n\n",
}

SUB_CONFIRMED = {
    "uz": "✅ <b>Obuna tasdiqlandi!</b>\n\n"
          "👋 Xush kelibsiz, <b>{name}</b>!\n\n"
          "💰 <b>Hisobingiz:</b> {balance} so'm\n"
          "🆔 <b>ID:</b> <code>{user_id}</code>",
    "en": "✅ <b>Subscription confirmed!</b>\n\n"
          "👋 Welcome, <b>{name}</b>!\n\n"
          "💰 <b>Balance:</b> {balance} UZS\n"
          "🆔 <b>ID:</b> <code>{user_id}</code>",
    "ru": "✅ <b>Подписка подтверждена!</b>\n\n"
          "👋 Добро пожаловать, <b>{name}</b>!\n\n"
          "💰 <b>Баланс:</b> {balance} сум\n"
          "🆔 <b>ID:</b> <code>{user_id}</code>",
}

MAIN_MENU_TEXT = {
    "uz": "🏠 <b>Bosh menyu</b>\n\n💰 <b>Hisobingiz:</b> {balance} so'm\n🆔 <b>ID:</b> <code>{user_id}</code>",
    "en": "🏠 <b>Main menu</b>\n\n💰 <b>Balance:</b> {balance} UZS\n🆔 <b>ID:</b> <code>{user_id}</code>",
    "ru": "🏠 <b>Главное меню</b>\n\n💰 <b>Баланс:</b> {balance} сум\n🆔 <b>ID:</b> <code>{user_id}</code>",
}

START_TOPUP_BTN = {
    "uz": "💳 Balansni to'ldirish",
    "en": "💳 Top up balance",
    "ru": "💳 Пополнить баланс",
}

MAIN_MENU_PROMPT = {
    "uz": "👇 Kerakli bo'limni tanlang:",
    "en": "👇 Choose an option from the menu:",
    "ru": "👇 Выберите нужный раздел в меню:",
}

# ----- BALANCE -----

BALANCE_TEXT = {
    "uz": "💰 <b>Hisob ma'lumotlari</b>\n\n"
          "👤 Ism: {name}\n"
          "🆔 ID: <code>{user_id}</code>\n"
          "💵 Balans: <b>{balance} so'm</b>\n"
          "👥 Taklif qilganlaringiz: <b>{referrals}</b>\n"
          "📅 Qo'shilgan: {joined}",
    "en": "💰 <b>Account info</b>\n\n"
          "👤 Name: {name}\n"
          "🆔 ID: <code>{user_id}</code>\n"
          "💵 Balance: <b>{balance} UZS</b>\n"
          "👥 People invited: <b>{referrals}</b>\n"
          "📅 Joined: {joined}",
    "ru": "💰 <b>Информация об аккаунте</b>\n\n"
          "👤 Имя: {name}\n"
          "🆔 ID: <code>{user_id}</code>\n"
          "💵 Баланс: <b>{balance} сум</b>\n"
          "👥 Приглашено вами: <b>{referrals}</b>\n"
          "📅 Дата регистрации: {joined}",
}

# Balans to'ldirilganda userga xabar
BALANCE_ADDED_TEXT = {
    "uz": "🎉 <b>Hisobingiz to'ldirildi!</b>\n\n"
          "💵 Qo'shildi: <b>{amount} so'm</b>\n"
          "💰 Joriy balans: <b>{balance} so'm</b>",
    "en": "🎉 <b>Your balance has been topped up!</b>\n\n"
          "💵 Added: <b>{amount} UZS</b>\n"
          "💰 Current balance: <b>{balance} UZS</b>",
    "ru": "🎉 <b>Ваш баланс пополнен!</b>\n\n"
          "💵 Добавлено: <b>{amount} сум</b>\n"
          "💰 Текущий баланс: <b>{balance} сум</b>",
}
BALANCE_ADDED_BTN = {
    "uz": "💰 Hisobim",
    "en": "💰 My balance",
    "ru": "💰 Мой баланс",
}
BALANCE_SUBTRACTED_TEXT = {
    "uz": "⚠️ <b>Hisobingizdan mablag' ayirildi!</b>\n\n"
          "💸 Ayirildi: <b>{amount} so'm</b>\n"
          "💰 Joriy balans: <b>{balance} so'm</b>",
    "en": "⚠️ <b>Funds deducted from your balance!</b>\n\n"
          "💸 Deducted: <b>{amount} UZS</b>\n"
          "💰 Current balance: <b>{balance} UZS</b>",
    "ru": "⚠️ <b>С вашего баланса списаны средства!</b>\n\n"
          "💸 Списано: <b>{amount} сум</b>\n"
          "💰 Текущий баланс: <b>{balance} сум</b>",
}

HISTORY_HEADER = {
    "uz": "📜 <b>Raqamlar xaridi tarixi:</b>\n\n",
    "en": "📜 <b>Number purchase history:</b>\n\n",
    "ru": "📜 <b>История покупки номеров:</b>\n\n",
}
HISTORY_EMPTY = {
    "uz": "📭 Hozircha xaridlar tarixi bo'sh.\n\nHisobingizni to'ldirib, raqam sotib olishingiz mumkin.",
    "en": "📭 Your purchase history is empty for now.\n\nTop up your balance to buy a number.",
    "ru": "📭 История покупок пока пуста.\n\nПополните баланс, чтобы купить номер.",
}

USER_NOT_FOUND = {
    "uz": "❌ Foydalanuvchi topilmadi.",
    "en": "❌ User not found.",
    "ru": "❌ Пользователь не найден.",
}

# ----- CONTACT ADMIN -----

CONTACT_ADMIN_TEXT = {
    "uz": "📞 <b>Admin bilan bog'lanish</b>\n\nHar qanday savol yoki muammo uchun:\n👉 {link}",
    "en": "📞 <b>Contact admin</b>\n\nFor any questions or issues:\n👉 {link}",
    "ru": "📞 <b>Связаться с админом</b>\n\nПо любым вопросам или проблемам:\n👉 {link}",
}

# ----- DEPOSIT -----

DEPOSIT_ENTER_AMOUNT = {
    "uz": "💰 <b>Qancha summa o'tkazmoqchisiz?</b>\n\nIltimos, summani raqamlarda kiriting (masalan: 50000):",
    "en": "💰 <b>How much do you want to deposit?</b>\n\nPlease enter the amount in numbers (e.g. 50000):",
    "ru": "💰 <b>Сколько хотите пополнить?</b>\n\nПожалуйста, введите сумму цифрами (например: 50000):",
}

DEPOSIT_NO_CARD = {
    "uz": "❌ Hozircha hisobni to'ldirish imkonsiz. Adminga murojaat qiling.",
    "en": "❌ Deposits are currently unavailable. Please contact admin.",
    "ru": "❌ Пополнение баланса временно недоступно. Обратитесь к администратору.",
}

DEPOSIT_DETAILS = {
    "uz": "💳 <b>Hisobni to'ldirish</b>\n\n"
          "Kiritilgan summa: <b>{amount} so'm</b>\n\n"
          "Karta raqami: <code>{card}</code>\n"
          "Qabul qiluvchi: <b>{owner}</b>\n\n"
          "👇 Ushbu kartaga <b>{amount} so'm</b> o'tkazgach, to'lov <b>cheki (skrinshotini)</b> shu yerga yuboring.\n"
          "🤵 Admin chekni tekshiradi va summani hisobingizga o'tkazadi.\n"
          "⚠️ <i>Sizda to'lovni tasdiqlash uchun 5 daqiqa vaqt bor.</i>",
    "en": "💳 <b>Top up balance</b>\n\n"
          "Amount: <b>{amount} UZS</b>\n\n"
          "Card number: <code>{card}</code>\n"
          "Cardholder: <b>{owner}</b>\n\n"
          "👇 After transferring <b>{amount} UZS</b> to this card, send the payment <b>receipt (screenshot)</b> here.\n"
          "🤵 An admin will review the receipt and add the amount to your balance.\n"
          "⚠️ <i>You have 5 minutes to confirm the payment.</i>",
    "ru": "💳 <b>Пополнение баланса</b>\n\n"
          "Сумма: <b>{amount} сум</b>\n\n"
          "Номер карты: <code>{card}</code>\n"
          "Получатель: <b>{owner}</b>\n\n"
          "👇 После перевода <b>{amount} сум</b> на эту карту, отправьте <b>чек (скриншот)</b> сюда.\n"
          "🤵 Администратор проверит чек и зачислит сумму на ваш баланс.\n"
          "⚠️ <i>У вас 5 минут для подтверждения платежа.</i>",
}

DEPOSIT_SENT = {
    "uz": "✅ To'lov chekingiz adminga yuborildi. Tez orada hisobingiz to'ldiriladi.",
    "en": "✅ Your payment receipt has been sent to the admin. Your balance will be topped up shortly.",
    "ru": "✅ Ваш чек отправлен администратору. Баланс будет пополнен в ближайшее время.",
}

DEPOSIT_DELIVERY_FAILED = {
    "uz": "❌ Chekni adminga yetkazib bo'lmadi. Iltimos, birozdan keyin qayta yuboring.",
    "en": "❌ We couldn't deliver your receipt to an admin. Please try sending it again shortly.",
    "ru": "❌ Не удалось доставить чек администратору. Пожалуйста, попробуйте отправить его позже.",
}

DEPOSIT_CANCELLED = {
    "uz": "❌ Hisobni to'ldirish bekor qilindi.",
    "en": "❌ Deposit cancelled.",
    "ru": "❌ Пополнение баланса отменено.",
}

DEPOSIT_TIMEOUT = {
    "uz": "⏳ To'lov qilish uchun berilgan 5 daqiqa vaqt tugadi. Qaytadan 'Hisobni to'ldirish' tugmasi orqali urinib ko'ring.",
    "en": "⏳ The 5-minute payment window has expired. Please try again via 'Top up balance'.",
    "ru": "⏳ Время на оплату (5 минут) истекло. Попробуйте снова через кнопку 'Пополнить баланс'.",
}

DEPOSIT_INVALID = {
    "uz": "❌ Iltimos, to'lov chekini (rasm/skrinshot yoki fayl) yuboring yoki '❌ Bekor qilish' tugmasini bosing.",
    "en": "❌ Please send a payment receipt (image/screenshot or file) or press '❌ Cancel'.",
    "ru": "❌ Пожалуйста, отправьте чек об оплате (изображение/скриншот или файл) или нажмите '❌ Отмена'.",
}

# ----- PURCHASE -----

LOADING_COUNTRIES = {
    "uz": "⏳ Mavjud davlatlar yuklanmoqda...",
    "en": "⏳ Loading available countries...",
    "ru": "⏳ Загрузка доступных стран...",
}

NO_COUNTRIES = {
    "uz": "❌ Hozircha sotuvda davlatlar yo'q.\nKeyinroq urinib ko'ring.",
    "en": "❌ No countries available at the moment.\nPlease try again later.",
    "ru": "❌ В данный момент нет доступных стран.\nПопробуйте позже.",
}

SELECT_COUNTRY = {
    "uz": "🌍 <b>Davlat tanlang</b>\n\nQuyidagi davlatlardan birini tanlang:",
    "en": "🌍 <b>Select country</b>\n\nChoose one of the following countries:",
    "ru": "🌍 <b>Выберите страну</b>\n\nВыберите одну из следующих стран:",
}

TOP10_TITLE = {
    "uz": "🔝 <b>Eng arzon davlatlar</b>\n\nQuyidagilardan birini tanlang:",
    "en": "🔝 <b>Cheapest countries</b>\n\nChoose one of the following:",
    "ru": "🔝 <b>Самые дешёвые страны</b>\n\nВыберите одну из следующих:",
}

TOP10_ALL_BTN = {
    "uz": "🔙 Barcha davlatlar",
    "en": "🔙 All countries",
    "ru": "🔙 Все страны",
}

COUNTRY_UNAVAILABLE = {
    "uz": "❌ Bu davlat hozir mavjud emas.",
    "en": "❌ This country is currently unavailable.",
    "ru": "❌ Эта страна сейчас недоступна.",
}

CONFIRM_BUY = {
    "uz": "🌍 <b>Tanlangan davlat:</b> {country}\n"
          "💵 <b>Narxi:</b> {price} so'm\n"
          "💰 <b>Balansingiz:</b> {balance} so'm\n\n"
          "✅ Balansingiz yetarli. Xaridni tasdiqlaysizmi?",
    "en": "🌍 <b>Selected country:</b> {country}\n"
          "💵 <b>Price:</b> {price} UZS\n"
          "💰 <b>Balance:</b> {balance} UZS\n\n"
          "✅ Balance sufficient. Confirm purchase?",
    "ru": "🌍 <b>Выбранная страна:</b> {country}\n"
          "💵 <b>Цена:</b> {price} сум\n"
          "💰 <b>Ваш баланс:</b> {balance} сум\n\n"
          "✅ Баланса достаточно. Подтвердить покупку?",
}

INSUFFICIENT_BALANCE = {
    "uz": "🌍 <b>Tanlangan davlat:</b> {country}\n"
          "💵 <b>Narxi:</b> {price} so'm\n"
          "💰 <b>Balansingiz:</b> {balance} so'm\n\n"
          "❌ <b>Balansingiz yetarli emas!</b>\n"
          "Kerakli: {price} so'm | Yetishmaydi: {diff} so'm\n\n"
          "💳 Hisobni to'ldiring!",
    "en": "🌍 <b>Selected country:</b> {country}\n"
          "💵 <b>Price:</b> {price} UZS\n"
          "💰 <b>Balance:</b> {balance} UZS\n\n"
          "❌ <b>Insufficient balance!</b>\n"
          "Required: {price} UZS | Missing: {diff} UZS\n\n"
          "💳 Please top up your balance!",
    "ru": "🌍 <b>Выбранная страна:</b> {country}\n"
          "💵 <b>Цена:</b> {price} сум\n"
          "💰 <b>Ваш баланс:</b> {balance} сум\n\n"
          "❌ <b>Недостаточно средств!</b>\n"
          "Нужно: {price} сум | Не хватает: {diff} сум\n\n"
          "💳 Пополните баланс!",
}

BUY_CONFIRM_BTN = {
    "uz": "✅ Ha, sotib olaman",
    "en": "✅ Yes, buy",
    "ru": "✅ Да, купить",
}

BUY_CANCEL_BTN = {
    "uz": "❌ Bekor qilish",
    "en": "❌ Cancel",
    "ru": "❌ Отмена",
}

BUY_CANCELLED = {
    "uz": "❌ Bekor qilindi.",
    "en": "❌ Cancelled.",
    "ru": "❌ Отменено.",
}

BUYING_LOADING = {
    "uz": "⏳ Raqam sotib olinmoqda, iltimos kuting...",
    "en": "⏳ Purchasing number, please wait...",
    "ru": "⏳ Покупаем номер, пожалуйста подождите...",
}

NO_NUMBER_FOUND = {
    "uz": "❌ <b>Bu davlat uchun raqam topilmadi!</b>\nBoshqa davlatni tanlang yoki keyinroq urinib ko'ring.\n(Pulingiz hisobingizga qaytarildi)",
    "en": "❌ <b>No number found for this country!</b>\nChoose another country or try later.\n(Your money has been refunded)",
    "ru": "❌ <b>Номер для этой страны не найден!</b>\nВыберите другую страну или попробуйте позже.\n(Деньги возвращены на баланс)",
}

BUY_SUCCESS = {
    "uz": "✅ <b>Raqam muvaffaqiyatli sotib olindi!</b>\n\n"
          "🌍 Davlat: {country}\n"
          "📱 Raqam: <code>{number}</code>\n"
          "💵 Narxi: {price} so'm\n"
          "💰 Qolgan balans: {balance} so'm\n\n"
          "⚠️ <b>DIQQAT:</b> Raqamni rasmiy Telegram ilovasida UMUMAN ishlatmang! Aks holda darhol bloklanadi.\n"
          "👉 Faqat Telegraph, Plus yoki Aka ilovasidan foydalaning.\n\n"
          "📨 SMS kodni olish uchun tugmani bosing.",
    "en": "✅ <b>Number purchased successfully!</b>\n\n"
          "🌍 Country: {country}\n"
          "📱 Number: <code>{number}</code>\n"
          "💵 Price: {price} UZS\n"
          "💰 Remaining balance: {balance} UZS\n\n"
          "⚠️ <b>WARNING:</b> NEVER use this number in the official Telegram app! It will be immediately blocked.\n"
          "👉 Only use Telegraph, Plus or Aka.\n\n"
          "📨 Press the button to receive the SMS code.",
    "ru": "✅ <b>Номер успешно куплен!</b>\n\n"
          "🌍 Страна: {country}\n"
          "📱 Номер: <code>{number}</code>\n"
          "💵 Цена: {price} сум\n"
          "💰 Остаток на балансе: {balance} сум\n\n"
          "⚠️ <b>ВНИМАНИЕ:</b> НИКОГДА не используйте этот номер в официальном Telegram! Он будет немедленно заблокирован.\n"
          "👉 Используйте только Telegraph, Plus или Aka.\n\n"
          "📨 Нажмите кнопку для получения SMS-кода.",
}

GET_CODE_BTN = {
    "uz": "📨 SMS Kodni olish",
    "en": "📨 Get SMS Code",
    "ru": "📨 Получить SMS код",
}

RETRY_BTN = {
    "uz": "🔄 Qayta tekshirish",
    "en": "🔄 Check again",
    "ru": "🔄 Проверить снова",
}

REFETCH_CODE_BTN = {
    "uz": "🔄 Kodni qayta olish",
    "en": "🔄 Re-fetch code",
    "ru": "🔄 Получить код заново",
}

CODE_WAITING = {
    "uz": "🌍 Davlat: {country}\n📱 Raqam: <code>{number}</code>\n\n⏳ <b>SMS kod hali kelmadi.</b> ({time})\nBiroz kuting va qayta tekshiring (1–3 daqiqa).",
    "en": "🌍 Country: {country}\n📱 Number: <code>{number}</code>\n\n⏳ <b>SMS code not yet received.</b> ({time})\nWait a moment and check again (1–3 minutes).",
    "ru": "🌍 Страна: {country}\n📱 Номер: <code>{number}</code>\n\n⏳ <b>SMS код ещё не получен.</b> ({time})\nПодождите немного и проверьте снова (1–3 минуты).",
}

CODE_ALREADY = {
    "uz": "✅ <b>SMS Kod:</b>\n\n🌍 Davlat: {country}\n📱 Raqam: <code>{number}</code>\n💬 <b>Kod: <code>{code}</code></b>\n🔑 Parol: <code>{password}</code>",
    "en": "✅ <b>SMS Code:</b>\n\n🌍 Country: {country}\n📱 Number: <code>{number}</code>\n💬 <b>Code: <code>{code}</code></b>\n🔑 Password: <code>{password}</code>",
    "ru": "✅ <b>SMS Код:</b>\n\n🌍 Страна: {country}\n📱 Номер: <code>{number}</code>\n💬 <b>Код: <code>{code}</code></b>\n🔑 Пароль: <code>{password}</code>",
}

CODE_ARRIVED = {
    "uz": "✅ <b>SMS Kod keldi!</b>\n\n"
          "🌍 Davlat: {country}\n"
          "📱 Raqam: <code>{number}</code>\n"
          "💵 Narxi: {price} so'm\n"
          "💬 <b>Kod: <code>{code}</code></b>\n"
          "🔑 Parol: <code>{password}</code>\n\n"
          "⚠️ <b>DIQQAT:</b> Raqamni rasmiy Telegram ilovasida UMUMAN faollashtirmang (bloklanadi)!\n"
          "👉 Faqat Telegraph, Plus yoki Aka ilovasidan foydalaning.",
    "en": "✅ <b>SMS Code received!</b>\n\n"
          "🌍 Country: {country}\n"
          "📱 Number: <code>{number}</code>\n"
          "💵 Price: {price} UZS\n"
          "💬 <b>Code: <code>{code}</code></b>\n"
          "🔑 Password: <code>{password}</code>\n\n"
          "⚠️ <b>WARNING:</b> NEVER activate this number in the official Telegram app (it will be blocked)!\n"
          "👉 Only use Telegraph, Plus or Aka.",
    "ru": "✅ <b>SMS Код получен!</b>\n\n"
          "🌍 Страна: {country}\n"
          "📱 Номер: <code>{number}</code>\n"
          "💵 Цена: {price} сум\n"
          "💬 <b>Код: <code>{code}</code></b>\n"
          "🔑 Пароль: <code>{password}</code>\n\n"
          "⚠️ <b>ВНИМАНИЕ:</b> НИКОГДА не активируйте этот номер в официальном Telegram (заблокируют)!\n"
          "👉 Используйте только Telegraph, Plus или Aka.",
}

PURCHASE_NOT_FOUND = {
    "uz": "❌ Xarid topilmadi.",
    "en": "❌ Purchase not found.",
    "ru": "❌ Покупка не найдена.",
}

PURCHASE_ERROR = {
    "uz": "❌ Xatolik. Qaytadan urinib ko'ring.",
    "en": "❌ An error occurred. Please try again.",
    "ru": "❌ Произошла ошибка. Попробуйте снова.",
}

BALANCE_INSUFFICIENT_ALERT = {
    "uz": "❌ Balansingiz yetarli emas!",
    "en": "❌ Insufficient balance!",
    "ru": "❌ Недостаточно средств!",
}

# ----- PROMO -----

PROMO_ENTER = {
    "uz": "🎁 Promokodingizni kiriting:",
    "en": "🎁 Enter your promo code:",
    "ru": "🎁 Введите ваш промокод:",
}

# ----- SMM NAKRUTKA -----

NAKRUTKA_MAIN = {
    "uz": "📈 <b>Nakrutka xizmatlari</b>\n\n"
          "Quyidagi platformalardan birini tanlang:\n\n"
          "💰 Hisobingiz: <b>{balance} so'm</b>",
    "en": "📈 <b>Promotion services</b>\n\n"
          "Choose one of the platforms:\n\n"
          "💰 Your balance: <b>{balance} UZS</b>",
    "ru": "📈 <b>Сервисы накрутки</b>\n\n"
          "Выберите одну из платформ:\n\n"
          "💰 Ваш баланс: <b>{balance} сум</b>",
}

NAKRUTKA_NO_SERVICES = {
    "uz": "❌ Ushbu platformada hozircha xizmatlar mavjud emas.",
    "en": "❌ No services available for this platform yet.",
    "ru": "❌ Для этой платформы пока нет услуг.",
}

NAKRUTKA_SERVICES_HEADER = {
    "uz": "📦 <b>{platform} xizmatlari</b>\n\n",
    "en": "📦 <b>{platform} services</b>\n\n",
    "ru": "📦 <b>Услуги {platform}</b>\n\n",
}

NAKRUTKA_SERVICE_INFO = {
    "uz": "📦 <b>{name}</b>\n\n"
          "🏷 Tur: {type}\n"
          "📊 Kategoriya: {category}\n"
          "💵 Narx: <b>{rate} so'm</b> / 1 ta\n"
          "🔢 Min: {min} | Max: {max}\n"
          "🔄 Refill: {refill}\n"
          "❌ Cancel: {cancel}",
    "en": "📦 <b>{name}</b>\n\n"
          "🏷 Type: {type}\n"
          "📊 Category: {category}\n"
          "💵 Price: <b>{rate} UZS</b> / unit\n"
          "🔢 Min: {min} | Max: {max}\n"
          "🔄 Refill: {refill}\n"
          "❌ Cancel: {cancel}",
    "ru": "📦 <b>{name}</b>\n\n"
          "🏷 Тип: {type}\n"
          "📊 Категория: {category}\n"
          "💵 Цена: <b>{rate} сум</b> / 1 шт\n"
          "🔢 Мин: {min} | Макс: {max}\n"
          "🔄 Реффил: {refill}\n"
          "❌ Отмена: {cancel}",
}

NAKRUTKA_INVALID_LINK = {
    "uz": "❌ Noto'g'ri havola. Iltimos, http:// yoki https:// bilan boshlangan havola yuboring.",
    "en": "❌ Invalid link. Please send a URL starting with http:// or https://.",
    "ru": "❌ Неверная ссылка. Отправьте URL, начинающийся с http:// или https://.",
}

NAKRUTKA_ASK_LINK = {
    "uz": "🔗 <b>Sahifa havolasini yuboring:</b>\n\n"
          "Masalan: https://t.me/username",
    "en": "🔗 <b>Send the page link:</b>\n\n"
          "For example: https://t.me/username",
    "ru": "🔗 <b>Отправьте ссылку на страницу:</b>\n\n"
          "Например: https://t.me/username",
}

NAKRUTKA_ASK_QUANTITY = {
    "uz": "🔢 <b>Miqdorni kiriting:</b>\n\n"
          "📦 Xizmat: <b>{name}</b>\n"
          "🔗 Link: <code>{link}</code>\n"
          "💵 1 ta narxi: <b>{unit_price} so'm</b>\n\n"
          "✅ Minimal: <b>{min}</b>\n"
          "✅ Maksimal: <b>{max}</b>",
    "en": "🔢 <b>Enter quantity:</b>\n\n"
          "📦 Service: <b>{name}</b>\n"
          "🔗 Link: <code>{link}</code>\n"
          "💵 Price per unit: <b>{unit_price} UZS</b>\n\n"
          "✅ Min: <b>{min}</b>\n"
          "✅ Max: <b>{max}</b>",
    "ru": "🔢 <b>Введите количество:</b>\n\n"
          "📦 Услуга: <b>{name}</b>\n"
          "🔗 Ссылка: <code>{link}</code>\n"
          "💵 Цена за шт: <b>{unit_price} сум</b>\n\n"
          "✅ Мин: <b>{min}</b>\n"
          "✅ Макс: <b>{max}</b>",
}

NAKRUTKA_INVALID_QUANTITY = {
    "uz": "❌ Noto'g'ri miqdor. {message}",
    "en": "❌ Invalid quantity. {message}",
    "ru": "❌ Неверное количество. {message}",
}

NAKRUTKA_CONFIRM = {
    "uz": "📦 <b>Buyurtma ma'lumotlari</b>\n\n"
          "🏷 Xizmat: <b>{name}</b>\n"
          "🔗 Link: <code>{link}</code>\n"
          "🔢 Miqdor: <b>{quantity}</b>\n"
          "💵 Narx: <b>{cost} so'm</b>\n"
          "💰 Balansingiz: <b>{balance} so'm</b>\n\n"
          "✅ Tasdiqlaysizmi?",
    "en": "📦 <b>Order details</b>\n\n"
          "🏷 Service: <b>{name}</b>\n"
          "🔗 Link: <code>{link}</code>\n"
          "🔢 Quantity: <b>{quantity}</b>\n"
          "💵 Price: <b>{cost} UZS</b>\n"
          "💰 Your balance: <b>{balance} UZS</b>\n\n"
          "✅ Confirm?",
    "ru": "📦 <b>Детали заказа</b>\n\n"
          "🏷 Услуга: <b>{name}</b>\n"
          "🔗 Ссылка: <code>{link}</code>\n"
          "🔢 Количество: <b>{quantity}</b>\n"
          "💵 Цена: <b>{cost} сум</b>\n"
          "💰 Ваш баланс: <b>{balance} сум</b>\n\n"
          "✅ Подтвердить?",
}

NAKRUTKA_INSUFFICIENT = {
    "uz": "❌ <b>Balansingiz yetarli emas!</b>\n\n"
          "💵 Kerak: <b>{cost} so'm</b>\n"
          "💰 Balansingiz: <b>{balance} so'm</b>\n"
          "❗️ Yetishmaydi: <b>{diff} so'm</b>",
    "en": "❌ <b>Insufficient balance!</b>\n\n"
          "💵 Required: <b>{cost} UZS</b>\n"
          "💰 Your balance: <b>{balance} UZS</b>\n"
          "❗️ Missing: <b>{diff} UZS</b>",
    "ru": "❌ <b>Недостаточно средств!</b>\n\n"
          "💵 Нужно: <b>{cost} сум</b>\n"
          "💰 Ваш баланс: <b>{balance} сум</b>\n"
          "❗️ Не хватает: <b>{diff} сум</b>",
}

NAKRUTKA_CONFIRM_BTN = {
    "uz": "✅ Buyurtma berish",
    "en": "✅ Place order",
    "ru": "✅ Заказать",
}

NAKRUTKA_CANCEL_BTN = {
    "uz": "❌ Bekor qilish",
    "en": "❌ Cancel",
    "ru": "❌ Отмена",
}

NAKRUTKA_BACK_BTN = {
    "uz": "🔙 Orqaga",
    "en": "🔙 Back",
    "ru": "🔙 Назад",
}

NAKRUTKA_PROCESSING = {
    "uz": "⏳ Buyurtma yuborilmoqda...",
    "en": "⏳ Placing order...",
    "ru": "⏳ Отправляем заказ...",
}

NAKRUTKA_SUCCESS = {
    "uz": "✅ <b>Buyurtma muvaffaqiyatli yaratildi!</b>\n\n"
          "🆔 Buyurtma ID: <code>{order_id}</code>\n"
          "📦 Xizmat: <b>{name}</b>\n"
          "🔢 Miqdor: <b>{quantity}</b>\n"
          "💵 Narx: <b>{cost} so'm</b>\n"
          "💰 Qolgan balans: <b>{balance} so'm</b>",
    "en": "✅ <b>Order placed successfully!</b>\n\n"
          "🆔 Order ID: <code>{order_id}</code>\n"
          "📦 Service: <b>{name}</b>\n"
          "🔢 Quantity: <b>{quantity}</b>\n"
          "💵 Price: <b>{cost} UZS</b>\n"
          "💰 Remaining balance: <b>{balance} UZS</b>",
    "ru": "✅ <b>Заказ успешно создан!</b>\n\n"
          "🆔 ID заказа: <code>{order_id}</code>\n"
          "📦 Услуга: <b>{name}</b>\n"
          "🔢 Количество: <b>{quantity}</b>\n"
          "💵 Цена: <b>{cost} сум</b>\n"
          "💰 Остаток: <b>{balance} сум</b>",
}

NAKRUTKA_ERROR = {
    "uz": "❌ Xatolik yuz berdi: {error}",
    "en": "❌ An error occurred: {error}",
    "ru": "❌ Произошла ошибка: {error}",
}

NAKRUTKA_API_NOT_CONFIGURED = {
    "uz": "⚠️ Nakrutka xizmati hozircha sozlanmagan. Adminga murojaat qiling.",
    "en": "⚠️ Promotion service is not configured yet. Please contact admin.",
    "ru": "⚠️ Сервис накрутки пока не настроен. Обратитесь к администратору.",
}

NAKRUTKA_NO_PRICE = {
    "uz": "❌ Bu xizmat uchun narx hali belgilanmagan.",
    "en": "❌ No price has been set for this service yet.",
    "ru": "❌ Цена для этой услуги ещё не установлена.",
}

NAKRUTKA_ORDERS_MENU = {
    "uz": "📦 <b>Buyurtmalarim</b>\n\n",
    "en": "📦 <b>My orders</b>\n\n",
    "ru": "📦 <b>Мои заказы</b>\n\n",
}

NAKRUTKA_ORDERS_EMPTY = {
    "uz": "📭 Hozircha nakrutka buyurtmalari yo'q.",
    "en": "📭 No promotion orders yet.",
    "ru": "📭 Пока нет заказов накрутки.",
}

NAKRUTKA_ORDER_STATUS_TITLE = {
    "uz": "📦 <b>Buyurtma holati</b>\n\n"
          "🆔 ID: <code>{order_id}</code>\n"
          "📦 Xizmat: <b>{name}</b>\n"
          "🔢 Miqdor: <b>{quantity}</b>\n"
          "💵 Narx: <b>{cost} so'm</b>\n"
          "📊 Holat: <b>{status}</b>\n"
          "⌛ Qolgan: {remains}",
    "en": "📦 <b>Order status</b>\n\n"
          "🆔 ID: <code>{order_id}</code>\n"
          "📦 Service: <b>{name}</b>\n"
          "🔢 Quantity: <b>{quantity}</b>\n"
          "💵 Price: <b>{cost} UZS</b>\n"
          "📊 Status: <b>{status}</b>\n"
          "⌛ Remains: {remains}",
    "ru": "📦 <b>Статус заказа</b>\n\n"
          "🆔 ID: <code>{order_id}</code>\n"
          "📦 Услуга: <b>{name}</b>\n"
          "🔢 Количество: <b>{quantity}</b>\n"
          "💵 Цена: <b>{cost} сум</b>\n"
          "📊 Статус: <b>{status}</b>\n"
          "⌛ Осталось: {remains}",
}

NAKRUTKA_ASK_ORDER_ID = {
    "uz": "🆔 Buyurtma ID raqamini kiriting:",
    "en": "🆔 Enter order ID:",
    "ru": "🆔 Введите ID заказа:",
}

NAKRUTKA_INVALID_ORDER_ID = {
    "uz": "❌ Noto'g'ri ID. Raqam kiriting.",
    "en": "❌ Invalid ID. Enter a number.",
    "ru": "❌ Неверный ID. Введите число.",
}

# SMM platforma nomlari (API kategoriyalariga mos)
SMM_PLATFORMS = {
    "telegram": {
        "uz": "✈️ Telegram",
        "en": "✈️ Telegram",
        "ru": "✈️ Telegram",
    },
    "instagram": {
        "uz": "📸 Instagram",
        "en": "📸 Instagram",
        "ru": "📸 Instagram",
    },
    "whatsapp": {
        "uz": "💬 WhatsApp",
        "en": "💬 WhatsApp",
        "ru": "💬 WhatsApp",
    },
    "facebook": {
        "uz": "📘 Facebook",
        "en": "📘 Facebook",
        "ru": "📘 Facebook",
    },
    "tiktok": {
        "uz": "🎵 TikTok",
        "en": "🎵 TikTok",
        "ru": "🎵 TikTok",
    },
    "youtube": {
        "uz": "▶️ YouTube",
        "en": "▶️ YouTube",
        "ru": "▶️ YouTube",
    },
    "twitter": {
        "uz": "🕊 Twitter",
        "en": "🕊 Twitter",
        "ru": "🕊 Twitter",
    },
    "discord": {
        "uz": "💬 Discord",
        "en": "💬 Discord",
        "ru": "💬 Discord",
    },
    "vk": {
        "uz": "💙 VK",
        "en": "💙 VK",
        "ru": "💙 VK",
    },
    "spotify": {
        "uz": "🎧 Spotify",
        "en": "🎧 Spotify",
        "ru": "🎧 Spotify",
    },
    "linkedin": {
        "uz": "💼 LinkedIn",
        "en": "💼 LinkedIn",
        "ru": "💼 LinkedIn",
    },
    "web": {
        "uz": "🌐 Veb-sayt",
        "en": "🌐 Website",
        "ru": "🌐 Веб-сайт",
    },
    "android": {
        "uz": "📱 Android",
        "en": "📱 Android",
        "ru": "📱 Android",
    },
}

# Platforma kategoriya matnida qidiriladigan tokenlar
SMM_PLATFORM_TOKENS = {
    "telegram": "Telegram",
    "instagram": "Instagram",
    "whatsapp": "WhatsApp",
    "facebook": "Facebook",
    "tiktok": "Tik tok",
    "youtube": "YouTube",
    "twitter": "Twitter",
    "discord": "Discord",
    "vk": "VKontakte",
    "spotify": "Spotify",
    "linkedin": "LinkedIn",
    "web": "Veb-sayt",
    "android": "Android",
}

NAKRUTKA_ORDERS_BTN = {
    "uz": "📦 Buyurtmalarim",
    "en": "📦 My orders",
    "ru": "📦 Мои заказы",
}

NAKRUTKA_REFRESH_BTN = {
    "uz": "🔄 Holatni yangilash",
    "en": "🔄 Refresh status",
    "ru": "🔄 Обновить статус",
}

NAKRUTKA_ORDER_NOT_FOUND = {
    "uz": "❌ Buyurtma topilmadi.",
    "en": "❌ Order not found.",
    "ru": "❌ Заказ не найден.",
}

NAKRUTKA_ORDER_ITEM = {
    "uz": "{status} <code>#{local_id}</code> · {name}\n"
          "🔢 {quantity} ta · 💵 {cost} so'm · 📅 {date}",
    "en": "{status} <code>#{local_id}</code> · {name}\n"
          "🔢 {quantity} · 💵 {cost} UZS · 📅 {date}",
    "ru": "{status} <code>#{local_id}</code> · {name}\n"
          "🔢 {quantity} шт · 💵 {cost} сум · 📅 {date}",
}

NAKRUTKA_STATUS_NAMES = {
    "pending": {"uz": "⏳ Kutilmoqda", "en": "⏳ Pending", "ru": "⏳ Ожидает"},
    "in progress": {"uz": "🔁 Jarayonda", "en": "🔁 In progress", "ru": "🔁 В процессе"},
    "processing": {"uz": "🔁 Jarayonda", "en": "🔁 Processing", "ru": "🔁 Обработка"},
    "completed": {"uz": "✅ Bajarildi", "en": "✅ Completed", "ru": "✅ Выполнен"},
    "partial": {"uz": "⚠️ Qisman", "en": "⚠️ Partial", "ru": "⚠️ Частично"},
    "canceled": {"uz": "❌ Bekor qilingan", "en": "❌ Canceled", "ru": "❌ Отменён"},
    "unknown": {"uz": "❓ Noma'lum", "en": "❓ Unknown", "ru": "❓ Неизвестно"},
}

NAKRUTKA_ASK_LINK_TITLE = {
    "uz": "🔗 <b>{name}</b>\n\n"
          "💵 Narx: <b>{unit_price} so'm</b> × 1 ta\n"
          "🔢 Min: {min} | Max: {max}\n\n"
          "Sahifa havolasini yuboring:\n"
          "Masalan: <code>https://t.me/username</code>",
    "en": "🔗 <b>{name}</b>\n\n"
          "💵 Price: <b>{unit_price} UZS</b> × 1 unit\n"
          "🔢 Min: {min} | Max: {max}\n\n"
          "Send the page link:\n"
          "For example: <code>https://t.me/username</code>",
    "ru": "🔗 <b>{name}</b>\n\n"
          "💵 Цена: <b>{unit_price} сум</b> × 1 шт\n"
          "🔢 Мин: {min} | Макс: {max}\n\n"
          "Отправьте ссылку на страницу:\n"
          "Например: <code>https://t.me/username</code>",
}

NAKRUTKA_SERVICE_NOT_FOUND = {
    "uz": "❌ Xizmat topilmadi. Iltimos, qaytadan tanlang.",
    "en": "❌ Service not found. Please choose again.",
    "ru": "❌ Услуга не найдена. Выберите снова.",
}

NAKRUTKA_ORDER_CREATE_FAILED = {
    "uz": "❌ Buyurtma yaratishda xatolik. Pul balansingizga qaytarildi.",
    "en": "❌ Failed to create order. Your money has been refunded.",
    "ru": "❌ Ошибка создания заказа. Деньги возвращены на баланс.",
}

NAKRUTKA_NO_API_KEY = {
    "uz": "⚠️ Nakrutka xizmati hozircha sozlanmagan. Adminga murojaat qiling.",
    "en": "⚠️ Promotion service is not configured yet. Please contact admin.",
    "ru": "⚠️ Сервис накрутки пока не настроен. Обратитесь к администратору.",
}

NAKRUTKA_PACKAGE_QTY = {
    "uz": "1 (paket)",
    "en": "1 (package)",
    "ru": "1 (пакет)",
}


# ----- SMM ETA va ogohlantirishlar -----

NAKRUTKA_ETA = {
    "uz": "⏱ Taxminiy bajarilish vaqti: <b>2 daqiqa – 1 soat</b>",
    "en": "⏱ Estimated completion time: <b>2 minutes – 1 hour</b>",
    "ru": "⏱ Примерное время выполнения: <b>2 минуты – 1 час</b>",
}

NAKRUTKA_STARTED_MSG = {
    "uz": "🚀 <b>Buyurtma ishga tushdi!</b>\n\n"
          "🆔 Buyurtma ID: <code>{order_id}</code>\n"
          "⏱ Taxminiy bajarilish: <b>2 daqiqa – 1 soat</b>\n\n"
          "📊 Holatni \"Buyurtmalarim\" bo'limida kuzatib boring.",
    "en": "🚀 <b>Order started!</b>\n\n"
          "🆔 Order ID: <code>{order_id}</code>\n"
          "⏱ Estimated completion: <b>2 minutes – 1 hour</b>\n\n"
          "📊 Track the status in \"My orders\".",
    "ru": "🚀 <b>Заказ запущен!</b>\n\n"
          "🆔 ID заказа: <code>{order_id}</code>\n"
          "⏱ Примерное выполнение: <b>2 минуты – 1 час</b>\n\n"
          "📊 Следите за статусом в \"Мои заказы\".",
}

NAKRUTKA_COMPLETED_NOTIFY = {
    "uz": "🎉 <b>Buyurtmangiz bajarildi!</b>\n\n"
          "🆔 Buyurtma ID: <code>{order_id}</code>\n"
          "📦 Xizmat: <b>{name}</b>\n"
          "🔢 Miqdor: <b>{quantity}</b>\n\n"
          "Rahmat! Yana biror narsa kerakmi? 📈 Nakrutka bo'limiga o'ting.",
    "en": "🎉 <b>Your order is completed!</b>\n\n"
          "🆔 Order ID: <code>{order_id}</code>\n"
          "📦 Service: <b>{name}</b>\n"
          "🔢 Quantity: <b>{quantity}</b>\n\n"
          "Thank you! Need more? Visit the 📈 Promotion section.",
    "ru": "🎉 <b>Ваш заказ выполнен!</b>\n\n"
          "🆔 ID заказа: <code>{order_id}</code>\n"
          "📦 Услуга: <b>{name}</b>\n"
          "🔢 Количество: <b>{quantity}</b>\n\n"
          "Спасибо! Нужно ещё? Загляните в раздел 📈 Накрутка.",
}

# Xizmat turi bo'yicha maxsus ogohlantirishlar (inglizcha nomlarga mos)
NAKRUTKA_HINTS = {
    "views_prev": {
        "uz": "⚠️ <b>Diqqat:</b> bu xizmat OLDINGI post ko'rishlari uchun — buyurtma havolasida post havolasini (https://t.me/username/123) yuboring, kanal havolasini emas!",
        "en": "⚠️ <b>Note:</b> this service is for PREVIOUS post views — send the post link (https://t.me/username/123) in the order link, not the channel link!",
        "ru": "⚠️ <b>Внимание:</b> эта услуга для просмотров ПРЕДЫДУЩИХ постов — отправьте ссылку на пост (https://t.me/username/123), а не на канал!",
    },
    "views_future": {
        "uz": "ℹ️ <b>Kelajak ko'rishlari:</b> buyurtma kanal havolasiga beriladi va keyingi postlarga avtomatik qo'llanadi.",
        "en": "ℹ️ <b>Future views:</b> the order is placed on the channel link and applies to upcoming posts automatically.",
        "ru": "ℹ️ <b>Будущие просмотры:</b> заказ оформляется на ссылку канала и автоматически применяется к следующим постам.",
    },
    "poll": {
        "uz": "🗳 <b>So'rovnoma:</b> buyurtmadan keyin so'rovnoma variantini (A/B/C/...) tanlaysiz.",
        "en": "🗳 <b>Poll:</b> after the order you will choose the poll option (A/B/C/...).",
        "ru": "🗳 <b>Опрос:</b> после заказа выберите вариант опроса (A/B/C/...).",
    },
    "report": {
        "uz": "🚩 <b>Report xizmati:</b> havola shart — hisobot yuboriladigan sahifa havolasini yuboring.",
        "en": "🚩 <b>Report service:</b> a link is required — send the link of the page to report.",
        "ru": "🚩 <b>Сервис жалоб:</b> нужна ссылка — отправьте ссылку на страницу для жалобы.",
    },
    "subscribers": {
        "uz": "👥 <b>Subscriptions:</b> bu avtomatik obuna xizmati — kanal havolasini yuboring, buyurtma keyingi postlarga qo'llanadi.",
        "en": "👥 <b>Subscriptions:</b> this is an auto service — send the channel link; it applies to future posts.",
        "ru": "👥 <b>Подписки:</b> это автоматическая услуга — отправьте ссылку канала; применяется к будущим постам.",
    },
    "comments": {
        "uz": "💬 <b>Kommentlar:</b> har bir komment alohida yoziladi; tayyor komment ro'yxati kerak bo'lishi mumkin.",
        "en": "💬 <b>Comments:</b> each comment is written separately; a list of ready comments may be required.",
        "ru": "💬 <b>Комментарии:</b> каждый комментарий пишется отдельно; может потребоваться список комментариев.",
    },
    "live": {
        "uz": "🔴 <b>Jonli efir:</b> buyurtma efir paytida faqat jonli translatsiyaga ta'sir qiladi.",
        "en": "🔴 <b>Live stream:</b> the order affects only the live stream during the broadcast.",
        "ru": "🔴 <b>Прямой эфир:</b> заказ влияет только на трансляцию во время эфира.",
    },
    "monetization": {
        "uz": "💰 <b>Monetizatsiya:</b> YouTube talablariga mosligini tekshiring; jarayon bir necha kundalik bo'lishi mumkin.",
        "en": "💰 <b>Monetization:</b> check YouTube requirements; the process may take several days.",
        "ru": "💰 <b>Монетизация:</b> проверьте требования YouTube; процесс может занять несколько дней.",
    },
    "premium": {
        "uz": "⭐️ <b>Premium xizmat:</b> faqat Telegram Premium akkauntlar hisobidan bajariladi.",
        "en": "⭐️ <b>Premium service:</b> delivered from Telegram Premium accounts only.",
        "ru": "⭐️ <b>Premium услуга:</b> выполняется только с Telegram Premium аккаунтов.",
    },
    "bot_start": {
        "uz": "🤖 <b>Bot start:</b> havola sifatida bot havolasini (https://t.me/botname?start=...) yuboring.",
        "en": "🤖 <b>Bot start:</b> send the bot link (https://t.me/botname?start=...) as the link.",
        "ru": "🤖 <b>Старт бота:</b> отправьте ссылку бота (https://t.me/botname?start=...) в качестве ссылки.",
    },
    "default": {
        "uz": "🔗 Havola ochiq (public) sahifaga yoki postga tegishli bo'lishi kerak.",
        "en": "🔗 The link must point to a public page or post.",
        "ru": "🔗 Ссылка должна вести на открытую страницу или пост.",
    },
}

# ─── Buyurtmalarim (birlashgan) ──────────────────────────────
MY_ORDERS_HEADER = {
    "uz": "📦 <b>Buyurtmalarim</b>\n\n",
    "en": "📦 <b>My orders</b>\n\n",
    "ru": "📦 <b>Мои заказы</b>\n\n",
}
MY_ORDERS_NUMBERS_HEADER = {
    "uz": "📱 <b>Sotib olingan raqamlar</b>\n",
    "en": "📱 <b>Purchased numbers</b>\n",
    "ru": "📱 <b>Купленные номера</b>\n",
}
MY_ORDERS_NUMBERS_EMPTY = {
    "uz": "📭 Hozircha raqam sotib olinmagan.\n\n",
    "en": "📭 No numbers purchased yet.\n\n",
    "ru": "📭 Номера пока не куплены.\n\n",
}
MY_ORDERS_SMM_HEADER = {
    "uz": "📈 <b>Nakrutka buyurtmalari</b>\n",
    "en": "📈 <b>Promotion orders</b>\n",
    "ru": "📈 <b>Заказы накрутки</b>\n",
}
MY_ORDERS_SMM_EMPTY = {
    "uz": "📭 Hozircha nakrutka buyurtmalari yo'q.\n",
    "en": "📭 No promotion orders yet.\n",
    "ru": "📭 Заказов накрутки пока нет.\n",
}
MY_ORDERS_PAGE = {
    "uz": " ({page}-sahifa)",
    "en": " (page {page})",
    "ru": " (стр. {page})",
}
MY_ORDERS_NUM_NAV = {
    "uz": "📱 Raqamlar",
    "en": "📱 Numbers",
    "ru": "📱 Номера",
}
MY_ORDERS_SMM_NAV = {
    "uz": "📈 Nakrutka",
    "en": "📈 Promotion",
    "ru": "📈 Накрутка",
}

# ─── Profil ─────────────────────────────────────────────────
PROFILE_TEXT = {
    "uz": (
        "👤 <b>Profil</b>\n\n"
        "🧑 Ism: <b>{name}</b>\n"
        "🆔 ID: <code>{user_id}</code>\n"
        "💰 Balans: <b>{balance} so'm</b>\n"
        "👥 Taklif qilganlar: <b>{referrals}</b> ta\n"
        "🌐 Til: <b>{lang}</b>\n"
        "📅 Ro'yxatdan o'tgan: {joined}\n\n"
        "🔗 Referral havolangiz:\n<code>{ref_link}</code>"
    ),
    "en": (
        "👤 <b>Profile</b>\n\n"
        "🧑 Name: <b>{name}</b>\n"
        "🆔 ID: <code>{user_id}</code>\n"
        "💰 Balance: <b>{balance} UZS</b>\n"
        "👥 Referrals: <b>{referrals}</b>\n"
        "🌐 Language: <b>{lang}</b>\n"
        "📅 Registered: {joined}\n\n"
        "🔗 Your referral link:\n<code>{ref_link}</code>"
    ),
    "ru": (
        "👤 <b>Профиль</b>\n\n"
        "🧑 Имя: <b>{name}</b>\n"
        "🆔 ID: <code>{user_id}</code>\n"
        "💰 Баланс: <b>{balance} сум</b>\n"
        "👥 Приглашено: <b>{referrals}</b>\n"
        "🌐 Язык: <b>{lang}</b>\n"
        "📅 Регистрация: {joined}\n\n"
        "🔗 Ваша реферальная ссылка:\n<code>{ref_link}</code>"
    ),
}
PROFILE_CHANGE_LANG = {
    "uz": "🌐 Tilni o'zgartirish",
    "en": "🌐 Change language",
    "ru": "🌐 Изменить язык",
}
LANG_DISPLAY = {"uz": "O'zbekcha", "en": "English", "ru": "Русский"}

PROFILE_REF_STATS = {
    "uz": "🏆 Referral statistika",
    "en": "🏆 Referral statistics",
    "ru": "🏆 Статистика рефералов",
}
PROFILE_REF_STATS_TEXT = {
    "uz": (
        "🏆 <b>Referral statistikangiz</b>\n\n"
        "👥 Siz taklif qilganlar: <b>{total}</b> ta\n\n"
        "✅ — obunani tasdiqlagan, ⏳ — hali tasdiqlamagan"
    ),
    "en": (
        "🏆 <b>Your referral statistics</b>\n\n"
        "👥 Invited by you: <b>{total}</b>\n\n"
        "✅ — subscription confirmed, ⏳ — not confirmed yet"
    ),
    "ru": (
        "🏆 <b>Ваша реферальная статистика</b>\n\n"
        "👥 Приглашено вами: <b>{total}</b>\n\n"
        "✅ — подписка подтверждена, ⏳ — ещё не подтверждена"
    ),
}
PROFILE_REF_EMPTY = {
    "uz": "\n📭 Hozircha hech kim taklif qilinmagan.",
    "en": "\n📭 Nobody invited yet.",
    "ru": "\n📭 Пока никто не приглашён.",
}
PROFILE_BACK_BTN = {
    "uz": "🔙 Profilga qaytish",
    "en": "🔙 Back to profile",
    "ru": "🔙 Назад в профиль",
}


# ─── Support (admin bilan yozishma) ─────────────────────────
SUPPORT_WRITE_BTN = {
    "uz": "✍️ Bot orqali yozish",
    "en": "✍️ Write via bot",
    "ru": "✍️ Написать через бота",
}
SUPPORT_BACK_BTN = {
    "uz": "🔙 Orqaga",
    "en": "🔙 Back",
    "ru": "🔙 Назад",
}
SUPPORT_ASK_TEXT = {
    "uz": "✍️ <b>Adminga xabar yozing</b>\n\nXabaringizni matn ko'rinishida yuboring — adminlarimiz tez orada javob qaytaradi.",
    "en": "✍️ <b>Write a message to admin</b>\n\nSend your message as text — our admins will reply soon.",
    "ru": "✍️ <b>Напишите сообщение админу</b>\n\nОтправьте сообщение текстом — наши админы скоро ответят.",
}
SUPPORT_HISTORY_TITLE = {
    "uz": "💬 <b>Yozishma tarixi</b>",
    "en": "💬 <b>Conversation history</b>",
    "ru": "💬 <b>История переписки</b>",
}
SUPPORT_ROLE_USER = {
    "uz": "👤 <b>Siz:</b>",
    "en": "👤 <b>You:</b>",
    "ru": "👤 <b>Вы:</b>",
}
SUPPORT_ROLE_ADMIN = {
    "uz": "💼 <b>Admin:</b>",
    "en": "💼 <b>Admin:</b>",
    "ru": "💼 <b>Админ:</b>",
}
SUPPORT_SENT_TEXT = {
    "uz": "✅ <b>Xabaringiz qabul qilindi va adminga yetkazildi!</b>\n\n⏳ Admin tez orada javob qaytaradi.",
    "en": "✅ <b>Your message has been received and delivered to admin!</b>\n\n⏳ Admin will reply soon.",
    "ru": "✅ <b>Ваше сообщение принято и доставлено админу!</b>\n\n⏳ Админ скоро ответит.",
}
SUPPORT_WRITE_AGAIN_BTN = {
    "uz": "📨 Yana xabar yuborish",
    "en": "📨 Send another message",
    "ru": "📨 Отправить ещё сообщение",
}
SUPPORT_ADMIN_NEW_MSG = {
    "uz": "💬 <b>Yangi xabar</b>\n\n👤 Foydalanuvchi: {user_link}\n🆔 ID: <code>{user_id}</code>\n\n💬 Xabar:\n{text}",
    "en": "💬 <b>New message</b>\n\n👤 User: {user_link}\n🆔 ID: <code>{user_id}</code>\n\n💬 Message:\n{text}",
    "ru": "💬 <b>Новое сообщение</b>\n\n👤 Пользователь: {user_link}\n🆔 ID: <code>{user_id}</code>\n\n💬 Сообщение:\n{text}",
}
SUPPORT_REPLY_BTN = {
    "uz": "↩️ Javob berish",
    "en": "↩️ Reply",
    "ru": "↩️ Ответить",
}
SUPPORT_ADMIN_ASK = {
    "uz": "↩️ <b>Javob yozish</b>\n\n👤 Foydalanuvchi: {user_link}\n🆔 ID: <code>{user_id}</code>\n\nJavob matnini kiriting:",
    "en": "↩️ <b>Write a reply</b>\n\n👤 User: {user_link}\n🆔 ID: <code>{user_id}</code>\n\nEnter the reply text:",
    "ru": "↩️ <b>Напишите ответ</b>\n\n👤 Пользователь: {user_link}\n🆔 ID: <code>{user_id}</code>\n\nВведите текст ответа:",
}
SUPPORT_ADMIN_REPLIED = {
    "uz": "✅ Javob foydalanuvchiga yuborildi.",
    "en": "✅ Reply sent to the user.",
    "ru": "✅ Ответ отправлен пользователю.",
}
SUPPORT_USER_GOT_REPLY = {
    "uz": "💬 <b>Admin javobi:</b>\n\n{text}",
    "en": "💬 <b>Admin's reply:</b>\n\n{text}",
    "ru": "💬 <b>Ответ админа:</b>\n\n{text}",
}
SUPPORT_EMPTY_MSG = {
    "uz": "❌ Bo'sh xabar yuborilmadi. Matn kiriting:",
    "en": "❌ Empty message not sent. Enter text:",
    "ru": "❌ Пустое сообщение не отправлено. Введите текст:",
}


# ─── Buyurtmalarim menyusi (rasmdagidek) ─────────────────────
ORDERS_MENU_TEXT = {
    "uz": "📊 <b>Buyurtmalarim</b>\n\nQaysi buyurtmalarni ko'rmoqchisiz?",
    "en": "📊 <b>My orders</b>\n\nWhich orders do you want to see?",
    "ru": "📊 <b>Мои заказы</b>\n\nКакие заказы вы хотите посмотреть?",
}
ORDERS_MENU_NAKRUTKA_BTN = {
    "uz": "🛍 Nakrutka ({count})",
    "en": "🛍 Promotion ({count})",
    "ru": "🛍 Накрутка ({count})",
}
ORDERS_MENU_NUMBERS_BTN = {
    "uz": "📱 Raqamlarim ({count})",
    "en": "📱 My numbers ({count})",
    "ru": "📱 Мои номера ({count})",
}
ORDERS_MENU_BACK_BTN = {
    "uz": "🔙 Orqaga",
    "en": "🔙 Back",
    "ru": "🔙 Назад",
}
ORDERS_SMM_EMPTY = {
    "uz": "🛍 <b>Nakrutka buyurtmalari</b>\n\n📭 Hozircha nakrutka buyurtmalari yo'q.",
    "en": "🛍 <b>Promotion orders</b>\n\n📭 No promotion orders yet.",
    "ru": "🛍 <b>Заказы накрутки</b>\n\n📭 Заказов накрутки пока нет.",
}
ORDERS_NUMBERS_EMPTY = {
    "uz": "📱 <b>Raqamlarim</b>\n\n📭 Hozircha raqam sotib olinmagan.",
    "en": "📱 <b>My numbers</b>\n\n📭 No numbers purchased yet.",
    "ru": "📱 <b>Мои номера</b>\n\n📭 Номера пока не куплены.",
}

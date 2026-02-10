from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy.orm import Session
from database import UserAdvice, User

# СОВЕТЫ ДЛЯ КАТЕГОРИИ "ЗДОРОВЫЙ ОБРАЗ ЖИЗНИ"
HEALTHY_LIFE_ADVICES = {
    "sleep": [
        ("💤Сон 1.0", "sleep_1_0"),
        ("💤Сон 1.1", "sleep_1_1"),
        ("💤Сон 1.2", "sleep_1_2"),
    ],
    "nutrition": [
        ("🍎Питание 1.0", "nutrition_1_0"),
        ("🍎Питание 1.1", "nutrition_1_1"),
    ],
    "entertainment": [
        ("🎮Развлечения 1.0", "entertainment_1_0"),
        ("🎮Развлечения 1.1", "entertainment_1_1"),
    ],
    "health": [
        ("💊Здоровье 1.0", "health_1_0"),
        ("💊Здоровье 1.1", "health_1_1"),
    ],
    "exercise": [
        ("💪Физические нагрузки 1.0", "exercise_1_0"),
        ("💪Физические нагрузки 1.1", "exercise_1_1"),
        ("💪Физическая нагрузка 1.2", "exercise_1_2"),
    ],
}

# СОВЕТЫ ДЛЯ КАТЕГОРИИ "ПСИХИЧЕСКОЕ ЗДОРОВЬЕ"
MENTAL_HEALTH_ADVICES = {
    "family": [
        ("👨‍👩‍👧‍👦Семья 1.0", "family_1_0"),
        ("👨‍👩‍👧‍👦Семья 1.1", "family_1_1"),
        ("👨‍👩‍👧‍👦Семья 1.2", "family_1_2"),
    ],
    "friends": [
        ("👥Друзья 1.0", "friends_1_0"),
        ("👥Друзья 1.1", "friends_1_1"),
    ],
    "colleagues": [
        ("👔Сослуживцы 1.0", "colleagues_1_0"),
        ("👔Сослуживцы 1.1", "colleagues_1_1"),
    ],
    "social": [
        ("📱Соц. Сети 1.0", "social_1_0"),
    ],
}

# ВСЕ СОВЕТЫ В ОДНОМ СЛОВАРЕ ДЛЯ УДОБСТВА
ALL_ADVICES = {**HEALTHY_LIFE_ADVICES, **MENTAL_HEALTH_ADVICES}


def calc_progress(db: Session, user_id: int, category_type: str = "all") -> int:
    """
    Рассчитывает прогресс.
    category_type может быть:
    - "all": общий прогресс по всем категориям
    - "healthy_life": только здоровый образ жизни
    - "mental_health": только психическое здоровье
    """
    if category_type == "healthy_life":
        # Считаем только для здорового образа жизни
        total_count = sum(len(advices) for advices in HEALTHY_LIFE_ADVICES.values())
        advice_keys = []
        for adv_list in HEALTHY_LIFE_ADVICES.values():
            for _, key in adv_list:
                advice_keys.append(key)
    elif category_type == "mental_health":
        # Считаем только для психического здоровья
        total_count = sum(len(advices) for advices in MENTAL_HEALTH_ADVICES.values())
        advice_keys = []
        for adv_list in MENTAL_HEALTH_ADVICES.values():
            for _, key in adv_list:
                advice_keys.append(key)
    else:
        # Общий прогресс
        total_count = sum(len(advices) for advices in ALL_ADVICES.values())
        advice_keys = None  # Будут все ключи

    if total_count == 0:
        return 0

    # Количество прочитанных советов
    query = db.query(UserAdvice).filter(
        UserAdvice.user_id == user_id,
        UserAdvice.is_read == True
    )

    if advice_keys:
        query = query.filter(UserAdvice.advice_key.in_(advice_keys))

    readed_count = query.count()

    return min(100, int((readed_count / total_count) * 100))


def get_category_progress(db: Session, user_id: int, category: str) -> int:
    """Рассчитывает прогресс для конкретной подкатегории"""
    category_advices = ALL_ADVICES.get(category, [])
    if not category_advices:
        return 0

    total_in_category = len(category_advices)

    # Получаем ключи советов для этой категории
    advice_keys = [key for _, key in category_advices]

    # Считаем прочитанные в этой категории
    readed_in_category = db.query(UserAdvice).filter(
        UserAdvice.user_id == user_id,
        UserAdvice.advice_key.in_(advice_keys),
        UserAdvice.is_read == True
    ).count()

    if total_in_category == 0:
        return 0

    return min(100, int((readed_in_category / total_in_category) * 100))


def is_category_completed(db: Session, user_id: int, category: str) -> bool:
    """Проверяет, завершена ли категория полностью"""
    return get_category_progress(db, user_id, category) == 100


def main_menu_kb(db: Session, user_id: int):
    # Получаем информацию о пользователе
    user = db.query(User).filter(User.id == user_id).first()

    # Прогресс для здорового образа жизни
    healthy_progress = calc_progress(db, user_id, "healthy_life")
    healthy_text = f"Здоровый образ жизни ({healthy_progress}%)"
    if healthy_progress == 100:
        healthy_text += " ✅"

    # Прогресс для психического здоровья
    mental_progress = calc_progress(db, user_id, "mental_health")
    mental_text = f"Психическое здоровье ({mental_progress}%)"
    if mental_progress == 100:
        mental_text += " ✅"

    # Кнопка рассылки - меняется в зависимости от статуса подписки
    if user and user.subscribed:
        mailing_text = "❌Отписаться от рассылки"
        mailing_callback = "unsubscribe"
    else:
        mailing_text = "✉️Хотите получать советы?"
        mailing_callback = "subscribe_info"

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=healthy_text, callback_data="menu_healthy_life")],
            [InlineKeyboardButton(text=mental_text, callback_data="menu_mental_health")],
            [InlineKeyboardButton(text=mailing_text, callback_data=mailing_callback)],
        ]
    )


def healthy_life_categories_kb(db: Session, user_id: int):
    categories = [
        ("💤Сон", "sleep"),
        ("🍎Питание", "nutrition"),
        ("🎮Развлечения", "entertainment"),
        ("💊Здоровье", "health"),
        ("💪Физическая нагрузка", "exercise"),
    ]

    buttons = []
    for text, category_key in categories:
        if is_category_completed(db, user_id, category_key):
            text += " ✅"

        buttons.append(
            [InlineKeyboardButton(text=text, callback_data=f"cat_{category_key}")]
        )

    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def mental_health_categories_kb(db: Session, user_id: int):
    categories = [
        ("👨‍👩‍👧‍👦Семья", "family"),
        ("👥Друзья", "friends"),
        ("👔Сослуживцы", "colleagues"),
        ("📱Соц. Сети", "social"),
    ]

    buttons = []
    for text, category_key in categories:
        if is_category_completed(db, user_id, category_key):
            text += " ✅"

        buttons.append(
            [InlineKeyboardButton(text=text, callback_data=f"cat_{category_key}")]
        )

    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def advice_list_kb(db: Session, user_id: int, category: str):
    buttons = []
    for text, key in ALL_ADVICES[category]:
        advice = db.query(UserAdvice).filter(
            UserAdvice.user_id == user_id,
            UserAdvice.advice_key == key
        ).first()

        if advice and advice.is_read:
            text += " ✅"

        buttons.append(
            [InlineKeyboardButton(text=text, callback_data=f"advice_{key}")]
        )

    # Определяем, к какой главной категории принадлежит подкатегория
    main_category = get_main_category(category)
    back_callback = "back_healthy" if main_category == "healthy_life" else "back_mental"

    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data=back_callback)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_main_category(category: str) -> str:
    """Определяет, к какой главной категории относится подкатегория"""
    if category in HEALTHY_LIFE_ADVICES:
        return "healthy_life"
    elif category in MENTAL_HEALTH_ADVICES:
        return "mental_health"
    return "unknown"


def advice_confirm_kb(advice_key: str):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text="Я понял ✅",
                callback_data=f"confirm_{advice_key}"
            )],
            [InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data="back_advice_list"
            )],
        ]
    )


def subscribe_info_kb(db: Session, user_id: int):
    """Клавиатура для информации о подписке"""
    user = db.query(User).filter(User.id == user_id).first()

    if user and user.subscribed:
        # Если уже подписан
        buttons = [
            [InlineKeyboardButton(text="❌Отписаться", callback_data="unsubscribe_confirm")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")]
        ]
    else:
        # Если не подписан
        buttons = [
            [InlineKeyboardButton(text="✅Я согласен", callback_data="subscribe_confirm")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")]
        ]

    return InlineKeyboardMarkup(inline_keyboard=buttons)
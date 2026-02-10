from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from database import SessionLocal, User, UserAdvice, Psychologist
from progress_helpers import calc_progress, is_category_completed
from menutext import HEALTHY_LIFE_ADVICES, MENTAL_HEALTH_ADVICES

ALL_ADVICES = {**HEALTHY_LIFE_ADVICES, **MENTAL_HEALTH_ADVICES}


def main_menu_kb(db: SessionLocal, user_id: int):
    user = db.query(User).filter(User.id == user_id).first()

    healthy_progress = calc_progress(db, user_id, "healthy_life")
    healthy_text = f"Здоровый образ жизни ({healthy_progress}%)"
    if healthy_progress == 100:
        healthy_text += " ✅"

    mental_progress = calc_progress(db, user_id, "mental_health")
    mental_text = f"Психическое здоровье ({mental_progress}%)"
    if mental_progress == 100:
        mental_text += " ✅"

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
            [InlineKeyboardButton(text="👨‍⚕️ Психологи", callback_data="psychologists_list")],  # Новая кнопка
            [InlineKeyboardButton(text=mailing_text, callback_data=mailing_callback)],
        ]
    )


def healthy_life_categories_kb(db: SessionLocal, user_id: int):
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


def mental_health_categories_kb(db: SessionLocal, user_id: int):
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


def advice_list_kb(db: SessionLocal, user_id: int, category: str):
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

    def get_main_category(cat: str) -> str:
        if cat in HEALTHY_LIFE_ADVICES:
            return "healthy_life"
        elif cat in MENTAL_HEALTH_ADVICES:
            return "mental_health"
        return "unknown"

    main_category = get_main_category(category)
    back_callback = "back_healthy" if main_category == "healthy_life" else "back_mental"

    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data=back_callback)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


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


def subscribe_info_kb(db: SessionLocal, user_id: int):
    """Клавиатура для информации о подписке"""
    user = db.query(User).filter(User.id == user_id).first()

    if user and user.subscribed:
        buttons = [
            [InlineKeyboardButton(text="❌Отписаться", callback_data="unsubscribe_confirm")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")]
        ]
    else:
        buttons = [
            [InlineKeyboardButton(text="✅Я согласен", callback_data="subscribe_confirm")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")]
        ]

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_psychologists_keyboard():
    """Создает клавиатуру со списком психологов"""
    db = SessionLocal()

    try:
        psychologists = db.query(Psychologist).order_by(Psychologist.full_name).all()

        print(f"Найдено психологов: {len(psychologists)}")  # Отладка

        buttons = []
        for psych in psychologists:
            # Зеленая кнопка если онлайн, красная если оффлайн
            emoji = "🟢" if psych.status == "online" else "🔴"
            button_text = f"{emoji} {psych.full_name}"

            print(f"Создаем кнопку для психолога ID={psych.id}, статус={psych.status}")  # Отладка

            buttons.append([
                InlineKeyboardButton(
                    text=button_text,
                    callback_data=f"psych_detail_{psych.id}"
                )
            ])

        # Кнопка "Назад" в главное меню
        buttons.append([
            InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")
        ])

        return InlineKeyboardMarkup(inline_keyboard=buttons)

    finally:
        db.close()


def get_psychologist_detail_keyboard(psych_id):
    """Создает клавиатуру для детального просмотра психолога"""
    db = SessionLocal()

    try:
        psych = db.query(Psychologist).filter(Psychologist.id == psych_id).first()

        buttons = []

        # Кнопка для копирования номера телефона
        buttons.append([
            InlineKeyboardButton(
                text="📞 Скопировать номер телефона",
                callback_data=f"copy_phone_{psych.id}"
            )
        ])

        # Кнопка для перехода в Telegram
        buttons.append([
            InlineKeyboardButton(
                text="📱 Написать в Telegram",
                url=f"https://t.me/{psych.tg_username}"
            )
        ])

        # Кнопка "Назад" к списку психологов
        buttons.append([
            InlineKeyboardButton(text="⬅️ Назад к списку", callback_data="psychologists_list")
        ])

        return InlineKeyboardMarkup(inline_keyboard=buttons)

    finally:
        db.close()


def get_psychologist_info(psych_id):
    """Получает информацию о психологе"""
    db = SessionLocal()

    try:
        psych = db.query(Psychologist).filter(Psychologist.id == psych_id).first()

        if not psych:
            print(f"❌ Психолог с ID {psych_id} не найден")  # Отладка
            return None

        print(f"✅ Найден психолог: {psych.full_name}, статус: {psych.status}")  # Отладка

        status_text = "🟢 Сейчас онлайн" if psych.status == "online" else "🔴 Сейчас оффлайн"

        info = (
            f"{status_text}\n\n"
            f"👨‍⚕️ *{psych.full_name}*\n\n"
            f"📋 *Специализация:*\n{psych.specialization}\n\n"
            f"📞 *Телефон:* `{psych.phone}`\n\n"
            f"📱 *Telegram:* @{psych.tg_username}\n\n"
            f"_Чтобы скопировать номер телефона, нажмите на кнопку ниже_"
        )

        return info

    except Exception as e:
        print(f"❌ Ошибка в get_psychologist_info: {e}")  # Отладка
        return None

    finally:
        db.close()


def toggle_psychologist_status(auth_code):
    """Переключает статус психолога (онлайн/оффлайн) по коду авторизации"""
    db = SessionLocal()

    try:
        psychologist = db.query(Psychologist).filter(Psychologist.auth_code == auth_code).first()

        if not psychologist:
            return False, "Психолог с таким кодом не найден"

        # Переключаем статус
        new_status = "online" if psychologist.status == "offline" else "offline"
        psychologist.status = new_status

        db.commit()

        status_text = "онлайн 🟢" if new_status == "online" else "оффлайн 🔴"
        return True, f"Статус изменен на {status_text}"

    except Exception as e:
        db.rollback()
        return False, f"Ошибка: {str(e)}"

    finally:
        db.close()
"""
Вспомогательные функции для работы с психологами
"""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from database import SessionLocal, Psychologist


def get_psychologists_keyboard():
    """Создает клавиатуру со списком психологов"""
    db = SessionLocal()

    try:
        psychologists = db.query(Psychologist).order_by(Psychologist.full_name).all()

        buttons = []
        for psych in psychologists:
            # Зеленая кнопка если онлайн, красная если оффлайн
            emoji = "🟢" if psych.status == "online" else "🔴"
            button_text = f"{emoji} {psych.full_name}"

            buttons.append([
                InlineKeyboardButton(
                    text=button_text,
                    callback_data=f"psych_detail_{psych.id}"  # ✅ Правильный формат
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
            return None
        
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
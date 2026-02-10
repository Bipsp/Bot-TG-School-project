import asyncio
import logging
import random

from datetime import datetime, timezone
from typing import List, Optional, Dict, Any


from messagestext import MAILING_MESSAGES
from menutext import get_menu_text, get_advice_text

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Float, create_engine
from sqlalchemy.orm import declarative_base, relationship, sessionmaker, Session

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import relationship
from aiogram.fsm.state import State, StatesGroup

BOT_TOKEN = "8394464767:AAFIojDs8Gy5U5D31ViTw1BqCWyL38uMhcM"

bot = Bot(BOT_TOKEN)
dp = Dispatcher()
ADMIN_CODE = "1337"

# БД
DATABASE_URL = "sqlite:///bot.db"
Base = declarative_base()

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(bind=engine)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    tg_id = Column(Integer, unique=True, nullable=False)
    subscribed = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    is_admin = Column(Boolean, default=False)

    advices = relationship("UserAdvice", back_populates="user")


class UserAdvice(Base):
    __tablename__ = "user_advice"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    advice_key = Column(String, nullable=False)
    is_read = Column(Boolean, default=False)

    user = relationship("User", back_populates="advices")

class MailingMessage(Base):
    """Таблица для сообщений рассылки с весами"""
    __tablename__ = "mailing_messages"

    id = Column(Integer, primary_key=True)
    text = Column(String, nullable=False)
    weight = Column(Float, default=100.0)
    send_count = Column(Integer, default=0)
    last_sent = Column(DateTime(timezone=True), nullable=True)  # Добавляем timezone=True
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    is_active = Column(Boolean, default=True)

class Psychologist(Base):
    __tablename__ = "psychologists"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)

    name = Column(String, nullable=False)
    specialization = Column(String, nullable=False)

    is_online = Column(Boolean, default=False)

    user = relationship("User", backref="psychologist")

class PsychologistCode(Base):
    __tablename__ = "psychologist_codes"

    id = Column(Integer, primary_key=True)
    code = Column(String, unique=True, nullable=False)
    is_used = Column(Boolean, default=False)

class PsychologistRegisterFSM(StatesGroup):
    waiting_for_name = State()
    waiting_for_specialization = State()









class PsychologistCode(Base):
    __tablename__ = "psychologist_codes"

    id = Column(Integer, primary_key=True)
    code = Column(String, unique=True, nullable=False)
    is_used = Column(Boolean, default=False)

class PsychologistRegisterFSM(StatesGroup):
    waiting_for_name = State()
    waiting_for_specialization = State()




class AdviceState(StatesGroup):
    in_menu = State()
    in_category = State()
    reading = State()

def get_user(db: Session, tg_id: int):
    return db.query(User).filter(User.tg_id == tg_id).first()

def get_psychologist(db: Session, tg_id: int) -> Psychologist | None:
    user = get_user(db, tg_id)
    if not user:
        return None
    return db.query(Psychologist).filter_by(user_id=user.id).first()


def is_psychologist(db: Session, tg_id: int) -> bool:
    return get_psychologist(db, tg_id) is not None


#Рассылка
class WeightedMailingSystem:
    """Система псевдо-случайного выбора с взвешенной вероятностной моделью"""

    WEIGHT_INCREMENT_RANGE = (5, 15)
    WEIGHT_DECREASE_MIN_RATIO = 0.3
    WEIGHT_DECREASE_MAX_RATIO = 0.7
    MIN_WEIGHT = 10.0
    BASE_INCREMENT = 5.0
    RESET_WEIGHT = 50.0
    DAYS_FOR_BONUS = 7
    BONUS_WEIGHT = 30.0

    def __init__(self, db: Session):
        self.db = db
        self._initialize_messages()

    def _initialize_messages(self):
        """Инициализация сообщений, если таблица пуста"""
        count = self.db.query(MailingMessage).count()
        if count == 0:
            self._load_default_messages()

    def _load_default_messages(self):
        """Загрузка базовых сообщений из файла"""
        from messagestext import MAILING_MESSAGES

        for text in MAILING_MESSAGES:
            message = MailingMessage(
                text=text,
                weight=100.0,
                send_count=0,
                last_sent=None,
                is_active=True
            )
            self.db.add(message)

        self.db.commit()

    def _update_all_weights_before_selection(self):
        """Обновление весов ВСЕХ сообщений перед выбором"""
        messages = self.db.query(MailingMessage).filter(MailingMessage.is_active == True).all()
        now = datetime.now(timezone.utc)  # Получаем текущее время один раз

        for message in messages:
            new_weight = message.weight + self.BASE_INCREMENT

            random_increment = random.uniform(*self.WEIGHT_INCREMENT_RANGE)
            new_weight += random_increment

            if message.last_sent:
                if message.last_sent.tzinfo is None:
                    last_sent_utc = message.last_sent.replace(tzinfo=timezone.utc)
                else:
                    last_sent_utc = message.last_sent

                days_since_last = (now - last_sent_utc).days
                if days_since_last > self.DAYS_FOR_BONUS:
                    new_weight += self.BONUS_WEIGHT

            message.weight = min(new_weight, 100.0)

        self.db.commit()

    def _calculate_chances(self, messages: List[MailingMessage]) -> List[float]:
        """Рассчитывает шансы для каждого сообщения"""
        total_weight = sum(msg.weight for msg in messages)

        if total_weight <= 0:
            for msg in messages:
                msg.weight = self.RESET_WEIGHT
            self.db.commit()
            total_weight = self.RESET_WEIGHT * len(messages)

        return [msg.weight / total_weight for msg in messages]

    def select_message(self) -> Optional[MailingMessage]:
        """Выбор сообщения по взвешенной вероятности"""
        try:
            # 1. Обновляем веса перед выбором
            self._update_all_weights_before_selection()

            # 2. Получаем активные сообщения
            messages = self.db.query(MailingMessage).filter(
                MailingMessage.is_active == True
            ).all()

            if not messages:
                return None

            chances = self._calculate_chances(messages)
            selected_message = random.choices(messages, weights=chances, k=1)[0]
            self._update_selected_message_weight(selected_message)
            return selected_message

        except Exception as e:
            print(f"Ошибка при выборе сообщения: {e}")
            return None

    def _update_selected_message_weight(self, message: MailingMessage):
        """Обновление веса и счетчиков выбранного сообщения"""
        try:
            min_decrease = message.weight * self.WEIGHT_DECREASE_MIN_RATIO
            max_decrease = message.weight * self.WEIGHT_DECREASE_MAX_RATIO

            decrease = random.uniform(min_decrease, max_decrease)
            new_weight = max(message.weight - decrease, self.MIN_WEIGHT)

            message.weight = new_weight
            message.send_count += 1
            message.last_sent = datetime.now(timezone.utc)

            self.db.commit()

        except Exception as e:
            print(f"Ошибка при обновлении веса сообщения: {e}")

    def add_message(self, text: str, weight: float = 100.0) -> MailingMessage:
        """Добавление нового сообщения в систему"""
        message = MailingMessage(
            text=text,
            weight=min(weight, 100.0),
            send_count=0,
            last_sent=None,
            is_active=True
        )

        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)

        return message

    def get_statistics(self) -> Dict[str, Any]:
        """Получение статистики по сообщениям"""
        messages = self.db.query(MailingMessage).all()

        if not messages:
            return {"total_messages": 0}

        total_sends = sum(msg.send_count for msg in messages)
        avg_weight = sum(msg.weight for msg in messages) / len(messages)

        most_sent = max(messages, key=lambda x: x.send_count) if messages else None
        least_sent = min(messages, key=lambda x: x.send_count) if messages else None

        return {
            "total_messages": len(messages),
            "active_messages": len([m for m in messages if m.is_active]),
            "total_sends": total_sends,
            "average_weight": avg_weight,
            "most_sent": {
                "id": most_sent.id if most_sent else None,
                "sends": most_sent.send_count if most_sent else 0
            },
            "least_sent": {
                "id": least_sent.id if least_sent else None,
                "sends": least_sent.send_count if least_sent else 0
            }
        }

    def reset_all_weights(self, new_weight: float = 50.0):
        """Сброс всех весов к указанному значению"""
        messages = self.db.query(MailingMessage).all()

        for message in messages:
            message.weight = min(new_weight, 100.0)

        self.db.commit()

    def set_message_weight(self, message_id: int, weight: float):
        """Ручная установка веса для сообщения"""
        message = self.db.query(MailingMessage).filter(MailingMessage.id == message_id).first()

        if message:
            message.weight = min(max(weight, 0), 100.0)
            self.db.commit()
            return True
        return False

    def get_message_details(self) -> List[Dict]:
        """Получение детальной информации по всем сообщениям"""
        messages = self.db.query(MailingMessage).all()

        result = []
        now = datetime.now(timezone.utc)

        for msg in messages:
            days_since_last = None
            if msg.last_sent:
                if msg.last_sent.tzinfo is None:
                    last_sent_utc = msg.last_sent.replace(tzinfo=timezone.utc)
                else:
                    last_sent_utc = msg.last_sent

                delta = now - last_sent_utc
                days_since_last = delta.days

            result.append({
                "id": msg.id,
                "text_preview": msg.text[:50] + "..." if len(msg.text) > 50 else msg.text,
                "weight": round(msg.weight, 2),
                "send_count": msg.send_count,
                "last_sent": msg.last_sent.strftime("%Y-%m-%d %H:%M") if msg.last_sent else "Никогда",
                "days_since_last": days_since_last,
                "is_active": msg.is_active
            })

        return result

    def get_message_text(self, message_id: int) -> Optional[str]:
        """Получить текст сообщения по ID"""
        message = self.db.query(MailingMessage).filter(MailingMessage.id == message_id).first()
        return message.text if message else None




#Клавиатура
# Здоровье Здоровый образ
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

# Психика Психическое здоровье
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
ALL_ADVICES = {**HEALTHY_LIFE_ADVICES, **MENTAL_HEALTH_ADVICES}

def create_user_if_not_exists(db, telegram_id: int):
    user = db.query(User).filter(User.telegram_id == telegram_id).first()
    if not user:
        user = User(
            telegram_id=telegram_id,
            is_subscribed=True,
            is_admin=False
        )
        db.add(user)
        db.commit()


def calc_progress(db: Session, user_id: int, category_type: str = "all") -> int:
    """
    Рассчитывает прогресс.
    category_type может быть:
    - "all": общий прогресс по всех категориях
    - "healthy_life": только здоровый образ жизни
    - "mental_health": только психическое здоровье
    """
    if category_type == "healthy_life":
        total_count = sum(len(advices) for advices in HEALTHY_LIFE_ADVICES.values())
        advice_keys = []
        for adv_list in HEALTHY_LIFE_ADVICES.values():
            for _, key in adv_list:
                advice_keys.append(key)
    elif category_type == "mental_health":
        total_count = sum(len(advices) for advices in MENTAL_HEALTH_ADVICES.values())
        advice_keys = []
        for adv_list in MENTAL_HEALTH_ADVICES.values():
            for _, key in adv_list:
                advice_keys.append(key)
    else:
        total_count = sum(len(advices) for advices in ALL_ADVICES.values())
        advice_keys = None

    if total_count == 0:
        return 0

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

    advice_keys = [key for _, key in category_advices]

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


# Изменяем функцию main_menu_kb
def main_menu_kb(db: Session, user_id: int, tg_id: int):
    user = db.query(User).filter(User.id == user_id).first()

    # Проверяем, является ли пользователь психологом
    psychologist = get_psychologist(db, tg_id)
    is_user_psychologist = psychologist is not None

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

    # Создаем кнопки
    buttons = [
        [InlineKeyboardButton(text=healthy_text, callback_data="menu_healthy_life")],
        [InlineKeyboardButton(text=mental_text, callback_data="menu_mental_health")],
        [InlineKeyboardButton(text=mailing_text, callback_data=mailing_callback)],
    ]

    # Добавляем кнопку психолога
    if is_user_psychologist:
        psycho_text = "👨‍⚕️ Кабинет психолога"
        psycho_callback = "psycho_cabinet"
    else:
        psycho_text = "👨‍⚕️ Стать психологом"
        psycho_callback = "become_psychologist"

    buttons.append([InlineKeyboardButton(text=psycho_text, callback_data=psycho_callback)])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


# Добавляем обработчик для кнопки "Стать психологом"
@dp.callback_query(F.data == "become_psychologist")
async def become_psychologist(call: types.CallbackQuery, state: FSMContext):
    """Показывает информацию о регистрации психолога"""
    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    # Проверяем, уже ли пользователь психолог
    psychologist = get_psychologist(db, call.from_user.id)
    if psychologist:
        await call.answer("Вы уже зарегистрированы как психолог!", show_alert=True)
        db.close()
        return

    registration_text = """👨‍⚕️ **Регистрация психолога**

Чтобы стать психологом в нашем боте, вам необходимо:
1. Получить специальный код регистрации
2. Использовать команду /psycho_register <код>
3. Заполнить информацию о себе

После регистрации вы сможете:
• Помогать пользователям
• Выходить в онлайн/оффлайн режим
• Создавать свой профиль

Для получения кода обратитесь к администратору."""

    await call.message.delete()
    await call.message.answer(
        registration_text,
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")]
            ]
        ),
        parse_mode="Markdown"
    )
    db.close()


# Добавляем обработчик для кнопки "Кабинет психолога"
@dp.callback_query(F.data == "psycho_cabinet")
async def psycho_cabinet(call: types.CallbackQuery, state: FSMContext):
    """Открывает меню психолога"""
    db = SessionLocal()
    psychologist = get_psychologist(db, call.from_user.id)

    if not psychologist:
        await call.answer("Вы не зарегистрированы как психолог!", show_alert=True)
        db.close()
        return

    status = "🟢 Онлайн" if psychologist.is_online else "🔴 Оффлайн"

    cabinet_text = f"""👨‍⚕️ **Ваш кабинет психолога**

Имя: {psychologist.name}
Специализация: {psychologist.specialization}
Статус: {status}

Доступные команды:
/online — перейти в онлайн
/offline — перейти в оффлайн
/psycho_profile — посмотреть профиль
/psycho_list — список психологов"""

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🟢 Выйти в онлайн" if not psychologist.is_online else "🔴 Выйти в оффлайн",
                                     callback_data="toggle_online_status"),
            ],
            [
                InlineKeyboardButton(text="📋 Список психологов", callback_data="show_psycho_list"),
                InlineKeyboardButton(text="👤 Мой профиль", callback_data="show_psycho_profile"),
            ],
            [
                InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")
            ]
        ]
    )

    await call.message.delete()
    await call.message.answer(cabinet_text, reply_markup=keyboard, parse_mode="Markdown")
    db.close()


# Добавляем обработчик для переключения статуса онлайн/оффлайн
@dp.callback_query(F.data == "toggle_online_status")
async def toggle_online_status(call: types.CallbackQuery):
    """Переключает статус психолога"""
    db = SessionLocal()
    psychologist = get_psychologist(db, call.from_user.id)

    if not psychologist:
        await call.answer("Вы не зарегистрированы как психолог!", show_alert=True)
        db.close()
        return

    psychologist.is_online = not psychologist.is_online
    db.commit()

    status = "🟢 онлайн" if psychologist.is_online else "🔴 оффлайн"
    await call.answer(f"Вы теперь {status}", show_alert=True)

    # Обновляем сообщение
    await psycho_cabinet(call, None)
    db.close()


# Добавляем обработчик для показа списка психологов
@dp.callback_query(F.data == "show_psycho_list")
async def show_psycho_list_callback(call: types.CallbackQuery):
    """Показывает список психологов через callback"""
    db = SessionLocal()
    psychos = db.query(Psychologist).filter_by(is_online=True).all()

    if not psychos:
        text = "Сейчас нет онлайн-психологов."
    else:
        text = "🟢 **Онлайн-психологи:**\n\n"
        for p in psychos:
            text += f"• **{p.name}** — {p.specialization}\n"

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="psycho_cabinet")]
        ]
    )

    await call.message.delete()
    await call.message.answer(text, reply_markup=keyboard, parse_mode="Markdown")
    db.close()


# Добавляем обработчик для показа профиля психолога
@dp.callback_query(F.data == "show_psycho_profile")
async def show_psycho_profile_callback(call: types.CallbackQuery):
    """Показывает профиль психолога через callback"""
    db = SessionLocal()
    psychologist = get_psychologist(db, call.from_user.id)

    if not psychologist:
        await call.answer("Вы не зарегистрированы как психолог!", show_alert=True)
        db.close()
        return

    status = "🟢 Онлайн" if psychologist.is_online else "🔴 Оффлайн"

    profile_text = f"""👤 **Ваш профиль психолога**

Имя: {psychologist.name}
Специализация: {psychologist.specialization}
Статус: {status}

ID профиля: {psychologist.id}
Зарегистрирован как психолог"""

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="psycho_cabinet")]
        ]
    )

    await call.message.delete()
    await call.message.answer(profile_text, reply_markup=keyboard, parse_mode="Markdown")
    db.close()


# Обновляем обработчик /start, чтобы передавать tg_id
@dp.message(CommandStart())
async def start(msg: types.Message, state: FSMContext):
    db = SessionLocal()

    user = db.query(User).filter(User.tg_id == msg.from_user.id).first()
    if not user:
        user = User(tg_id=msg.from_user.id, subscribed=False)
        db.add(user)
        db.commit()

        all_advices = {**HEALTHY_LIFE_ADVICES, **MENTAL_HEALTH_ADVICES}

        for category_advices in all_advices.values():
            for _, key in category_advices:
                existing = db.query(UserAdvice).filter(
                    UserAdvice.user_id == user.id,
                    UserAdvice.advice_key == key
                ).first()

                if not existing:
                    db.add(UserAdvice(
                        user_id=user.id,
                        advice_key=key,
                        is_read=False
                    ))
        db.commit()

    await state.set_state(AdviceState.in_menu)
    await msg.answer(
        get_menu_text("welcome"),
        reply_markup=main_menu_kb(db, user.id, msg.from_user.id)  # Передаем tg_id
    )
    db.close()


# Также нужно обновить другие обработчики, где используется main_menu_kb:
@dp.callback_query(F.data == "back_main")
async def back_to_main(call: types.CallbackQuery, state: FSMContext):
    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    await call.message.delete()
    await state.set_state(AdviceState.in_menu)
    await call.message.answer(
        get_menu_text("welcome"),
        reply_markup=main_menu_kb(db, user.id, call.from_user.id)  # Передаем tg_id
    )
    db.close()


@dp.callback_query(F.data == "subscribe_confirm")
async def subscribe_confirm(call: types.CallbackQuery, state: FSMContext):
    """Подтверждение подписки"""
    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    if user:
        user.subscribed = True
        db.commit()

        await call.message.answer(
            "🎉 Вы успешно подписались на рассылку!\n\n"
            "Вот ваш первый совет:",
            parse_mode="Markdown"
        )

        # Создаем новую сессию для получения сообщения
        db_message = SessionLocal()
        mailing_system = WeightedMailingSystem(db_message)
        selected_message = mailing_system.select_message()

        if selected_message:
            await call.message.answer(
                selected_message.text,
                parse_mode="Markdown"
            )

        db_message.close()

    await call.message.delete()
    await call.message.answer(
        get_menu_text("welcome"),
        reply_markup=main_menu_kb(db, user.id, call.from_user.id)  # Передаем tg_id
    )
    db.close()


@dp.callback_query(F.data == "unsubscribe_confirm")
async def unsubscribe_confirm(call: types.CallbackQuery, state: FSMContext):
    """Подтверждение отписки"""
    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    if user:
        user.subscribed = False
        db.commit()

        await call.answer("Вы отписались от рассылки", show_alert=True)

    await call.message.delete()
    await call.message.answer(
        get_menu_text("welcome"),
        reply_markup=main_menu_kb(db, user.id, call.from_user.id)  # Передаем tg_id
    )
    db.close()





# ========== ПЛАНИРОВЩИК РАССЫЛКИ ==========
async def send_daily_mailing():
    """Отправляет ежедневную рассылку всем подписанным пользователям"""
    bot = Bot(BOT_TOKEN)
    db = SessionLocal()

    try:
        mailing_system = WeightedMailingSystem(db)
        selected_message = mailing_system.select_message()

        if not selected_message:
            return

        subscribed_users = db.query(User).filter(User.subscribed == True).all()

        for user in subscribed_users:
            try:
                await bot.send_message(
                    chat_id=user.tg_id,
                    text=f"🌟 **Совет дня**\n\n{selected_message.text}",
                )
                await asyncio.sleep(0.1)
            except Exception:
                continue

    except Exception as e:
        print(f"Ошибка в рассылке: {e}")
    finally:
        await bot.session.close()
        db.close()


async def schedule_mailing():
    """Планировщик для ежедневной рассылки в 10:00"""
    while True:
        now = datetime.now(timezone.utc)

        if now.hour == 10 and now.minute == 0:
            await send_daily_mailing()
            await asyncio.sleep(61 * 60)
        else:
            await asyncio.sleep(60)





@dp.message(CommandStart())
async def start(msg: types.Message, state: FSMContext):
    db = SessionLocal()

    user = db.query(User).filter(User.tg_id == msg.from_user.id).first()
    if not user:
        user = User(tg_id=msg.from_user.id, subscribed=False)
        db.add(user)
        db.commit()

        all_advices = {**HEALTHY_LIFE_ADVICES, **MENTAL_HEALTH_ADVICES}

        for category_advices in all_advices.values():
            for _, key in category_advices:
                existing = db.query(UserAdvice).filter(
                    UserAdvice.user_id == user.id,
                    UserAdvice.advice_key == key
                ).first()

                if not existing:
                    db.add(UserAdvice(
                        user_id=user.id,
                        advice_key=key,
                        is_read=False
                    ))
        db.commit()

    await state.set_state(AdviceState.in_menu)
    await msg.answer(
        get_menu_text("welcome"),
        reply_markup=main_menu_kb(db, user.id)
    )
    db.close()


class AdminAuth(StatesGroup):
    waiting_code = State()

@dp.message(Command("mailing_stats"))
async def mailing_stats(msg: types.Message):
    """Показать статистику системы рассылки"""
    db = SessionLocal()
    mailing_system = WeightedMailingSystem(db)

    stats = mailing_system.get_statistics()
    messages_details = mailing_system.get_message_details()

    response = "📊 **Статистика системы рассылки**\n\n"
    response += f"• Всего сообщений: {stats['total_messages']}\n"
    response += f"• Активных сообщений: {stats['active_messages']}\n"
    response += f"• Всего отправок: {stats['total_sends']}\n"
    response += f"• Средний вес: {stats['average_weight']:.2f}\n\n"

    response += "**Детали по сообщениям:**\n"
    for msg_detail in messages_details[:10]:
        status = "✅" if msg_detail['is_active'] else "❌"
        response += f"{status} ID{msg_detail['id']}: вес={msg_detail['weight']}, отправок={msg_detail['send_count']}, последний раз: {msg_detail['last_sent']}\n"

    if len(messages_details) > 10:
        response += f"\n... и еще {len(messages_details) - 10} сообщений"

    await msg.answer(response, parse_mode="Markdown")
    db.close()


@dp.message(Command("debug_messages"))
async def debug_messages(msg: types.Message):
    """Показать все сообщения для отладки"""
    db = SessionLocal()
    mailing_system = WeightedMailingSystem(db)

    messages = mailing_system.get_message_details()

    if not messages:
        await msg.answer("📭 Нет сообщений в базе")
        db.close()
        return

    response = "📋 **Все сообщения для рассылки:**\n\n"

    for msg_detail in messages:
        status = "✅" if msg_detail['is_active'] else "❌"
        response += f"{status} **ID{msg_detail['id']}**\n"
        response += f"Вес: {msg_detail['weight']:.2f}\n"
        response += f"Отправок: {msg_detail['send_count']}\n"
        response += f"Последний раз: {msg_detail['last_sent']}\n"

        if msg_detail['days_since_last'] is not None:
            response += f"Дней с последней отправки: {msg_detail['days_since_last']}\n"

        # Показываем полный текст сообщения
        full_text = mailing_system.get_message_text(msg_detail['id'])
        if full_text:
            # Обрезаем длинный текст
            preview = full_text[:150] + "..." if len(full_text) > 150 else full_text
            response += f"Текст: {preview}\n"

        response += "─" * 30 + "\n"
# Статистика
    stats = mailing_system.get_statistics()
    response += f"\n📊 **Статистика:**\n"
    response += f"• Всего сообщений: {stats['total_messages']}\n"
    response += f"• Активных: {stats['active_messages']}\n"
    response += f"• Всего отправок: {stats['total_sends']}\n"
    response += f"• Средний вес: {stats['average_weight']:.2f}\n"

    if len(response) > 4000:
        # Разбиваем на части если сообщение слишком длинное
        parts = [response[i:i + 4000] for i in range(0, len(response), 4000)]
        for part in parts:
            await msg.answer(part, parse_mode="Markdown")
    else:
        await msg.answer(response, parse_mode="Markdown")

    db.close()


# Добавьте эту команду после других административных команд
@dp.message(Command("create_psycho_code"))
async def create_psycho_code(msg: types.Message):
    """Создает новый код для регистрации психологов (только для админов)"""
    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == msg.from_user.id).first()

    if not user or not user.is_admin:
        await msg.answer("❌ Эта команда доступна только администраторам")
        db.close()
        return

    # Генерируем случайный код
    import secrets
    code = secrets.token_hex(4).upper()  # 8 символов в верхнем регистре

    # Сохраняем код в базе
    psycho_code = PsychologistCode(code=code, is_used=False)
    db.add(psycho_code)
    db.commit()

    await msg.answer(
        f"✅ Создан новый код для психолога:\n\n"
        f"🔑 **{code}**\n\n"
        f"Для регистрации используйте команду:\n"
        f"`/psycho_register {code}`"
    )
    db.close()


@dp.message(Command("list_psycho_codes"))
async def list_psycho_codes(msg: types.Message):
    """Показывает все коды психологов (только для админов)"""
    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == msg.from_user.id).first()

    if not user or not user.is_admin:
        await msg.answer("❌ Эта команда доступна только администраторам")
        db.close()
        return

    codes = db.query(PsychologistCode).all()

    if not codes:
        await msg.answer("📭 Нет созданных кодов")
        db.close()
        return

    text = "🔑 **Коды для регистрации психологов:**\n\n"
    for code in codes:
        status = "✅ Использован" if code.is_used else "🆓 Свободен"
        text += f"• **{code.code}** — {status}\n"

    await msg.answer(text, parse_mode="Markdown")
    db.close()

@dp.message(Command("test_mailing"))
async def test_mailing(msg: types.Message):
    db = SessionLocal()
    mailing_system = WeightedMailingSystem(db)

    try:
        selected_message = mailing_system.select_message()

        if not selected_message:
            await msg.answer("❌ Нет сообщений для рассылки")
            return

        response = (
            "📨 Тестовая рассылка\n\n"
            f"ID: {selected_message.id}\n"
            f"Вес: {selected_message.weight:.2f}\n"
            f"Отправок: {selected_message.send_count}\n\n"
            f"{selected_message.text}"
        )

        await msg.answer(response)  # ⬅ БЕЗ parse_mode

    except Exception as e:
        await msg.answer(f"❌ Ошибка: {e}")

    finally:
        db.close()


@dp.message(Command("reset_weights"))
async def reset_weights(msg: types.Message):
    """Сбросить все веса"""
    db = SessionLocal()
    mailing_system = WeightedMailingSystem(db)

    mailing_system.reset_all_weights(50.0)

    await msg.answer("✅ Веса всех сообщений сброшены к значению 50.0")
    db.close()


@dp.message(Command("add_message"))
async def add_message_cmd(msg: types.Message):
    """Добавить новое сообщение в систему рассылки"""
    text = msg.text.replace('/add_message', '').strip()

    if not text:
        await msg.answer("❌ Использование: /add_message Текст сообщения")
        return

    db = SessionLocal()
    mailing_system = WeightedMailingSystem(db)

    new_message = mailing_system.add_message(text)

    response = f"✅ Добавлено новое сообщение:\n"
    response += f"ID: {new_message.id}\n"
    response += f"Вес: {new_message.weight}\n\n"
    response += f"Текст: {text[:100]}..."

    await msg.answer(response)
    db.close()


@dp.message(Command("set_weight"))
async def set_weight_cmd(msg: types.Message):
    """Установить вес сообщения вручную"""
    args = msg.text.replace('/set_weight', '').strip().split()

    if len(args) != 2:
        await msg.answer("❌ Использование: /set_weight ID_сообщения новый_вес")
        return

    try:
        message_id = int(args[0])
        new_weight = float(args[1])
    except ValueError:
        await msg.answer("❌ Неверный формат. ID должно быть целым числом, вес - дробным")
        return

    db = SessionLocal()
    mailing_system = WeightedMailingSystem(db)

    success = mailing_system.set_message_weight(message_id, new_weight)

    if success:
        await msg.answer(f"✅ Вес сообщения {message_id} установлен в {new_weight}")
    else:
        await msg.answer(f"❌ Сообщение с ID={message_id} не найдено")

    db.close()


@dp.callback_query(F.data == "subscribe_info")
async def subscribe_info(call: types.CallbackQuery, state: FSMContext):
    """Показывает информацию о подписке"""
    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    subscribe_text = """📬 **Ежедневная рассылка советов**

Подпишитесь на ежедневную рассылку полезных советов по здоровому образу жизни и психическому здоровью.

• Получайте один совет в день
• Все советы проверены специалистами
• Можно отписаться в любой момент
• Бесплатно и без рекламы

Хотите улучшить свою жизнь каждый день?"""

    await call.message.delete()
    await call.message.answer(
        subscribe_text,
        reply_markup=subscribe_info_kb(db, user.id),
        parse_mode="Markdown"
    )
    db.close()


@dp.callback_query(F.data == "subscribe_confirm")
async def subscribe_confirm(call: types.CallbackQuery, state: FSMContext):
    """Подтверждение подписки"""
    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    if user:
        user.subscribed = True
        db.commit()

        await call.message.answer(
            "🎉 Вы успешно подписались на рассылку!\n\n"
            "Вот ваш первый совет:",
            parse_mode="Markdown"
        )

        # Создаем новую сессию для получения сообщения
        db_message = SessionLocal()
        mailing_system = WeightedMailingSystem(db_message)
        selected_message = mailing_system.select_message()

        if selected_message:
            await call.message.answer(
                selected_message.text,
                parse_mode="Markdown"
            )

        db_message.close()

    await call.message.delete()
    await call.message.answer(
        get_menu_text("welcome"),
        reply_markup=main_menu_kb(db, user.id)
    )
    db.close()


@dp.callback_query(F.data == "unsubscribe_confirm")
async def unsubscribe_confirm(call: types.CallbackQuery, state: FSMContext):
    """Подтверждение отписки"""
    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    if user:
        user.subscribed = False
        db.commit()

        await call.answer("Вы отписались от рассылки", show_alert=True)

    await call.message.delete()
    await call.message.answer(
        get_menu_text("welcome"),
        reply_markup=main_menu_kb(db, user.id)
    )
    db.close()


@dp.callback_query(F.data == "unsubscribe")
async def unsubscribe(call: types.CallbackQuery, state: FSMContext):
    """Показывает окно подтверждения отписки"""
    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    unsubscribe_text = """❌ **Отписаться от рассылки**

Вы уверены, что хотите отписаться от ежедневной рассылки советов?

Вы перестанете получать полезные советы по улучшению качества жизни.

Вы можете снова подписаться в любое время."""

    await call.message.delete()

    if user and user.subscribed:
        buttons = [
            [InlineKeyboardButton(text="✅Да, отписаться", callback_data="unsubscribe_confirm")],
            [InlineKeyboardButton(text="⬅️Нет, остаться", callback_data="back_main")]
        ]
    else:
        buttons = [
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")]
        ]

    await call.message.answer(
        unsubscribe_text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="Markdown"
    )
    db.close()


@dp.callback_query(F.data == "menu_healthy_life")
async def open_healthy_categories(call: types.CallbackQuery, state: FSMContext):
    await call.message.delete()
    await state.set_state(AdviceState.in_category)
    await state.update_data(main_category="healthy_life")

    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    await call.message.answer(
        "Выберите категорию здорового образа жизни:",
        reply_markup=healthy_life_categories_kb(db, user.id)
    )
    db.close()


@dp.callback_query(F.data == "menu_mental_health")
async def open_mental_categories(call: types.CallbackQuery, state: FSMContext):
    await call.message.delete()
    await state.set_state(AdviceState.in_category)
    await state.update_data(main_category="mental_health")

    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    await call.message.answer(
        "Выберите категорию психического здоровья:",
        reply_markup=mental_health_categories_kb(db, user.id)
    )
    db.close()


@dp.callback_query(F.data.startswith("cat_"))
async def open_category(call: types.CallbackQuery, state: FSMContext):
    category = call.data.replace("cat_", "")
    await state.update_data(category=category)

    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    await call.message.delete()
    await call.message.answer(
        get_menu_text("choose_advice"),
        reply_markup=advice_list_kb(db, user.id, category)
    )
    db.close()


@dp.callback_query(F.data.startswith("advice_"))
async def open_advice(call: types.CallbackQuery, state: FSMContext):
    advice_key = call.data.replace("advice_", "")
    await state.update_data(advice=advice_key)

    await call.message.delete()
    await state.set_state(AdviceState.reading)

    # Получаем текст совета
    advice_text = get_advice_text(advice_key)

    await call.message.answer(
        advice_text,
        reply_markup=advice_confirm_kb(advice_key),
        parse_mode="Markdown"
    )


@dp.callback_query(F.data.startswith("confirm_"))
async def confirm(call: types.CallbackQuery, state: FSMContext):
    advice_key = call.data.replace("confirm_", "")
    data = await state.get_data()
    category = data["category"]

    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    advice = db.query(UserAdvice).filter(
        UserAdvice.user_id == user.id,
        UserAdvice.advice_key == advice_key
    ).first()

    if not advice:
        advice = UserAdvice(
            user_id=user.id,
            advice_key=advice_key,
            is_read=True
        )
        db.add(advice)
    else:
        advice.is_read = True

    db.commit()

    await call.message.delete()
    await call.message.answer(
        get_menu_text("choose_advice"),
        reply_markup=advice_list_kb(db, user.id, category)
    )
    db.close()


@dp.callback_query(F.data == "back_main")
async def back_to_main(call: types.CallbackQuery, state: FSMContext):
    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    await call.message.delete()
    await state.set_state(AdviceState.in_menu)
    await call.message.answer(
        get_menu_text("welcome"),
        reply_markup=main_menu_kb(db, user.id)
    )
    db.close()


@dp.callback_query(F.data == "back_healthy")
async def back_to_healthy(call: types.CallbackQuery, state: FSMContext):
    await call.message.delete()
    await state.set_state(AdviceState.in_category)

    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    await call.message.answer(
        "Выберите категорию здорового образа жизни:",
        reply_markup=healthy_life_categories_kb(db, user.id)
    )
    db.close()


@dp.callback_query(F.data == "back_mental")
async def back_to_mental(call: types.CallbackQuery, state: FSMContext):
    await call.message.delete()
    await state.set_state(AdviceState.in_category)

    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == call.from_user.id).first()

    await call.message.answer(
        "Выберите категорию психического здоровья:",
        reply_markup=mental_health_categories_kb(db, user.id)
    )
    db.close()

@dp.message(Command("admin"))
async def admin_login(msg: types.Message, state: FSMContext):
    await state.set_state(AdminAuth.waiting_code)
    await msg.answer("Введите код администратора:")

@dp.message(AdminAuth.waiting_code)
async def admin_check_code(msg: types.Message, state: FSMContext):
    if msg.text != ADMIN_CODE:
        await msg.answer("❌ Неверный код")
        return

    db = SessionLocal()
    user = db.query(User).filter(User.tg_id == msg.from_user.id).first()

    if user:
        user.is_admin = True
        db.commit()

    db.close()
    await state.clear()
    await msg.answer("✅ Вы вошли в админ-режим")



@dp.callback_query(F.data == "back_advice_list")
async def back_to_advice_list(call: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    category = data.get("category")

    if category:
        db = SessionLocal()
        user = db.query(User).filter(User.tg_id == call.from_user.id).first()

        await call.message.delete()
        await call.message.answer(
            get_menu_text("choose_advice"),
            reply_markup=advice_list_kb(db, user.id, category)
        )
        db.close()
    else:
        await back_to_main(call, state)

@dp.message(Command("psycho_register"))  # Вместо @router.message
async def psycho_register(msg: types.Message, state: FSMContext):
    args = msg.text.split()
    if len(args) != 2:
        await msg.answer("Использование: /psycho_register <код>")
        return

    code = args[1]
    db = SessionLocal()

    db_code = db.query(PsychologistCode).filter_by(code=code, is_used=False).first()
    if not db_code:
        await msg.answer("Неверный или уже использованный код.")
        db.close()
        return

    create_user_if_not_exists(db, msg.from_user.id)
    await state.update_data(code_id=db_code.id)
    await state.set_state(PsychologistRegisterFSM.waiting_for_name)

    await msg.answer("Введите ваше имя:")
    db.close()

@dp.message(PsychologistRegisterFSM.waiting_for_name)  # Вместо @router.message
async def psycho_register_name(msg: types.Message, state: FSMContext):
    await state.update_data(name=msg.text)
    await state.set_state(PsychologistRegisterFSM.waiting_for_specialization)
    await msg.answer("Введите специализацию:")

@dp.message(PsychologistRegisterFSM.waiting_for_specialization)  # Вместо @router.message
async def psycho_register_specialization(msg: types.Message, state: FSMContext):
    data = await state.get_data()
    db = SessionLocal()

    user = get_user(db, msg.from_user.id)

    psychologist = Psychologist(
        user_id=user.id,
        name=data["name"],
        specialization=msg.text
    )

    db.add(psychologist)

    code = db.query(PsychologistCode).get(data["code_id"])
    code.is_used = True

    db.commit()
    db.close()

    await state.clear()
    await msg.answer("Регистрация психолога завершена. Вы можете использовать специальные команды.")

@dp.message(Command("online"))  # Вместо @router.message
async def psycho_online(msg: types.Message):
    db = SessionLocal()

    psycho = get_psychologist(db, msg.from_user.id)
    if not psycho:
        await msg.answer("Команда доступна только психологам.")
        db.close()
        return

    psycho.is_online = True
    db.commit()
    db.close()

    await msg.answer("Вы теперь онлайн.")

@dp.message(Command("offline"))  # Вместо @router.message
async def psycho_offline(msg: types.Message):
    db = SessionLocal()

    psycho = get_psychologist(db, msg.from_user.id)
    if not psycho:
        await msg.answer("Команда доступна только психологам.")
        db.close()
        return

    psycho.is_online = False
    db.commit()
    db.close()

    await msg.answer("Вы теперь оффлайн.")

@dp.message(Command("helpp"))  # Вместо @router.message
async def psycho_help(msg: types.Message):
    db = SessionLocal()

    if not is_psychologist(db, msg.from_user.id):
        await msg.answer("Команда доступна только психологам.")
        db.close()
        return

    db.close()
    await msg.answer(
        "/online — выйти онлайн\n"
        "/offline — выйти оффлайн\n"
        "/psycho_profile — профиль\n"
    )

@dp.message(Command("psycho_profile"))  # Вместо @router.message
async def psycho_profile(msg: types.Message):
    db = SessionLocal()

    psycho = get_psychologist(db, msg.from_user.id)
    if not psycho:
        await msg.answer("Вы не зарегистрированы как психолог.")
        db.close()
        return

    status = "Онлайн" if psycho.is_online else "Оффлайн"

    await msg.answer(
        f"Имя: {psycho.name}\n"
        f"Специализация: {psycho.specialization}\n"
        f"Статус: {status}"
    )
    db.close()

@dp.message(Command("psycho_list"))  # Вместо @router.message
async def psycho_list(msg: types.Message):
    db = SessionLocal()

    psychos = db.query(Psychologist).filter_by(is_online=True).all()
    if not psychos:
        await msg.answer("Сейчас нет онлайн-психологов.")
        db.close()
        return

    text = "Онлайн-психологи:\n\n"
    for p in psychos:
        text += f"• {p.name} — {p.specialization}\n"

    await msg.answer(text)
    db.close()




async def main():
    """Запускает бота и планировщик одновременно"""
    Base.metadata.create_all(bind=engine)

    bot_task = asyncio.create_task(dp.start_polling(bot))
    scheduler_task = asyncio.create_task(schedule_mailing())

    await asyncio.gather(bot_task, scheduler_task)


if __name__ == "__main__":
    asyncio.run(main())
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command  # Добавили Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from database import SessionLocal, User, UserAdvice, Psychologist  # Добавили Psychologist
from menutext import get_menu_text, get_advice_text, HEALTHY_LIFE_ADVICES, MENTAL_HEALTH_ADVICES
from keyboard_helpers import (
    main_menu_kb, healthy_life_categories_kb, mental_health_categories_kb,
    advice_list_kb, advice_confirm_kb, subscribe_info_kb,
    get_psychologists_keyboard, get_psychologist_detail_keyboard,
    get_psychologist_info, toggle_psychologist_status  # Добавили функции
)
from progress_helpers import calc_progress, get_category_progress, is_category_completed


BOT_TOKEN = "8394464767:AAFIojDs8Gy5U5D31ViTw1BqCWyL38uMhcM"

bot = Bot(BOT_TOKEN)
dp = Dispatcher()

ALL_ADVICES = {**HEALTHY_LIFE_ADVICES, **MENTAL_HEALTH_ADVICES}


class AdviceState(StatesGroup):
    in_menu = State()
    in_category = State()
    reading = State()


@dp.message(CommandStart())
async def start(msg: types.Message, state: FSMContext):
    db = SessionLocal()

    user = db.query(User).filter(User.tg_id == msg.from_user.id).first()
    if not user:
        user = User(tg_id=msg.from_user.id, subscribed=False)
        db.add(user)
        db.commit()

        for category_advices in ALL_ADVICES.values():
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

        from probability_system import WeightedMailingSystem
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


@dp.callback_query(F.data == "psychologists_list")
async def show_psychologists_list(call: types.CallbackQuery, state: FSMContext):
    """Показывает список психологов"""
    await call.message.delete()

    await call.message.answer(
        "👨‍⚕️ *Список психологов*\n\n"
        "Выберите психолога из списка:\n"
        "🟢 - сейчас онлайн\n"
        "🔴 - сейчас оффлайн",
        reply_markup=get_psychologists_keyboard(),
        parse_mode="Markdown"
    )


@dp.callback_query(F.data.startswith("psych_detail_"))
async def show_psychologist_detail(call: types.CallbackQuery, state: FSMContext):
    """Показывает детальную информацию о психологе"""
    psych_id = int(call.data.replace("psych_detail_", ""))

    print(f"📱 Получен запрос на психолога ID: {psych_id}")  # Отладка

    psychologist_info = get_psychologist_info(psych_id)

    if not psychologist_info:
        print(f"❌ Психолог ID {psych_id} не найден")  # Отладка
        await call.answer("Психолог не найден", show_alert=True)
        return

    print(f"✅ Отправляю информацию о психологе ID: {psych_id}")  # Отладка

    await call.message.delete()
    await call.message.answer(
        psychologist_info,
        reply_markup=get_psychologist_detail_keyboard(psych_id),
        parse_mode="Markdown"
    )


@dp.callback_query(F.data.startswith("copy_phone_"))
async def copy_phone_number(call: types.CallbackQuery, state: FSMContext):
    """Копирует номер телефона психолога"""
    psych_id = int(call.data.replace("copy_phone_", ""))

    from database import SessionLocal, Psychologist
    db = SessionLocal()

    try:
        psych = db.query(Psychologist).filter(Psychologist.id == psych_id).first()

        if psych:
            # Показываем alert с номером телефона (в ТГ его можно скопировать)
            await call.answer(
                f"Номер телефона: {psych.phone}\n\n"
                "Нажмите и удерживайте текст, чтобы скопировать",
                show_alert=True
            )
        else:
            await call.answer("Психолог не найден", show_alert=True)

    finally:
        db.close()


@dp.message(Command("auth_psych"))
async def auth_psychologist(message: types.Message):
    """Команда для авторизации психолога и смены статуса"""
    args = message.text.split()

    if len(args) != 2:
        await message.answer(
            "Использование: /auth_psych КОД\n\n"
            "Пример: /auth_psych PSYCH001\n\n"
            "Код выдается каждому психологу индивидуально."
        )
        return

    auth_code = args[1]
    success, result_message = toggle_psychologist_status(auth_code)

    if success:
        await message.answer(result_message)
    else:
        await message.answer(f"❌ {result_message}")


@dp.callback_query(F.data.startswith("psych_detail_"))
async def show_psychologist_detail(call: types.CallbackQuery, state: FSMContext):
    """Показывает детальную информацию о психологе"""
    psych_id = int(call.data.replace("psych_detail_", ""))

    psychologist_info = get_psychologist_info(psych_id)

    if not psychologist_info:
        await call.answer("Психолог не найден", show_alert=True)
        return

    await call.message.delete()
    await call.message.answer(
        psychologist_info,
        reply_markup=get_psychologist_detail_keyboard(psych_id),
        parse_mode="Markdown"
    )


@dp.callback_query(F.data.startswith("copy_phone_"))
async def copy_phone_number(call: types.CallbackQuery, state: FSMContext):
    """Копирует номер телефона психолога"""
    psych_id = int(call.data.replace("copy_phone_", ""))

    from database import SessionLocal, Psychologist
    db = SessionLocal()

    try:
        psych = db.query(Psychologist).filter(Psychologist.id == psych_id).first()

        if psych:
            # Показываем alert с номером телефона (в ТГ его можно скопировать)
            await call.answer(
                f"Номер телефона: {psych.phone}\n\n"
                "Нажмите и удерживайте текст, чтобы скопировать",
                show_alert=True
            )
        else:
            await call.answer("Психолог не найден", show_alert=True)

    finally:
        db.close()


@dp.message(Command("auth_psych"))
async def auth_psychologist(message: types.Message):
    """Команда для авторизации психолога и смены статуса"""
    args = message.text.split()

    if len(args) != 2:
        await message.answer(
            "Использование: /auth_psych КОД\n\n"
            "Пример: /auth_psych PSYCH001\n\n"
            "Код выдается каждому психологу индивидуально."
        )
        return

    auth_code = args[1]
    success, result_message = toggle_psychologist_status(auth_code)

    await message.answer(result_message)


@dp.callback_query(F.data == "psychologists_list")
async def show_psychologists_list(call: types.CallbackQuery, state: FSMContext):
    """Показывает список психологов"""
    await call.message.delete()

    await call.message.answer(
        "👨‍⚕️ *Список психологов*\n\n"
        "Выберите психолога из списка:\n"
        "🟢 - сейчас онлайн\n"
        "🔴 - сейчас оффлайн",
        reply_markup=get_psychologists_keyboard(),
        parse_mode="Markdown"
    )


@dp.callback_query(F.data.startswith("psych_detail_"))
async def show_psychologist_detail(call: types.CallbackQuery, state: FSMContext):
    """Показывает детальную информацию о психологе"""
    psych_id = int(call.data.replace("psych_detail_", ""))

    print(f"📱 Получен запрос на психолога ID: {psych_id}")  # Отладка

    psychologist_info = get_psychologist_info(psych_id)

    if not psychologist_info:
        print(f"❌ Психолог ID {psych_id} не найден")  # Отладка
        await call.answer("Психолог не найден", show_alert=True)
        return

    print(f"✅ Отправляю информацию о психологе ID: {psych_id}")  # Отладка

    await call.message.delete()
    await call.message.answer(
        psychologist_info,
        reply_markup=get_psychologist_detail_keyboard(psych_id),
        parse_mode="Markdown"
    )


@dp.callback_query(F.data.startswith("copy_phone_"))
async def copy_phone_number(call: types.CallbackQuery, state: FSMContext):
    """Копирует номер телефона психолога"""
    psych_id = int(call.data.replace("copy_phone_", ""))

    db = SessionLocal()

    try:
        psych = db.query(Psychologist).filter(Psychologist.id == psych_id).first()

        if psych:
            # Показываем alert с номером телефона (в ТГ его можно скопировать)
            await call.answer(
                f"Номер телефона: {psych.phone}\n\n"
                "Нажмите и удерживайте текст, чтобы скопировать",
                show_alert=True
            )
        else:
            await call.answer("Психолог не найден", show_alert=True)

    finally:
        db.close()


@dp.message(Command("auth_psych"))
async def auth_psychologist(message: types.Message):
    """Команда для авторизации психолога и смены статуса"""
    args = message.text.split()

    if len(args) != 2:
        await message.answer(
            "Использование: /auth_psych КОД\n\n"
            "Пример: /auth_psych PSYCH001\n\n"
            "Код выдается каждому психологу индивидуально."
        )
        return

    auth_code = args[1]

    # Используем функцию из keyboard_helpers
    success, result_message = toggle_psychologist_status(auth_code)

    if success:
        await message.answer(result_message)
    else:
        await message.answer(f"❌ {result_message}")


if __name__ == "__main__":
    import asyncio
    from database import init_db

    init_db()
    asyncio.run(dp.start_polling(bot))
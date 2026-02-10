from aiogram import types
from aiogram.filters import Command
from aiogram import Router

from database import SessionLocal
from probability_system import WeightedMailingSystem

router = Router()

@router.message(Command("mailing_stats"))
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


@router.message(Command("debug_messages"))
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

        full_text = mailing_system.get_message_text(msg_detail['id'])
        if full_text:
            preview = full_text[:150] + "..." if len(full_text) > 150 else full_text
            response += f"Текст: {preview}\n"

        response += "─" * 30 + "\n"

    stats = mailing_system.get_statistics()
    response += f"\n📊 **Статистика:**\n"
    response += f"• Всего сообщений: {stats['total_messages']}\n"
    response += f"• Активных: {stats['active_messages']}\n"
    response += f"• Всего отправок: {stats['total_sends']}\n"
    response += f"• Средний вес: {stats['average_weight']:.2f}\n"

    if len(response) > 4000:
        parts = [response[i:i + 4000] for i in range(0, len(response), 4000)]
        for part in parts:
            await msg.answer(part, parse_mode="Markdown")
    else:
        await msg.answer(response, parse_mode="Markdown")

    db.close()


@router.message(Command("test_mailing"))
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

        await msg.answer(response)

    except Exception as e:
        await msg.answer(f"❌ Ошибка: {e}")

    finally:
        db.close()


@router.message(Command("reset_weights"))
async def reset_weights(msg: types.Message):
    """Сбросить все веса"""
    db = SessionLocal()
    mailing_system = WeightedMailingSystem(db)

    mailing_system.reset_all_weights(50.0)

    await msg.answer("✅ Веса всех сообщений сброшены к значению 50.0")
    db.close()


@router.message(Command("add_message"))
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


@router.message(Command("set_weight"))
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


def register_admin_handlers(dp):
    """Регистрирует админские команды в диспетчер"""
    dp.include_router(router)
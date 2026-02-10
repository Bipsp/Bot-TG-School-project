# mailing_scheduler.py
import asyncio
from datetime import datetime
from aiogram import Bot
from database import MailingMessage, Base, engine
from weighted_mailing import WeightedMailingSystem

BOT_TOKEN = "8394464767:AAFIojDs8Gy5U5D31ViTw1BqCWyL38uMhcM"


async def send_daily_mailing():
    """Отправляет ежедневную рассылку всем подписанным пользователям"""
    bot = Bot(BOT_TOKEN)
    db = SessionLocal()

    try:
        # Инициализируем систему взвешенного выбора
        mailing_system = WeightedMailingSystem(db)

        # Выбираем сообщение по взвешенной вероятности
        selected_message = mailing_system.select_message()

        if not selected_message:
            print(f"[{datetime.now()}] Не удалось выбрать сообщение для рассылки")
            return

        # Получаем всех подписанных пользователей
        subscribed_users = db.query(User).filter(User.subscribed == True).all()

        print(
            f"[{datetime.now()}] Начинаю рассылку сообщения ID={selected_message.id} для {len(subscribed_users)} пользователей...")
        print(f"Текст: {selected_message.text[:50]}...")
        print(f"Статистика: вес={selected_message.weight:.2f}, отправок={selected_message.send_count}")

        successful_sends = 0
        failed_sends = 0

        for user in subscribed_users:
            try:
                await bot.send_message(
                    chat_id=user.tg_id,
                    text=f"🌟 **Совет дня**\n\n{selected_message.text}",
                    parse_mode="Markdown"
                )
                successful_sends += 1

                # Пауза между отправками, чтобы не получить ограничение от Telegram
                await asyncio.sleep(0.1)

            except Exception as e:
                print(f"  ✗ Ошибка отправки пользователю {user.tg_id}: {e}")
                failed_sends += 1

        print(f"[{datetime.now()}] Рассылка завершена!")
        print(f"Успешно: {successful_sends}, Ошибок: {failed_sends}")

        # Логируем статистику после рассылки
        stats = mailing_system.get_statistics()
        print(f"Общая статистика: {stats['total_messages']} сообщений, {stats['total_sends']} отправок")

    except Exception as e:
        print(f"[{datetime.now()}] Ошибка в рассылке: {e}")

    finally:
        await bot.session.close()
        db.close()


async def schedule_mailing():
    """Планировщик для ежедневной рассылки в 10:00"""
    print("Запущен планировщик рассылки с взвешенной системой выбора...")
    print("Рассылка будет отправляться каждый день в 10:00")

    while True:
        now = datetime.now()

        # Проверяем, 10:00 ли сейчас (можно настроить любое время)
        if now.hour == 10 and now.minute == 0:
            await send_daily_mailing()
            # Ждем 61 минуту, чтобы не отправить дважды в течение часа
            await asyncio.sleep(61 * 60)
        else:
            # Ждем 1 минуту и проверяем снова
            await asyncio.sleep(60)


if __name__ == "__main__":
    asyncio.run(schedule_mailing())
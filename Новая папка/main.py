import asyncio
from aiogram import Bot

from database import init_db
from psycho_bot import dp as psycho_dp
from admin_commands import register_admin_handlers
from mailing_scheduler import schedule_mailing

# Добавьте токен вашего бота
BOT_TOKEN = "8394464767:AAFIojDs8Gy5U5D31ViTw1BqCWyL38uMhcM"  # или импортируйте из config.py


async def main():
    """Запускает бота и планировщик одновременно"""
    # Инициализируем базу данных
    init_db()  # РАСКОММЕНТИРУЙТЕ ЭТУ СТРОКУ!

    # Регистрируем админские команды прямо в диспетчер
    register_admin_handlers(psycho_dp)

    # Создаем экземпляр бота
    bot = Bot(token=BOT_TOKEN)

    # Запускаем бота и планировщик
    bot_task = asyncio.create_task(psycho_dp.start_polling(bot))
    scheduler_task = asyncio.create_task(schedule_mailing())

    await asyncio.gather(bot_task, scheduler_task)


if __name__ == "__main__":
    asyncio.run(main())
#!/usr/bin/env python3
"""
Запускной файл для бота и планировщика рассылки
"""
import asyncio
import sys
from database import engine, Base
from bot import main as run_bot
from mailing_scheduler import schedule_mailing

async def run_all():
    """Запускает бота и планировщик одновременно"""
    print("🚀 Запуск системы поддержки психического здоровья...")
    
    # Создаем таблицы если их нет
    Base.metadata.create_all(bind=engine)
    print("✅ База данных инициализирована")
    
    # Запускаем бота и планировщик параллельно
    bot_task = asyncio.create_task(run_bot())
    scheduler_task = asyncio.create_task(schedule_mailing())
    
    # Ожидаем завершения любого из процессов
    await asyncio.gather(bot_task, scheduler_task)

if __name__ == "__main__":
    try:
        asyncio.run(run_all())
    except KeyboardInterrupt:
        print("\n👋 Программа остановлена пользователем")
        sys.exit(0)
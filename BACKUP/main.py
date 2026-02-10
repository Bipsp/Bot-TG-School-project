#!/usr/bin/env python3
"""
Главный файл для запуска всей системы
"""
import asyncio
import sys
import logging

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def main():
    """Главная функция запуска"""
    print("=" * 50)
    print("🚀 Система поддержки психического здоровья")
    print("=" * 50)
    print("\nВыберите режим запуска:")
    print("1. Запустить только бота")
    print("2. Запустить только планировщик рассылки")
    print("3. Запустить всё вместе")
    print("4. Выход")
    
    choice = input("\nВаш выбор (1-4): ").strip()
    
    if choice == "1":
        print("\n▶️ Запуск бота...")
        from bot import run_bot
        await run_bot()
        
    elif choice == "2":
        print("\n▶️ Запуск планировщика рассылки...")
        from mailing_scheduler import schedule_mailing
        await schedule_mailing()
        
    elif choice == "3":
        print("\n▶️ Запуск всей системы...")
        from database import engine, Base
        Base.metadata.create_all(bind=engine)
        
        from bot import run_bot
        from mailing_scheduler import schedule_mailing
        
        bot_task = asyncio.create_task(run_bot())
        scheduler_task = asyncio.create_task(schedule_mailing())
        
        await asyncio.gather(bot_task, scheduler_task)
        
    elif choice == "4":
        print("\n👋 Выход...")
        sys.exit(0)
        
    else:
        print("\n❌ Неверный выбор")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 Программа остановлена пользователем")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Ошибка при запуске: {e}")
        sys.exit(1)
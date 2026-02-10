# init_mailing_db.py
import asyncio
from database import engine, SessionLocal
from models import Base, MailingMessage
from weighted_mailing import WeightedMailingSystem

async def initialize_mailing_system():
    """Инициализация системы рассылки"""
    print("Инициализация системы взвешенной рассылки...")
    
    # Создаем таблицы
    Base.metadata.create_all(bind=engine)
    print("Таблицы созданы")
    
    # Инициализируем систему (загрузит сообщения если таблица пуста)
    db = SessionLocal()
    mailing_system = WeightedMailingSystem(db)
    
    # Проверяем статистику
    stats = mailing_system.get_statistics()
    print(f"Статистика после инициализации:")
    print(f"• Сообщений: {stats['total_messages']}")
    print(f"• Активных: {stats['active_messages']}")
    
    db.close()
    print("Инициализация завершена!")

if __name__ == "__main__":
    asyncio.run(initialize_mailing_system())
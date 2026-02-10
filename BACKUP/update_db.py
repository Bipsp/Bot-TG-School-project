# update_db.py
# Скрипт для обновления базы данных

import asyncio
from aiogram import Bot, Dispatcher
from database import engine, SessionLocal
from models import Base, User, UserAdvice

BOT_TOKEN = "8394464767:AAFIojDs8Gy5U5D31ViTw1BqCWyL38uMhcM"

async def update_database():
    """Обновляет структуру базы данных"""
    print("Обновление структуры базы данных...")
    
    # Удаляем все таблицы
    print("Удаление старых таблиц...")
    Base.metadata.drop_all(bind=engine)
    
    # Создаем новые таблицы с обновленной структурой
    print("Создание новых таблиц...")
    Base.metadata.create_all(bind=engine)
    
    print("База данных успешно обновлена!")
    print("Новая структура:")
    print("- users: id, tg_id, subscribed (boolean), created_at")
    print("- user_advice: id, user_id, advice_key, is_read")

if __name__ == "__main__":
    asyncio.run(update_database())
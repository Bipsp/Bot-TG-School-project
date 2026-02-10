"""
Принудительная инициализация психологов
"""
from database import Base, engine, SessionLocal, Psychologist
from sqlalchemy import inspect

# Удаляем таблицу психологов если она существует
inspector = inspect(engine)
if 'psychologists' in inspector.get_table_names():
    Psychologist.__table__.drop(engine)
    print("🗑️ Удалена старая таблица psychologists")

# Создаем таблицу заново
Base.metadata.create_all(bind=engine)
print("✅ Создана новая таблица psychologists")

# Добавляем психологов
psychologists_data = [
    {
        "full_name": "Иванова Анна Сергеевна",
        "specialization": "Когнитивно-поведенческая терапия, тревожность",
        "phone": "+7 (999) 123-45-67",
        "tg_username": "anna_psychologist",
        "auth_code": "PSYCH001"
    },
    {
        "full_name": "Петров Максим Андреевич",
        "specialization": "Семейная психология, кризисные состояния",
        "phone": "+7 (999) 987-65-43",
        "tg_username": "maxim_psycho",
        "auth_code": "PSYCH002"
    },
    {
        "full_name": "Сидорова Екатерина Владимировна",
        "specialization": "Детская психология, работа с подростками",
        "phone": "+7 (999) 555-12-34",
        "tg_username": "ekaterina_psy",
        "auth_code": "PSYCH003"
    },
    {
        "full_name": "Козлов Дмитрий Игоревич",
        "specialization": "Профессиональное выгорание, стресс-менеджмент",
        "phone": "+7 (999) 777-88-99",
        "tg_username": "dmitry_psychohelp",
        "auth_code": "PSYCH004"
    },
]

db = SessionLocal()
try:
    for data in psychologists_data:
        psychologist = Psychologist(
            full_name=data["full_name"],
            specialization=data["specialization"],
            phone=data["phone"],
            tg_username=data["tg_username"],
            auth_code=data["auth_code"],
            status="offline"
        )
        db.add(psychologist)
    
    db.commit()
    print(f"✅ Добавлено {len(psychologists_data)} психологов")
    
    # Проверяем
    count = db.query(Psychologist).count()
    print(f"✅ В базе теперь {count} психологов")
    
except Exception as e:
    print(f"❌ Ошибка: {e}")
    db.rollback()
    
finally:
    db.close()

print("\n✅ Инициализация завершена!")
print("\nДля проверки запустите:")
print("python test_psychologists.py")
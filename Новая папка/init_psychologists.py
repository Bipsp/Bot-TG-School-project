"""
Скрипт для инициализации базы данных с психологами
"""
from database import init_db, SessionLocal, Psychologist, Base, engine
from sqlalchemy import text

# Данные психологов
PSYCHOLOGISTS_DATA = [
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


def add_psychologists_to_db():
    """Добавляет психологов в базу данных"""
    db = SessionLocal()
    
    try:
        # Проверяем, есть ли уже психологи в базе
        existing_count = db.query(Psychologist).count()
        
        if existing_count == 0:
            for psych_data in PSYCHOLOGISTS_DATA:
                psychologist = Psychologist(
                    full_name=psych_data["full_name"],
                    specialization=psych_data["specialization"],
                    phone=psych_data["phone"],
                    tg_username=psych_data["tg_username"],
                    auth_code=psych_data["auth_code"],
                    status="offline"  # По умолчанию оффлайн
                )
                db.add(psychologist)
            
            db.commit()
            print(f"✅ Добавлено {len(PSYCHOLOGISTS_DATA)} психологов в базу данных")
        else:
            print(f"ℹ️ В базе уже есть {existing_count} психологов")
    
    except Exception as e:
        print(f"❌ Ошибка при добавлении психологов: {e}")
        db.rollback()
    
    finally:
        db.close()


def show_psychologists():
    """Показывает всех психологов в базе"""
    db = SessionLocal()
    
    try:
        psychologists = db.query(Psychologist).all()
        
        print("\n" + "="*50)
        print("Список психологов в базе:")
        print("="*50)
        
        for psych in psychologists:
            status = "🟢 ONLINE" if psych.status == "online" else "🔴 OFFLINE"
            print(f"\nID: {psych.id}")
            print(f"Имя: {psych.full_name}")
            print(f"Специализация: {psych.specialization}")
            print(f"Телефон: {psych.phone}")
            print(f"Telegram: @{psych.tg_username}")
            print(f"Статус: {status}")
            print(f"Код авторизации: {psych.auth_code}")
            print("-"*40)
        
        print(f"\nВсего психологов: {len(psychologists)}")
    
    finally:
        db.close()


if __name__ == "__main__":
    print("🔄 Инициализация базы данных...")
    
    # Создаем все таблицы
    Base.metadata.create_all(bind=engine)
    
    print("📝 Добавление психологов в базу...")
    add_psychologists_to_db()
    
    print("\n📋 Показать список психологов? (д/н)")
    answer = input().strip().lower()
    
    if answer in ['д', 'да', 'y', 'yes']:
        show_psychologists()
    
    print("\n✅ Готово!")
    print("\n🆘 Справка:")
    print("• Психологи добавлены в базу данных")
    print("• Коды авторизации:")
    for psych in PSYCHOLOGISTS_DATA:
        print(f"  - {psych['full_name']}: {psych['auth_code']}")
    print("\n• Психолог может изменить статус командой: /auth_psych КОД")
    print("• Например: /auth_psych PSYCH001")
"""
Файл с данными психологов (вручную заполняемый)
Формат:
1) ФИО
2) Специализация
3) Номер телефона
4) Telegram username
5) Код для авторизации (уникальный)
"""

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
    from database import SessionLocal, Psychologist
    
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
            print(f"Добавлено {len(PSYCHOLOGISTS_DATA)} психологов в базу данных")
        else:
            print(f"В базе уже есть {existing_count} психологов")
    
    except Exception as e:
        print(f"Ошибка при добавлении психологов: {e}")
        db.rollback()
    
    finally:
        db.close()


if __name__ == "__main__":
    # Инициализируем базу и добавляем психологов
    from database import init_db
    init_db()
    add_psychologists_to_db()
    print("Инициализация психологов завершена")
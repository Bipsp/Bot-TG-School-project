"""
Скрипт для проверки психологов в базе данных
"""
from database import SessionLocal, Psychologist

db = SessionLocal()

try:
    psychologists = db.query(Psychologist).all()
    
    print("="*60)
    print("Психологи в базе данных:")
    print("="*60)
    
    if not psychologists:
        print("❌ Психологи не найдены в базе данных!")
        print("\nЗапустите команду:")
        print("python init_psychologists.py")
    else:
        for psych in psychologists:
            status = "🟢 ONLINE" if psych.status == "online" else "🔴 OFFLINE"
            print(f"\nID: {psych.id}")
            print(f"Имя: {psych.full_name}")
            print(f"Код: {psych.auth_code}")
            print(f"Статус: {status}")
            print(f"Телефон: {psych.phone}")
            print(f"Telegram: @{psych.tg_username}")
            print("-"*40)
        
        print(f"\nВсего психологов: {len(psychologists)}")
        
        # Проверка функции переключения статуса
        print("\n" + "="*60)
        print("Тест переключения статуса:")
        print("="*60)
        
        if psychologists:
            test_psych = psychologists[0]
            print(f"\nТестируем переключение для психолога: {test_psych.full_name}")
            print(f"Текущий статус: {test_psych.status}")
            
            # Переключаем статус
            from keyboard_helpers import toggle_psychologist_status
            success, message = toggle_psychologist_status(test_psych.auth_code)
            print(f"Результат: {message}")
            
            # Проверяем изменение
            db.refresh(test_psych)
            print(f"Новый статус: {test_psych.status}")

finally:
    db.close()
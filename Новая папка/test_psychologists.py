"""
Скрипт для тестирования функционала психологов
"""
from database import SessionLocal, Psychologist
from keyboard_helpers import (
    get_psychologists_keyboard, 
    get_psychologist_info,
    get_psychologist_detail_keyboard,
    toggle_psychologist_status
)

print("="*60)
print("ТЕСТ ФУНКЦИОНАЛА ПСИХОЛОГОВ")
print("="*60)

# 1. Проверяем подключение к базе
db = SessionLocal()
try:
    psychologists = db.query(Psychologist).all()
    print(f"✅ Найдено психологов: {len(psychologists)}")
    
    if psychologists:
        # 2. Тестируем каждого психолога
        for psych in psychologists:
            print(f"\n➡️ Психолог ID: {psych.id}")
            print(f"   Имя: {psych.full_name}")
            print(f"   Код: {psych.auth_code}")
            print(f"   Статус: {psych.status}")
            
            # Тест функции get_psychologist_info
            info = get_psychologist_info(psych.id)
            if info:
                print(f"   ✅ get_psychologist_info работает")
                # Выводим первые 100 символов
                preview = info[:100] + "..." if len(info) > 100 else info
                print(f"   Предпросмотр: {preview}")
            else:
                print(f"   ❌ get_psychologist_info вернула None")
        
        # 3. Тестируем функцию toggle_psychologist_status
        print("\n" + "="*60)
        print("Тест переключения статуса:")
        print("="*60)
        
        test_psych = psychologists[0]
        print(f"\nТестируем переключение для: {test_psych.full_name}")
        print(f"Текущий статус: {test_psych.status}")
        
        success, message = toggle_psychologist_status(test_psych.auth_code)
        print(f"Результат: {message}")
        
        # Обновляем данные из базы
        db.refresh(test_psych)
        print(f"Новый статус: {test_psych.status}")
        
        # 4. Тестируем клавиатуры
        print("\n" + "="*60)
        print("Тест клавиатур:")
        print("="*60)
        
        print("\n1. Клавиатура списка психологов:")
        list_keyboard = get_psychologists_keyboard()
        print(f"   ✅ Создана клавиатура с {len(list_keyboard.inline_keyboard)-1} психологами")
        
        print("\n2. Клавиатура детального просмотра:")
        detail_keyboard = get_psychologist_detail_keyboard(test_psych.id)
        print(f"   ✅ Создана детальная клавиатура с {len(detail_keyboard.inline_keyboard)} кнопками")
        
    else:
        print("❌ В базе нет психологов!")
        print("   Запустите: python init_psychologists.py")

except Exception as e:
    print(f"❌ Ошибка: {e}")
    import traceback
    traceback.print_exc()

finally:
    db.close()

print("\n" + "="*60)
print("ТЕСТ ЗАВЕРШЕН")
print("="*60)
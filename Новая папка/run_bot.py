"""
Запуск бота без конфликта с другими экземплярами
"""
import asyncio
import sys
import os

# Останавливаем возможные другие процессы
os.system('taskkill /f /im python.exe 2>nul')

async def main():
    """Запускает бота"""
    print("🔄 Запуск бота...")
    
    try:
        from psycho_bot import dp, bot
        from database import init_db
        
        print("✅ Инициализация базы данных...")
        init_db()
        
        print("🤖 Бот запущен!")
        print("📱 Откройте Telegram и найдите своего бота")
        print("⚠️  Убедитесь, что других экземпляров бота не запущено!")
        
        await dp.start_polling(bot)
        
    except Exception as e:
        print(f"❌ Ошибка при запуске бота: {e}")
        import traceback
        traceback.print_exc()
        input("Нажмите Enter для выхода...")

if __name__ == "__main__":
    # Убедимся, что только один экземпляр
    import psutil
    
    current_pid = os.getpid()
    python_processes = []
    
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if 'python' in proc.info['name'].lower() and proc.info['pid'] != current_pid:
                cmdline = ' '.join(proc.info['cmdline'] or [])
                if 'psycho_bot' in cmdline or 'main.py' in cmdline:
                    python_processes.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    
    if python_processes:
        print(f"⚠️  Найдено {len(python_processes)} других запущенных ботов:")
        for proc in python_processes:
            print(f"   PID {proc.info['pid']}: {proc.info['cmdline']}")
        
        choice = input("Хотите остановить их? (д/н): ").strip().lower()
        if choice in ['д', 'да', 'y', 'yes']:
            for proc in python_processes:
                try:
                    proc.terminate()
                    print(f"✅ Остановлен процесс {proc.info['pid']}")
                except:
                    pass
    
    asyncio.run(main())
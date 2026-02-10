import asyncio
import os
from pathlib import Path
from datetime import datetime, timezone

from database import SessionLocal, User
from probability_system import WeightedMailingSystem
from psycho_bot import bot


async def send_daily_mailing():
    """Отправляет ежедневную рассылку всем подписанным пользователям с поддержкой изображений"""
    db = SessionLocal()

    try:
        mailing_system = WeightedMailingSystem(db)
        selected_message = mailing_system.select_message()

        if not selected_message:
            return

        subscribed_users = db.query(User).filter(User.subscribed == True).all()

        for user in subscribed_users:
            try:
                # Если у сообщения есть изображение
                if selected_message.image_url:
                    # Проверяем, является ли image_url file_id (уже загруженным в Telegram)
                    if selected_message.image_url.startswith("AgAC"):
                        # Это file_id - отправляем по file_id
                        await bot.send_photo(
                            chat_id=user.tg_id,
                            photo=selected_message.image_url,
                            caption=selected_message.text,
                            parse_mode="Markdown"
                        )
                    else:
                        # Это путь к файлу - отправляем файл
                        image_path = Path("images") / selected_message.image_url
                        if image_path.exists():
                            with open(image_path, 'rb') as photo:
                                await bot.send_photo(
                                    chat_id=user.tg_id,
                                    photo=photo,
                                    caption=selected_message.text,
                                    parse_mode="Markdown"
                                )
                        else:
                            # Если файл не найден, отправляем только текст
                            await bot.send_message(
                                chat_id=user.tg_id,
                                text=f"🌟 **Совет дня**\n\n{selected_message.text}",
                                parse_mode="Markdown"
                            )
                else:
                    # Если изображения нет, отправляем только текст
                    await bot.send_message(
                        chat_id=user.tg_id,
                        text=f"🌟 **Совет дня**\n\n{selected_message.text}",
                        parse_mode="Markdown"
                    )

                await asyncio.sleep(0.1)
            except Exception as e:
                print(f"Ошибка при отправке пользователю {user.tg_id}: {e}")
                continue

    except Exception as e:
        print(f"Ошибка в рассылке: {e}")
    finally:
        db.close()


async def schedule_mailing():
    """Планировщик для ежедневной рассылки в 10:00"""
    while True:
        now = datetime.now(timezone.utc)

        if now.hour == 10 and now.minute == 0:
            await send_daily_mailing()
            await asyncio.sleep(61 * 60)
        else:
            await asyncio.sleep(60)
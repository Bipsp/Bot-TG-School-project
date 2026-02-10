import random
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from database import MailingMessage
from messagestext import MAILING_MESSAGES


class WeightedMailingSystem:
    """Система псевдо-случайного выбора с взвешенной вероятностной моделью"""

    WEIGHT_INCREMENT_RANGE = (5, 15)
    WEIGHT_DECREASE_MIN_RATIO = 0.3
    WEIGHT_DECREASE_MAX_RATIO = 0.7
    MIN_WEIGHT = 10.0
    BASE_INCREMENT = 5.0
    RESET_WEIGHT = 50.0
    DAYS_FOR_BONUS = 7
    BONUS_WEIGHT = 30.0

    def __init__(self, db: Session):
        self.db = db
        self._initialize_messages()

    def _initialize_messages(self):
        """Инициализация сообщений, если таблица пуста"""
        count = self.db.query(MailingMessage).count()
        if count == 0:
            self._load_default_messages()

    def _load_default_messages(self):
        """Загрузка базовых сообщений из файла с поддержкой изображений"""
        for message_data in MAILING_MESSAGES:
            message = MailingMessage(
                text=message_data["text"],
                image_url=message_data.get("image"),  # Добавлено
                weight=100.0,
                send_count=0,
                last_sent=None,
                is_active=True
            )
            self.db.add(message)

        self.db.commit()

    def _update_all_weights_before_selection(self):
        """Обновление весов ВСЕХ сообщений перед выбором"""
        messages = self.db.query(MailingMessage).filter(MailingMessage.is_active == True).all()
        now = datetime.now(timezone.utc)

        for message in messages:
            new_weight = message.weight + self.BASE_INCREMENT

            random_increment = random.uniform(*self.WEIGHT_INCREMENT_RANGE)
            new_weight += random_increment

            if message.last_sent:
                if message.last_sent.tzinfo is None:
                    last_sent_utc = message.last_sent.replace(tzinfo=timezone.utc)
                else:
                    last_sent_utc = message.last_sent

                days_since_last = (now - last_sent_utc).days
                if days_since_last > self.DAYS_FOR_BONUS:
                    new_weight += self.BONUS_WEIGHT

            message.weight = min(new_weight, 100.0)

        self.db.commit()

    def _calculate_chances(self, messages: List[MailingMessage]) -> List[float]:
        """Рассчитывает шансы для каждого сообщения"""
        total_weight = sum(msg.weight for msg in messages)

        if total_weight <= 0:
            for msg in messages:
                msg.weight = self.RESET_WEIGHT
            self.db.commit()
            total_weight = self.RESET_WEIGHT * len(messages)

        return [msg.weight / total_weight for msg in messages]

    def select_message(self) -> Optional[MailingMessage]:
        """Выбор сообщения по взвешенной вероятности"""
        try:
            self._update_all_weights_before_selection()

            messages = self.db.query(MailingMessage).filter(
                MailingMessage.is_active == True
            ).all()

            if not messages:
                return None

            chances = self._calculate_chances(messages)
            selected_message = random.choices(messages, weights=chances, k=1)[0]
            self._update_selected_message_weight(selected_message)
            return selected_message

        except Exception as e:
            print(f"Ошибка при выборе сообщения: {e}")
            return None

    def _update_selected_message_weight(self, message: MailingMessage):
        """Обновление веса и счетчиков выбранного сообщения"""
        try:
            min_decrease = message.weight * self.WEIGHT_DECREASE_MIN_RATIO
            max_decrease = message.weight * self.WEIGHT_DECREASE_MAX_RATIO

            decrease = random.uniform(min_decrease, max_decrease)
            new_weight = max(message.weight - decrease, self.MIN_WEIGHT)

            message.weight = new_weight
            message.send_count += 1
            message.last_sent = datetime.now(timezone.utc)

            self.db.commit()

        except Exception as e:
            print(f"Ошибка при обновлении веса сообщения: {e}")

    def add_message(self, text: str, image_url: str = None, weight: float = 100.0) -> MailingMessage:
        """Добавление нового сообщения в систему с изображением"""
        message = MailingMessage(
            text=text,
            image_url=image_url,  # Добавлено
            weight=min(weight, 100.0),
            send_count=0,
            last_sent=None,
            is_active=True
        )

        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)

        return message

    def get_statistics(self) -> Dict[str, Any]:
        """Получение статистики по сообщениям"""
        messages = self.db.query(MailingMessage).all()

        if not messages:
            return {"total_messages": 0}

        total_sends = sum(msg.send_count for msg in messages)
        avg_weight = sum(msg.weight for msg in messages) / len(messages)

        most_sent = max(messages, key=lambda x: x.send_count) if messages else None
        least_sent = min(messages, key=lambda x: x.send_count) if messages else None

        return {
            "total_messages": len(messages),
            "active_messages": len([m for m in messages if m.is_active]),
            "total_sends": total_sends,
            "average_weight": avg_weight,
            "most_sent": {
                "id": most_sent.id if most_sent else None,
                "sends": most_sent.send_count if most_sent else 0
            },
            "least_sent": {
                "id": least_sent.id if least_sent else None,
                "sends": least_sent.send_count if least_sent else 0
            }
        }

    def reset_all_weights(self, new_weight: float = 50.0):
        """Сброс всех весов к указанному значению"""
        messages = self.db.query(MailingMessage).all()

        for message in messages:
            message.weight = min(new_weight, 100.0)

        self.db.commit()

    def set_message_weight(self, message_id: int, weight: float):
        """Ручная установка веса для сообщения"""
        message = self.db.query(MailingMessage).filter(MailingMessage.id == message_id).first()

        if message:
            message.weight = min(max(weight, 0), 100.0)
            self.db.commit()
            return True
        return False

    def get_message_details(self) -> List[Dict]:
        """Получение детальной информации по всем сообщениям"""
        messages = self.db.query(MailingMessage).all()

        result = []
        now = datetime.now(timezone.utc)

        for msg in messages:
            days_since_last = None
            if msg.last_sent:
                if msg.last_sent.tzinfo is None:
                    last_sent_utc = msg.last_sent.replace(tzinfo=timezone.utc)
                else:
                    last_sent_utc = msg.last_sent

                delta = now - last_sent_utc
                days_since_last = delta.days

            result.append({
                "id": msg.id,
                "text_preview": msg.text[:50] + "..." if len(msg.text) > 50 else msg.text,
                "has_image": bool(msg.image_url),  # Добавлено
                "image_url": msg.image_url,  # Добавлено
                "weight": round(msg.weight, 2),
                "send_count": msg.send_count,
                "last_sent": msg.last_sent.strftime("%Y-%m-%d %H:%M") if msg.last_sent else "Никогда",
                "days_since_last": days_since_last,
                "is_active": msg.is_active
            })

        return result

    def get_message_text(self, message_id: int) -> Optional[str]:
        """Получить текст сообщения по ID"""
        message = self.db.query(MailingMessage).filter(MailingMessage.id == message_id).first()
        return message.text if message else None
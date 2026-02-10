# weighted_mailing.py
import random
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from models import MailingMessage, Base
from database import engine

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WeightedMailingSystem:
    """Система псевдо-случайного выбора с взвешенной вероятностной моделью"""
    
    # Конфигурация
    WEIGHT_INCREMENT_RANGE = (5, 15)  # диапазон случайного увеличения веса
    WEIGHT_DECREASE_MIN_RATIO = 0.3   # минимальный коэффициент уменьшения (30%)
    WEIGHT_DECREASE_MAX_RATIO = 0.7   # максимальный коэффициент уменьшения (70%)
    MIN_WEIGHT = 10.0                 # минимальный вес, ниже которого не опускается
    BASE_INCREMENT = 5.0              # базовое увеличение для всех сообщений
    RESET_WEIGHT = 50.0               # вес при сбросе
    DAYS_FOR_BONUS = 7                # дней без отправки для получения бонуса
    BONUS_WEIGHT = 30.0               # бонусный вес за долгое отсутствие
    
    def __init__(self, db: Session):
        self.db = db
        self._initialize_messages()
    
    def _initialize_messages(self):
        """Инициализация сообщений, если таблица пуста"""
        count = self.db.query(MailingMessage).count()
        if count == 0:
            logger.info("Таблица mailing_messages пуста. Загружаем базовые сообщения...")
            self._load_default_messages()
    
    def _load_default_messages(self):
        """Загрузка базовых сообщений"""
        default_messages = [
            "🌟 **Совет дня: Режим сна**\n\nСтарайтесь ложиться спать и просыпаться в одно и то же время каждый день, даже в выходные.",
            "🍎 **Совет дня: Питание**\n\nНачинайте день с питательного завтрака. Он дает энергию на весь день.",
            "💪 **Совет дня: Физическая активность**\n\n30 минут умеренной физической активности в день улучшают настроение.",
            "😊 **Совет дня: Позитивное мышление**\n\nЗаписывайте три хорошие вещи, которые произошли с вами за день.",
            "🤝 **Совет дня: Общение**\n\nНайдите время для общения с близкими. Даже короткий разговор снижает стресс.",
            "🌿 **Совет дня: Природа**\n\nПроведите хотя бы 15 минут на свежем воздухе для очищения разума.",
            "💤 **Совет дня: Отдых**\n\nДелайте короткие перерывы в течение дня. 5-10 минут каждые 1,5-2 часа.",
            "🧘 **Совет дня: Медитация**\n\nПопробуйте 5-минутную медитацию утром для снижения тревожности.",
            "📵 **Совет дня: Цифровой детокс**\n\nВыделите час в день без телефона и компьютера.",
            "🎯 **Совет дня: Цели**\n\nСтавьте перед собой небольшие достижимые цели на день."
        ]
        
        for i, text in enumerate(default_messages, 1):
            message = MailingMessage(
                text=text,
                weight=100.0,
                send_count=0,
                last_sent=None,
                is_active=True
            )
            self.db.add(message)
        
        self.db.commit()
        logger.info(f"Загружено {len(default_messages)} базовых сообщений")
    
    def _update_all_weights_before_selection(self):
        """Обновление весов ВСЕХ сообщений перед выбором"""
        messages = self.db.query(MailingMessage).filter(MailingMessage.is_active == True).all()
        
        for message in messages:
            # 1. Базовое увеличение для всех
            new_weight = message.weight + self.BASE_INCREMENT
            
            # 2. Случайное увеличение
            random_increment = random.uniform(*self.WEIGHT_INCREMENT_RANGE)
            new_weight += random_increment
            
            # 3. Бонус за долгое отсутствие
            if message.last_sent:
                days_since_last = (datetime.utcnow() - message.last_sent).days
                if days_since_last > self.DAYS_FOR_BONUS:
                    new_weight += self.BONUS_WEIGHT
                    logger.info(f"Бонус +{self.BONUS_WEIGHT} для сообщения {message.id} (не отправлялось {days_since_last} дней)")
            
            # 4. Ограничение максимального веса
            message.weight = min(new_weight, 100.0)
        
        self.db.commit()
        logger.debug("Обновлены веса всех сообщений перед выбором")
    
    def _calculate_chances(self, messages: List[MailingMessage]) -> List[float]:
        """Рассчитывает шансы для каждого сообщения"""
        total_weight = sum(msg.weight for msg in messages)
        
        if total_weight <= 0:
            # Если все веса = 0, сбрасываем все до RESET_WEIGHT
            for msg in messages:
                msg.weight = self.RESET_WEIGHT
            self.db.commit()
            total_weight = self.RESET_WEIGHT * len(messages)
            logger.warning("Все веса были 0. Выполнен сброс до базовых значений")
        
        return [msg.weight / total_weight for msg in messages]
    
    def select_message(self) -> Optional[MailingMessage]:
        """Выбор сообщения по взвешенной вероятности"""
        try:
            # 1. Обновляем веса перед выбором
            self._update_all_weights_before_selection()
            
            # 2. Получаем активные сообщения
            messages = self.db.query(MailingMessage).filter(
                MailingMessage.is_active == True
            ).all()
            
            if not messages:
                logger.error("Нет активных сообщений для рассылки")
                return None
            
            # 3. Рассчитываем шансы
            chances = self._calculate_chances(messages)
            
            # 4. Взвешенный случайный выбор
            selected_message = random.choices(messages, weights=chances, k=1)[0]
            
            logger.info(f"Выбрано сообщение ID={selected_message.id} с весом {selected_message.weight:.2f} и шансом {chances[messages.index(selected_message)]*100:.2f}%")
            
            # 5. Обновляем вес выбранного сообщения
            self._update_selected_message_weight(selected_message)
            
            return selected_message
            
        except Exception as e:
            logger.error(f"Ошибка при выборе сообщения: {e}")
            return None
    
    def _update_selected_message_weight(self, message: MailingMessage):
        """Обновление веса и счетчиков выбранного сообщения"""
        try:
            # 1. Уменьшаем вес
            min_decrease = message.weight * self.WEIGHT_DECREASE_MIN_RATIO
            max_decrease = message.weight * self.WEIGHT_DECREASE_MAX_RATIO
            
            decrease = random.uniform(min_decrease, max_decrease)
            new_weight = max(message.weight - decrease, self.MIN_WEIGHT)
            
            # 2. Обновляем данные
            message.weight = new_weight
            message.send_count += 1
            message.last_sent = datetime.utcnow()
            
            self.db.commit()
            
            logger.info(f"Вес сообщения {message.id} уменьшен на {decrease:.2f}. Новый вес: {new_weight:.2f}")
            
        except Exception as e:
            logger.error(f"Ошибка при обновлении веса сообщения: {e}")
    
    def add_message(self, text: str, weight: float = 100.0) -> MailingMessage:
        """Добавление нового сообщения в систему"""
        message = MailingMessage(
            text=text,
            weight=min(weight, 100.0),
            send_count=0,
            last_sent=None,
            is_active=True
        )
        
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        
        logger.info(f"Добавлено новое сообщение ID={message.id} с весом {weight}")
        return message
    
    def get_statistics(self) -> Dict[str, Any]:
        """Получение статистики по сообщениям"""
        messages = self.db.query(MailingMessage).all()
        
        if not messages:
            return {"total_messages": 0}
        
        total_sends = sum(msg.send_count for msg in messages)
        avg_weight = sum(msg.weight for msg in messages) / len(messages)
        
        # Находим самое популярное и самое непопулярное сообщение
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
        logger.info(f"Сброшены веса {len(messages)} сообщений к значению {new_weight}")
    
    def set_message_weight(self, message_id: int, weight: float):
        """Ручная установка веса для сообщения"""
        message = self.db.query(MailingMessage).filter(MailingMessage.id == message_id).first()
        
        if message:
            old_weight = message.weight
            message.weight = min(max(weight, 0), 100.0)
            self.db.commit()
            logger.info(f"Вес сообщения {message_id} изменен с {old_weight:.2f} на {message.weight:.2f}")
            return True
        return False
    
    def get_message_details(self) -> List[Dict]:
        """Получение детальной информации по всем сообщениям"""
        messages = self.db.query(MailingMessage).all()
        
        result = []
        for msg in messages:
            days_since_last = None
            if msg.last_sent:
                days_since_last = (datetime.utcnow() - msg.last_sent).days
            
            result.append({
                "id": msg.id,
                "text_preview": msg.text[:50] + "..." if len(msg.text) > 50 else msg.text,
                "weight": round(msg.weight, 2),
                "send_count": msg.send_count,
                "last_sent": msg.last_sent.strftime("%Y-%m-%d %H:%M") if msg.last_sent else "Никогда",
                "days_since_last": days_since_last,
                "is_active": msg.is_active
            })
        
        return result
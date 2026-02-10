from sqlalchemy.orm import Session
from database import UserAdvice
from menutext import HEALTHY_LIFE_ADVICES, MENTAL_HEALTH_ADVICES

ALL_ADVICES = {**HEALTHY_LIFE_ADVICES, **MENTAL_HEALTH_ADVICES}


def calc_progress(db: Session, user_id: int, category_type: str = "all") -> int:
    """
    Рассчитывает прогресс.
    category_type может быть:
    - "all": общий прогресс по всех категориях
    - "healthy_life": только здоровый образ жизни
    - "mental_health": только психическое здоровье
    """
    if category_type == "healthy_life":
        total_count = sum(len(advices) for advices in HEALTHY_LIFE_ADVICES.values())
        advice_keys = []
        for adv_list in HEALTHY_LIFE_ADVICES.values():
            for _, key in adv_list:
                advice_keys.append(key)
    elif category_type == "mental_health":
        total_count = sum(len(advices) for advices in MENTAL_HEALTH_ADVICES.values())
        advice_keys = []
        for adv_list in MENTAL_HEALTH_ADVICES.values():
            for _, key in adv_list:
                advice_keys.append(key)
    else:
        total_count = sum(len(advices) for advices in ALL_ADVICES.values())
        advice_keys = None

    if total_count == 0:
        return 0

    query = db.query(UserAdvice).filter(
        UserAdvice.user_id == user_id,
        UserAdvice.is_read == True
    )

    if advice_keys:
        query = query.filter(UserAdvice.advice_key.in_(advice_keys))

    readed_count = query.count()

    return min(100, int((readed_count / total_count) * 100))


def get_category_progress(db: Session, user_id: int, category: str) -> int:
    """Рассчитывает прогресс для конкретной подкатегории"""
    category_advices = ALL_ADVICES.get(category, [])
    if not category_advices:
        return 0

    total_in_category = len(category_advices)

    advice_keys = [key for _, key in category_advices]

    readed_in_category = db.query(UserAdvice).filter(
        UserAdvice.user_id == user_id,
        UserAdvice.advice_key.in_(advice_keys),
        UserAdvice.is_read == True
    ).count()

    if total_in_category == 0:
        return 0

    return min(100, int((readed_in_category / total_in_category) * 100))


def is_category_completed(db: Session, user_id: int, category: str) -> bool:
    """Проверяет, завершена ли категория полностью"""
    return get_category_progress(db, user_id, category) == 100
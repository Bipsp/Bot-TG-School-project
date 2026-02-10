from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Float, create_engine
from sqlalchemy.orm import declarative_base, relationship, sessionmaker, Session
from datetime import datetime, timezone

DATABASE_URL = "sqlite:///bot.db"
Base = declarative_base()

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(bind=engine)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    tg_id = Column(Integer, unique=True, nullable=False)
    subscribed = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    advices = relationship("UserAdvice", back_populates="user")


class UserAdvice(Base):
    __tablename__ = "user_advice"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    advice_key = Column(String, nullable=False)
    is_read = Column(Boolean, default=False)

    user = relationship("User", back_populates="advices")


class MailingMessage(Base):
    """Таблица для сообщений рассылки с весами"""
    __tablename__ = "mailing_messages"

    id = Column(Integer, primary_key=True, index=True)
    text = Column(String, nullable=False)
    image_url = Column(String, nullable=True)  # URL, file_id или путь к файлу
    weight = Column(Float, default=100.0)
    send_count = Column(Integer, default=0)
    last_sent = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    is_active = Column(Boolean, default=True)


class Psychologist(Base):
    """Таблица для хранения информации о психологах"""
    __tablename__ = "psychologists"

    id = Column(Integer, primary_key=True)
    full_name = Column(String, nullable=False)
    specialization = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    tg_username = Column(String, nullable=False)
    status = Column(String, default="offline")  # "online" или "offline"
    auth_code = Column(String, unique=True, nullable=False)  # код для авторизации


def init_db():
    """Инициализация базы данных"""
    Base.metadata.create_all(bind=engine)

    # # Добавляем психологов при инициализации
    # try:
    #     from psychologists import add_psychologists_to_db
    #     add_psychologists_to_db()
    # except ImportError:
    #     print("Файл psychologists.py не найден, пропускаем добавление психологов")
    # except Exception as e:
    #     print(f"Ошибка при добавлении психологов: {e}")
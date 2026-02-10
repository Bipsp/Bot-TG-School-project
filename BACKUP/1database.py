from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Float, create_engine
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from datetime import datetime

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
    created_at = Column(DateTime, default=datetime.utcnow)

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

    id = Column(Integer, primary_key=True)
    text = Column(String, nullable=False)
    weight = Column(Float, default=100.0)
    send_count = Column(Integer, default=0)
    last_sent = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
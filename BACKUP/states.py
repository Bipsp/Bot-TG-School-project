from aiogram.fsm.state import StatesGroup, State


class AdviceState(StatesGroup):
    in_menu = State()
    in_category = State()
    reading = State()

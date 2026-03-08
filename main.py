import os
import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
import asyncpg

# ========================
# Переменные окружения
# ========================
TOKEN = os.getenv("8736078292:AAE3B5g3pMeWGf_gx7-BtQxgj4EE7QOimxk")
ADMIN_ID = int(os.getenv("6768051420"))
DATABASE_URL = os.getenv("postgresql://botuser:PhcNnaSVzPS3qBq4N67FrBnKeFZS4TMR@dpg-d6mm6kua2pns73d97pmg-a/tgbotumar")

# ========================
# Инициализация бота
# ========================
bot = Bot(token=TOKEN)
dp = Dispatcher()

# ========================
# Подключение к PostgreSQL
# ========================
async def create_db_pool():
    return await asyncpg.create_pool(DATABASE_URL)

db_pool = asyncio.run(create_db_pool())

# ========================
# Создание таблицы пользователей
# ========================
async def init_db():
    async with db_pool.acquire() as conn:
        await conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id BIGINT PRIMARY KEY,
            referrer BIGINT,
            promo_used BOOLEAN DEFAULT FALSE
        )
        """)

asyncio.run(init_db())

# ========================
# Функции работы с базой
# ========================
async def add_user(user_id: int, referrer: int = None):
    async with db_pool.acquire() as conn:
        await conn.execute("""
        INSERT INTO users(user_id, referrer)
        VALUES($1, $2)
        ON CONFLICT (user_id) DO NOTHING
        """, user_id, referrer)

async def has_used_promo(user_id: int):
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow("SELECT promo_used FROM users WHERE user_id=$1", user_id)
        return row and row["promo_used"]

async def mark_promo_used(user_id: int):
    async with db_pool.acquire() as conn:
        await conn.execute("UPDATE users SET promo_used=TRUE WHERE user_id=$1", user_id)

# ========================
# Кнопки меню
# ========================
menu_keyboard = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton("Registration", callback_data="register")],
        [InlineKeyboardButton("Help", callback_data="help")],
        [InlineKeyboardButton("Copy Promo Code", switch_inline_query="UMARAVIATOR")]
    ]
)

# ========================
# Обработка /start
# ========================
@dp.message()
async def start(message: types.Message):
    referrer = None  # Если используешь рефералы, здесь можно взять из ссылки
    await add_user(message.from_user.id, referrer)

    welcome_text = (
        f"Hello, {message.from_user.full_name}!\n"
        "Welcome to our community. You made the right choice!\n\n"
        "Use the menu below to continue."
    )
    await message.answer(welcome_text, reply_markup=menu_keyboard)

# ========================
# Обработка нажатий кнопок
# ========================
@dp.callback_query()
async def callbacks(callback_query: types.CallbackQuery):
    if callback_query.data == "register":
        text = (
            "🔗 Registration Link: https://lkhp.cc/1bad53c0\n"
            "🎁 Promo Code: UMARAVIATOR\n"
            "Click the button below to copy the promo code!"
        )
        await callback_query.message.answer(text)

        # Уведомление админа о новом пользователе
        try:
            await bot.send_message(
                chat_id=ADMIN_ID,
                text=f"📢 New user registered: {callback_query.from_user.id}"
            )
        except:
            pass

    elif callback_query.data == "help":
        text = (
            "Need help? Contact me on Telegram: @umaraviator\n"
            "I'll assist you!"
        )
        await callback_query.message.answer(text)

# ========================
# Запуск бота
# ========================
if __name__ == "__main__":
    from aiogram import F
    from aiogram import Router
    from aiogram.client.session.aiohttp import AiohttpSession

    router = Router()
    router.message.register(start, F.text == "/start")
    router.callback_query.register(callbacks)

    dp.include_router(router)

    asyncio.run(dp.start_polling(bot))

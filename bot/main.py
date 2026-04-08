import logging, json, asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
import database as db
import config

bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher()

class AdminFSM(StatesGroup):
    bcast = State()

@dp.message(CommandStart())
async def start(message: types.Message):
    db.init_db()
    # Регистрация пользователя в БД
    conn = db.get_conn()
    conn.execute('INSERT OR IGNORE INTO users (user_id, username) VALUES (?,?)', 
                 (message.from_user.id, message.from_user.username))
    conn.commit(); conn.close()

    kb = ReplyKeyboardBuilder()
    kb.row(types.KeyboardButton(text="🛒 Открыть магазин", web_app=types.WebAppInfo(url=config.WEBAPP_URL)))
    if message.from_user.id in config.ADMIN_IDS:
        kb.row(types.KeyboardButton(text="⚙️ Админка"))
    await message.answer(f"Привет, {message.from_user.first_name}! Магазин готов.", reply_markup=kb.as_markup(resize_keyboard=True))

@dp.message(F.text == "⚙️ Админка")
async def admin_panel(message: types.Message):
    if message.from_user.id not in config.ADMIN_IDS: return
    
    conn = db.get_conn(); c = conn.cursor()
    users = c.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    orders_all = c.execute('SELECT COUNT(*) FROM orders').fetchone()[0]
    money = c.execute('SELECT SUM(total) FROM orders WHERE status="completed"').fetchone()[0] or 0
    conn.close()

    kb = InlineKeyboardBuilder()
    kb.row(types.InlineKeyboardButton(text="📢 Сделать рассылку", callback_data="adm_bc"))
    
    await message.answer(f"📊 СТАТИСТИКА:\n👤 Юзеров: {users}\n📦 Заказов: {orders_all}\n💰 Касса: {money} BYN", 
                         reply_markup=kb.as_markup())

# --- ОБРАБОТКА ЗАКАЗА ---
@dp.message(F.content_type == types.ContentType.WEB_APP_DATA)
async def web_app_receive(message: types.Message):
    data = json.loads(message.web_app_data.data)
    items = data.get('items', [])
    total = data.get('total', "0")
    
    report = f"📦 **НОВЫЙ ЗАКАЗ**\n👤 От: @{message.from_user.username}\n\n"
    for it in items:
        report += f"▪️ {it['name']} ({it['variant']}) x{it['qty']}\n"
    report += f"\n💰 Итого: {total}"

    for admin_id in config.ADMIN_IDS:
        await bot.send_message(admin_id, report)
    
    await message.answer("✅ Заказ принят! Менеджер свяжется с вами.")

# --- РАССЫЛКА ---
@dp.callback_query(F.data == "adm_bc")
async def start_bcast(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите текст для рассылки всем пользователям:")
    await state.set_state(AdminFSM.bcast)

@dp.message(AdminFSM.bcast)
async def exec_bcast(message: types.Message, state: FSMContext):
    conn = db.get_conn(); c = conn.cursor()
    users = c.execute('SELECT user_id FROM users').fetchall()
    conn.close()
    
    count = 0
    for u in users:
        try:
            await bot.send_message(u[0], message.text)
            count += 1
        except: continue
    
    await message.answer(f"✅ Рассылка завершена. Получили {count} чел.")
    await state.clear()

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
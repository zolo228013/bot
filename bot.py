import asyncio, sqlite3, random, string, os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command, CommandObject
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiohttp import web

async def handle(request): return web.Response(text="Bot is alive")

bot = Bot(token="9105428022:AAFDcOtZ_jm7GHVU4V0ExVFg2BdDsSgfWX4")
dp = Dispatcher()
ADMIN_ID = 9028601900
conn = sqlite3.connect('users.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute('CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY)')
cursor.execute('CREATE TABLE IF NOT EXISTS invites (code TEXT PRIMARY KEY, used INTEGER DEFAULT 0)')
conn.commit()

def is_allowed(u_id): return u_id == ADMIN_ID or cursor.execute('SELECT user_id FROM users WHERE user_id = ?', (u_id,)).fetchone() is not None

@dp.message(Command("genlink"))
async def cmd_genlink(m: types.Message):
    if m.from_user.id == ADMIN_ID:
        code = ''.join(random.choices(string.ascii_letters + string.digits, k=6))
        cursor.execute('INSERT INTO invites (code) VALUES (?)', (code,)); conn.commit()
        await m.answer(f"Link:\nhttps://t.me/{(await bot.get_me()).username}?start={code}")

@dp.message(CommandStart())
async def start(m: types.Message, command: CommandObject):
    if command.args:
        res = cursor.execute('SELECT used FROM invites WHERE code = ?', (command.args,)).fetchone()
        if res and res[0] == 0:
            cursor.execute('UPDATE invites SET used = 1 WHERE code = ?', (command.args,)); cursor.execute('INSERT OR IGNORE INTO users (user_id) VALUES (?)', (m.from_user.id,)); conn.commit()
            return await m.answer("Access granted. Type /offer")
    if not is_allowed(m.from_user.id): return await m.answer("Access denied.")
    await m.answer("Bot ready. Type /offer")

@dp.message(Command("offer"))
async def cmd_offer(m: types.Message):
    if is_allowed(m.from_user.id): await m.answer("Format: link | user | amount | gift_name")

@dp.message()
async def offer(m: types.Message):
    if not is_allowed(m.from_user.id) or "|" not in m.text: return
    parts = [x.strip() for x in m.text.split("|")]
    if len(parts) != 4: return await m.answer("Error: need 4 parts")
    link, user, amount, gift_name = parts
    native_url = "https://t.me/gift/fladdaa812/" + gift_name
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Accept", callback_data="accept:" + native_url), InlineKeyboardButton(text="Reject", callback_data="reject")]])
    await m.answer(f"User <b>{user}</b> offers <b>{amount}</b> for {link}.\n\nValid 6h 0m.", parse_mode="HTML")
    await m.answer("⬆️", reply_markup=kb)

@dp.callback_query(lambda c: c.data.startswith("accept:"))
async def process_accept(cb: types.CallbackQuery):
    url = cb.data.split(":")[1]
    await cb.answer("Are you sure?", show_alert=True)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Send Gift Now", url=url)]])
    await cb.message.edit_text("Please confirm the gift transfer.", reply_markup=kb)

@dp.callback_query(lambda c: c.data == "reject")
async def process_reject(cb: types.CallbackQuery):
    await cb.answer("Rejected", show_alert=True)
    await cb.message.delete()

async def main():
    print("Bot started...")
    app = web.Application(); app.router.add_get('/', handle)
    runner = web.AppRunner(app); await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', int(os.environ.get('PORT', 8080)))
    await site.start()
    await dp.start_polling(bot)

asyncio.run(main())

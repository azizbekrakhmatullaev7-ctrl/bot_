import base64
import threading
import logging
import sqlite3
import os
from flask import Flask
import telebot
from telebot import types

# ================= SOZLAMALAR =================
TOKEN = "8727808402:AAEzLUBYVUAZipMWMIPD6tkTX7t7NNtDoVA"
ADMIN_ID = 7594400114
# ==============================================

bot = telebot.TeleBot(TOKEN, parse_mode='HTML')
app = Flask(__name__)

# --- MA'LUMOTLAR BAZASI BILAN ISHLASH ---
def init_db():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY)")
    conn.commit()
    conn.close()

def add_user(user_id):
    try:
        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
        conn.commit()
        conn.close()
    except Exception as e:
        logging.error(f"Baza bilan xato: {e}")

def get_all_users():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users")
    users = [row[0] for row in cursor.fetchall()]
    conn.close()
    return users

# --- SHIFRLASH VA DESHIFRLASH ---
def encrypt_text(text):
    try:
        return base64.b64encode(text.encode('utf-8')).decode('utf-8')
    except:
        return "Xatolik!"

def decrypt_text(text):
    try:
        return base64.b64decode(text.encode('utf-8')).decode('utf-8')
    except:
        return None

# --- KLAVIATURALAR ---
def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("🔒 Shifrlash", "🔓 Deshifrlash")
    markup.add("⚙️ Admin Panel")
    return markup

# --- HANDLERS ---
@bot.message_handler(commands=['start'])
def start(message):
    add_user(message.chat.id)
    bot.send_message(message.chat.id, "<b>Salom!</b> Men xabarlarni shifrlash botiman.\nMatnni kodlash yoki kodni ochish uchun tugmalardan foydalaning.", reply_markup=main_menu())

@bot.message_handler(func=lambda m: m.text == "❌ Bekor qilish")
def cancel(message):
    bot.send_message(message.chat.id, "Amal bekor qilindi.", reply_markup=main_menu())

# Shifrlash
@bot.message_handler(func=lambda m: m.text == "🔒 Shifrlash")
def ask_enc(message):
    msg = bot.send_message(message.chat.id, "Shifrlash uchun matnni yuboring:", reply_markup=types.ReplyKeyboardMarkup(resize_keyboard=True).add("❌ Bekor qilish"))
    bot.register_next_step_handler(msg, do_encrypt)

def do_encrypt(message):
    if message.text == "❌ Bekor qilish": return
    res = encrypt_text(message.text)
    bot.send_message(message.chat.id, f"🔒 <b>Kodlangan matn:</b>\n<code>{res}</code>", reply_markup=main_menu())

# Deshifrlash
@bot.message_handler(func=lambda m: m.text == "🔓 Deshifrlash")
def ask_dec(message):
    msg = bot.send_message(message.chat.id, "Deshifrlash uchun kodni yuboring:", reply_markup=types.ReplyKeyboardMarkup(resize_keyboard=True).add("❌ Bekor qilish"))
    bot.register_next_step_handler(msg, do_decrypt)

def do_decrypt(message):
    if message.text == "❌ Bekor qilish": return
    res = decrypt_text(message.text)
    if res:
        bot.send_message(message.chat.id, f"🔓 <b>Asl matn:</b>\n<code>{res}</code>", reply_markup=main_menu())
    else:
        bot.send_message(message.chat.id, "❌ Xato kod!", reply_markup=main_menu())

# --- ADMIN PANEL ---
@bot.message_handler(func=lambda m: m.text == "⚙️ Admin Panel")
def admin(message):
    if message.chat.id == ADMIN_ID:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("📊 Statistika", callback_data="st"),
                   types.InlineKeyboardButton("✉️ Reklama", callback_data="bc"))
        bot.send_message(message.chat.id, "<b>Admin Panel:</b>", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def calls(call):
    if call.data == "st":
        users = get_all_users()
        bot.answer_callback_query(call.id)
        bot.edit_message_text(f"📊 Bazadagi a'zolar: {len(users)} ta", call.message.chat.id, call.message.message_id)
    
    elif call.data == "bc":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(call.message.chat.id, "Xabar matnini yuboring:", reply_markup=types.ReplyKeyboardMarkup(resize_keyboard=True).add("❌ Bekor qilish"))
        bot.register_next_step_handler(msg, do_broadcast)

def do_broadcast(message):
    if message.text == "❌ Bekor qilish": return
    users = get_all_users()
    count = 0
    for u in users:
        try:
            bot.send_message(u, message.text)
            count += 1
        except: pass
    bot.send_message(ADMIN_ID, f"✅ {count} kishiga yuborildi.", reply_markup=main_menu())

# --- FLASK SERVER ---
@app.route('/')
def index(): return "Status: Online"

def run_flask():
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

if __name__ == "__main__":
    init_db() # Bazani yaratish
    logging.basicConfig(level=logging.INFO)
    threading.Thread(target=run_flask).start()
    bot.polling(non_stop=True)
    

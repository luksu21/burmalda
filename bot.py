import os
import json
import re
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, filters, ContextTypes
from collections import defaultdict
from dotenv import load_dotenv

# Явно загружаем .env из папки, где лежит этот скрипт
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, '.env'))

TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise ValueError("Критическая ошибка: Токен бота не найден в файле .env!")

STATS_FILE = os.path.join(BASE_DIR, "stats.json")
MEDIA_FILE = os.path.join(BASE_DIR, "media_config.json")

# Функция для загрузки статистики из файла
def load_stats():
    if os.path.exists(STATS_FILE):
        try:
            with open(STATS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {chat_id: defaultdict(int, users) for chat_id, users in data.items()}
        except Exception as e:
            print(f"Ошибка загрузки файла статистики: {e}")
    return {}

# Функция для сохранения статистики в файл
def save_stats():
    try:
        with open(STATS_FILE, "w", encoding="utf-8") as f:
            json.dump(melstroy_stats, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"Ошибка сохранения статистики: {e}")

# Получить статистику для конкретного чата
def get_chat_stats(chat_id: str) -> defaultdict:
    if chat_id not in melstroy_stats:
        melstroy_stats[chat_id] = defaultdict(int)
    return melstroy_stats[chat_id]

# Функция для загрузки медиа-конфига
def load_media_config():
    if os.path.exists(MEDIA_FILE):
        try:
            with open(MEDIA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Обеспечиваем совместимость со старым конфигом, добавляя ключ "stickers"
                if "stickers" not in data:
                    data["stickers"] = []
                return data
        except Exception as e:
            print(f"Ошибка загрузки медиа-конфига: {e}")
    return {"gifs": [], "sticker_packs": [], "stickers": []}

# Функция для сохранения медиа-конфига
def save_media_config():
    try:
        with open(MEDIA_FILE, "w", encoding="utf-8") as f:
            json.dump(media_config, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"Ошибка сохранения медиа-конфига: {e}")

# Загружаем данные при старте
melstroy_stats = load_stats()
media_config = load_media_config()

KEYWORDS = ["мелстрой", "мел", "хамам", "сыр", "ч", "Дод", "бурмалда", "ость", "melstroy", "mellstroy", "мелс", "mels", "mells", "mell", "я уже красный", "чечевичный суп", "красный", "котость", "красность", "фог", "друн"]
STICKER_SET = "mellStikers1"

# Функция для безопасного экранирования HTML-символов в именах пользователей
def escape_html(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def get_name(user):
    name = user.first_name
    if user.last_name:
        name += f" {user.last_name}"
    return escape_html(name)

# Проверка, является ли пользователь админом или создателем чата
async def is_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    if update.effective_chat.type == "private":
        return True
    
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    
    member = await context.bot.get_chat_member(chat_id, user_id)
    return member.status in ["administrator", "creator"]

# Проверка текста на ключевые слова
def has_keyword(text):
    if not text:
        return False
    text_lower = text.lower()
    for word in KEYWORDS:
        pattern = r'(?<![а-яёa-z0-9])' + re.escape(word) + r'(?![а-яёa-z0-9])'
        if re.search(pattern, text_lower):
            return True
    return False

# Реакция бота
async def react(update: Update, media_type: str):
    user = update.message.from_user
    chat_id = str(update.message.chat_id)
    name = get_name(user)

    chat_stats = get_chat_stats(chat_id)
    chat_stats[name] += 1
    save_stats()

    total = sum(chat_stats.values())

    await update.message.reply_text(
        f"🔴 <b>{name}</b> снова про Мелстроя! ({media_type})\n"
        f"Всего упоминаний в чате: {total}",
        parse_mode="HTML"
    )

    if total == 67:
        await update.message.reply_text("пасхалка сикс севен")
        await update.message.reply_animation(
            animation="CgACAgIAAxkBAANgah7XgXGGAAG1ZPn_bfEZxbJcZipwAAI5nAACwHRoS7bzwL9APJryOwQ"
        )

# Текстовые сообщения
async def count_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.lower() if update.message.text else ""
    GIF_ID = "CgACAgQAAxkBAAM2ah3JJi3euZpE83Qo2ISuWHC9dqEAAh8GAAJzX3xTszdQgNbu0N07BA"

    if "иди нахуй" in text:
        await update.message.reply_animation(animation=GIF_ID)
        return

    if "ч урок" in text:
        await update.message.reply_sticker(sticker="CAACAgIAAxkBAAMOah25n2TW84TeUcZnwhlURm0tAdIAAiCMAAIuH-hLAAGcldqAYu6uOwQ")
        return

    if "бот хуйня" in text or "бот хуета" in text:
        await update.message.reply_animation(animation=GIF_ID)
        if has_keyword(update.message.text):
            await react(update, "текст")
        return

    if has_keyword(update.message.text):
        await react(update, "текст")

# Фото
async def count_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    caption = update.message.caption or ""
    if has_keyword(caption):
        await react(update, "фото")

# Видео
async def count_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    caption = update.message.caption or ""
    if has_keyword(caption):
        await react(update, "видео")

# Гифки
async def count_gif(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    caption = msg.caption or ""

    file_name = ""
    if msg.animation and msg.animation.file_name:
        file_name = msg.animation.file_name
    elif msg.document and msg.document.file_name:
        file_name = msg.document.file_name

    if has_keyword(caption) or has_keyword(file_name):
        await react(update, "гифка")
        return

    if msg.animation and msg.animation.file_id in media_config.get("gifs", []):
        await react(update, "гифка")

# Стикеры
async def count_sticker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sticker = update.message.sticker
    TARGET_STICKER_ID = "CAACAgIAAyEFAATsoC7sAAIUF2odyvN8CudmiWoGY8qbdFqrgihLAAIYmQACI624SRF83R4wlYFDOwQ"
    GIF_ID = "CgACAgQAAxkBAAM2ah3JJi3euZpE83Qo2ISuWHC9dqEAAh8GAAJzX3xTszdQgNbu0N07BA"

    if sticker.file_id == TARGET_STICKER_ID:
        await update.message.reply_animation(animation=GIF_ID)
        return

    # Проверка 1: Входит ли стикер в отслеживаемые паки
    all_packs = [STICKER_SET] + media_config.get("sticker_packs", [])
    if sticker.set_name in all_packs:
        await react(update, "стикер")
        return

    # Проверка 2: Добавлен ли этот стикер отдельно по его file_id
    if sticker.file_id in media_config.get("stickers", []):
        await react(update, "стикер")

# /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    name = escape_html(user.first_name or "друг")
    text = (
        f"Привет, {name}! 👋 Я слежу за тем, кто чаще всего упоминает Мелстроя в этом чате 🔴\n\n"
        f"<b>Команды:</b>\n\n"
        f"📊 /stats — показать статистику упоминаний\n"
        f"🔄 /reset — сбросить счётчик (Админ)\n\n"
        f"🎬 /add_gif — добавить гифку (реплаем)\n"
        f"🗑 /remove_gif &lt;id&gt; — убрать гифку\n\n"
        f"🎭 /add_stickerpack — добавить стикерпак (реплаем)\n"
        f"🗑 /remove_stickerpack &lt;название&gt; — убрать пак\n\n"
        f"⭐️ /add_sticker — добавить ОТДЕЛЬНЫЙ стикер (реплаем на стикер)\n"
        f"🗑 /remove_sticker &lt;id&gt; — убрать отдельный стикер\n\n"
        f"📋 /list_media — показать все отслеживаемые медиа\n"
        f"🆔 /get_id — узнать ID гифки или стикера (реплаем)"
    )
    await update.message.reply_text(text, parse_mode="HTML")

# /stats
async def show_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.message.chat_id)
    chat_stats = get_chat_stats(chat_id)
    active_stats = {k: v for k, v in chat_stats.items() if v > 0}

    if not active_stats:
        await update.message.reply_text("Пока никто не упомянул Мелстроя 🤔")
        return

    sorted_stats = sorted(active_stats.items(), key=lambda x: x[1], reverse=True)
    text = "🏆 Кто больше всех говорит про Мелстроя:\n\n"
    medals = ["🥇", "🥈", "🥉"]

    for i, (name, count) in enumerate(sorted_stats):
        medal = medals[i] if i < 3 else f"<b>{i+1}.</b>"
        text += f"{medal} {name} — {count} раз\n"

    total = sum(active_stats.values())
    text += f"\nВсего упоминаний: {total} 😂"
    await update.message.reply_text(text, parse_mode="HTML")

# /reset
async def reset_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        await update.message.reply_text("❌ Эта команда доступна только администраторам чата!")
        return

    chat_id = str(update.message.chat_id)
    if chat_id in melstroy_stats:
        melstroy_stats[chat_id].clear()
    save_stats()
    await update.message.reply_text("Счётчик Мелстроя сброшен ✅")

# /get_id
async def get_gif_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if msg.reply_to_message:
        if msg.reply_to_message.animation:
            gif_id = msg.reply_to_message.animation.file_id
            await msg.reply_text(f"Код твоей гифки:\n\n<code>{gif_id}</code>", parse_mode="HTML")
            return
        elif msg.reply_to_message.sticker:
            sticker_id = msg.reply_to_message.sticker.file_id
            await msg.reply_text(f"Код твоего стикера:\n\n<code>{sticker_id}</code>", parse_mode="HTML")
            return
    await msg.reply_text("Отправь команду /get_id ОТВЕТОМ (reply) на нужную гифку или стикер!")

# /add_gif
async def add_gif(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        await update.message.reply_text("❌ Управлять медиа-конфигом могут только администраторы!")
        return

    if not context.args:
        if update.message.reply_to_message and update.message.reply_to_message.animation:
            gif_id = update.message.reply_to_message.animation.file_id
        else:
            await update.message.reply_text("Использование: /add_gif <id> или ответом на гифку.")
            return
    else:
        gif_id = context.args[0]

    if gif_id in media_config["gifs"]:
        await update.message.reply_text("Эта гифка уже есть в списке ✅")
        return

    media_config["gifs"].append(gif_id)
    save_media_config()
    await update.message.reply_text(f"Гифка добавлена! 🎬\nID: <code>{gif_id}</code>", parse_mode="HTML")

# /remove_gif
async def remove_gif(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return
    if not context.args:
        await update.message.reply_text("Использование: /remove_gif <id>")
        return

    gif_id = context.args[0]
    if gif_id not in media_config["gifs"]:
        await update.message.reply_text("Такой гифки нет в списке 🤔")
        return

    media_config["gifs"].remove(gif_id)
    save_media_config()
    await update.message.reply_text("Гифка удалена ✅")

# /add_stickerpack
async def add_stickerpack(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        await update.message.reply_text("❌ Управлять медиа-конфигом могут только администраторы!")
        return

    if not context.args:
        if update.message.reply_to_message and update.message.reply_to_message.sticker:
            pack_name = update.message.reply_to_message.sticker.set_name
            if not pack_name:
                await update.message.reply_text("У этого стикера нет набора 🤔")
                return
        else:
            await update.message.reply_text("Использование: /add_stickerpack <название> или ответом на стикер.")
            return
    else:
        pack_name = context.args[0]

    if pack_name in media_config["sticker_packs"]:
        await update.message.reply_text(f"Стикерпак <b>{pack_name}</b> уже добавлен ✅", parse_mode="HTML")
        return

    media_config["sticker_packs"].append(pack_name)
    save_media_config()
    await update.message.reply_text(f"Стикерпак добавлен! 🎭\nНазвание: <code>{pack_name}</code>", parse_mode="HTML")

# /remove_stickerpack
async def remove_stickerpack(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return
    if not context.args:
        await update.message.reply_text("Использование: /remove_stickerpack <название>")
        return

    pack_name = context.args[0]
    if pack_name not in media_config["sticker_packs"]:
        await update.message.reply_text("Такого стикерпака нет в списке 🤔")
        return

    media_config["sticker_packs"].remove(pack_name)
    save_media_config()
    await update.message.reply_text(f"Стикерпак <b>{pack_name}</b> удалён ✅", parse_mode="HTML")


# НОВАЯ КОМАНДА: /add_sticker (Добавить отдельный стикер)
async def add_individual_sticker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        await update.message.reply_text("❌ Управлять медиа-конфигом могут только администраторы!")
        return

    if not context.args:
        if update.message.reply_to_message and update.message.reply_to_message.sticker:
            sticker_id = update.message.reply_to_message.sticker.file_id
        else:
            await update.message.reply_text(
                "Использование: /add_sticker <id>\nИли ответь этой командой на нужный стикер."
            )
            return
    else:
        sticker_id = context.args[0]

    if sticker_id in media_config["stickers"]:
        await update.message.reply_text("Этот стикер уже отслеживается ✅")
        return

    media_config["stickers"].append(sticker_id)
    save_media_config()
    await update.message.reply_text(f"Стикер успешно добавлен! ⭐️\nID: <code>{sticker_id}</code>", parse_mode="HTML")


# НОВАЯ КОМАНДА: /remove_sticker (Удалить отдельный стикер)
async def remove_individual_sticker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update, context):
        return
    if not context.args:
        await update.message.reply_text("Использование: /remove_sticker <id>")
        return

    sticker_id = context.args[0]
    if sticker_id not in media_config["stickers"]:
        await update.message.reply_text("Такого стикера нет в списке отслеживаемых 🤔")
        return

    media_config["stickers"].remove(sticker_id)
    save_media_config()
    await update.message.reply_text("Стикер удален из отслеживания ✅")


# /list_media
async def list_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        gifs = media_config.get("gifs", [])
        packs = media_config.get("sticker_packs", [])
        stickers = media_config.get("stickers", [])

        if gifs:
            gif_text = f"<b>Гифки ({len(gifs)}):</b>\n"
            for i, gif_id in enumerate(gifs, 1):
                gif_text += f"{i}. <code>{gif_id}</code>\n"
        else:
            gif_text = "<b>Гифки:</b> пусто\n"

        all_packs = [f"{STICKER_SET} (дефолт)"] + packs
        pack_text = f"\n<b>Стикерпаки ({len(all_packs)}):</b>\n"
        for i, pack in enumerate(all_packs, 1):
            pack_text += f"{i}. {pack}\n"

        if stickers:
            sticker_text = f"\n<b>Отдельные стикеры ({len(stickers)}):</b>\n"
            for i, stk_id in enumerate(stickers, 1):
                sticker_text += f"{i}. <code>{stk_id}</code>\n"
        else:
            sticker_text = "\n<b>Отдельные стикеры:</b> пусто\n"

        await update.message.reply_text(
            "Медиа для отслеживания:\n\n" + gif_text + pack_text + sticker_text, 
            parse_mode="HTML"
        )
    except Exception as e:
        print(f"Ошибка в list_media: {e}")
        await update.message.reply_text(f"Ошибка при выводе списка: {e}")

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("stats", show_stats))
app.add_handler(CommandHandler("reset", reset_stats))
app.add_handler(CommandHandler("get_id", get_gif_id))
app.add_handler(CommandHandler("add_gif", add_gif))
app.add_handler(CommandHandler("remove_gif", remove_gif))
app.add_handler(CommandHandler("add_stickerpack", add_stickerpack))
app.add_handler(CommandHandler("remove_stickerpack", remove_stickerpack))
app.add_handler(CommandHandler("add_sticker", add_individual_sticker))
app.add_handler(CommandHandler("remove_sticker", remove_individual_sticker))
app.add_handler(CommandHandler("list_media", list_media))

app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, count_text))
app.add_handler(MessageHandler(filters.PHOTO, count_photo))
app.add_handler(MessageHandler(filters.VIDEO, count_video))
app.add_handler(MessageHandler(filters.ANIMATION, count_gif))
app.add_handler(MessageHandler(filters.Document.GIF, count_gif))
app.add_handler(MessageHandler(filters.Sticker.ALL, count_sticker))

print("Бот запущен!")
app.run_polling()
import os
import json
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MessageEntity
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

BOT_TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_ID = int(os.environ.get("ADMIN_ID"))

DATA_FILE = "data.json"

# PREMIUM EMOJI
PREMIUM_EMOJI = {
    "main": "5424972470023104089",
    "accent": "5271604874419647061",
    "extra": "5224607267797606837",
    "plus": "5834863661759341056"
}


def load_data():
    if not os.path.exists(DATA_FILE):
        default = {
            "text": "Добро пожаловать!",
            "image": None,
            "buttons": [],
            "users": []
        }
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(default, f, ensure_ascii=False, indent=2)
        return default

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


data = load_data()


def is_admin(user_id):
    return user_id == ADMIN_ID


def build_text(text):
    final = f"🙂 {text}\n🙂"
    entities = []

    entities.append(MessageEntity(
        type="custom_emoji",
        offset=0,
        length=1,
        custom_emoji_id=PREMIUM_EMOJI["main"]
    ))

    entities.append(MessageEntity(
        type="custom_emoji",
        offset=len(final) - 1,
        length=1,
        custom_emoji_id=PREMIUM_EMOJI["accent"]
    ))

    return final, entities


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if user_id not in data["users"]:
        data["users"].append(user_id)
        save_data(data)

    keyboard = [
        [InlineKeyboardButton(f"👉 {btn['text']}", url=btn["url"])]
        for btn in data["buttons"]
    ]

    reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None

    text, entities = build_text(data["text"])

    if data["image"]:
        await update.message.reply_photo(
            photo=data["image"],
            caption=text,
            caption_entities=entities,
            reply_markup=reply_markup
        )
    else:
        await update.message.reply_text(
            text=text,
            entities=entities,
            reply_markup=reply_markup
        )


async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    keyboard = [
        [InlineKeyboardButton("🙂 Текст", callback_data="edit_text")],
        [InlineKeyboardButton("🙂 Картинка", callback_data="edit_image")],
        [InlineKeyboardButton("🙂 Добавить кнопку", callback_data="add_button")],
        [InlineKeyboardButton("🧹 Очистить кнопки", callback_data="clear_buttons")],
        [InlineKeyboardButton("📢 Рассылка", callback_data="broadcast")]
    ]

    entities = [
        MessageEntity(
            type="custom_emoji",
            offset=0,
            length=1,
            custom_emoji_id=PREMIUM_EMOJI["plus"]
        )
    ]

    await update.message.reply_text(
        text="🙂 Админ-панель",
        entities=entities,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def buttons_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    context.user_data["action"] = query.data

    if query.data == "edit_text":
        await query.message.reply_text("✏️ Отправь новый текст")

    elif query.data == "edit_image":
        await query.message.reply_text("🖼 Отправь фото")

    elif query.data == "add_button":
        await query.message.reply_text("➕ Отправь: Текст URL")

    elif query.data == "clear_buttons":
        data["buttons"] = []
        save_data(data)
        await query.message.reply_text("🧹 Готово")

    elif query.data == "broadcast":
        await query.message.reply_text("📢 Отправь сообщение для рассылки")


async def handle_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    action = context.user_data.get("action")

    if action == "edit_text":
        data["text"] = update.message.text
        save_data(data)
        await update.message.reply_text("✅ Обновлено")

    elif action == "edit_image":
        if update.message.photo:
            data["image"] = update.message.photo[-1].file_id
            save_data(data)
            await update.message.reply_text("✅ Картинка сохранена")

    elif action == "add_button":
        try:
            text, url = update.message.text.split(" ", 1)
            data["buttons"].append({"text": text, "url": url})
            save_data(data)
            await update.message.reply_text("✅ Кнопка добавлена")
        except:
            await update.message.reply_text("⚠️ Формат: Текст URL")

    elif action == "broadcast":
        success = 0

        for user_id in data["users"]:
            try:
                await context.bot.send_message(user_id, update.message.text)
                success += 1
            except:
                pass

        await update.message.reply_text(f"✅ Отправлено: {success}")


def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_panel))

    app.add_handler(CallbackQueryHandler(buttons_handler))
    app.add_handler(MessageHandler(filters.ALL, handle_input))

    app.run_polling()


if __name__ == "__main__":
    main()

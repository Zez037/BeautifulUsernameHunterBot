import logging
import os
import random
import re
from urllib.parse import quote

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(level=logging.INFO)
TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("Set the BOT_TOKEN environment variable before starting the bot.")

WORDS = [
    "nova", "luna", "vex", "zen", "aero", "nex", "echo", "onyx",
    "pixel", "storm", "frost", "ghost", "cloud", "blaze", "orbit",
    "myst", "shadow", "swift", "dream", "spark", "neon", "astro",
    "raven", "velvet", "night", "silver", "zero", "cosmo", "flare",
]
SUFFIXES = ["", "x", "io", "ly", "xo", "tv", "hub", "one", "7", "77", "01"]
PREFIXES = ["", "its", "real", "the", "hey", "im"]


def valid_username(name: str) -> bool:
    return 5 <= len(name) <= 32 and re.fullmatch(r"[A-Za-z0-9_]+", name) is not None


def generate_names(count: int = 8, short: bool = False) -> list[str]:
    found = set()
    attempts = 0
    while len(found) < count and attempts < 1000:
        attempts += 1
        first, second = random.sample(WORDS, 2)
        style = random.randrange(5)
        if style == 0:
            name = first + random.choice(SUFFIXES)
        elif style == 1:
            name = first + second
        elif style == 2:
            name = random.choice(PREFIXES) + first + random.choice(SUFFIXES)
        elif style == 3:
            name = first + "_" + second
        else:
            name = first + second[:3] + random.choice(["", "x", "7", "xo"])
        name = name.lower()
        if valid_username(name):
            found.add(name)
    names = list(found)
    if short:
        names.sort(key=len)
    return names[:count]


def main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💎 Красивые имена", callback_data="generate")],
        [InlineKeyboardButton("⚡ Короткие имена", callback_data="short")],
        [InlineKeyboardButton("🔍 Проверить имя", callback_data="check_prompt")],
        [InlineKeyboardButton("❤️ Избранное", callback_data="favorites")],
        [InlineKeyboardButton("ℹ️ Как это работает", callback_data="info")],
    ])


def user_favorites(context: ContextTypes.DEFAULT_TYPE) -> list[str]:
    return context.user_data.setdefault("favorites", [])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Привет! Я Username Hunter 💎\n\n"
        "Помогу придумать стильные Telegram-юзернеймы и открыть их для проверки.",
        reply_markup=main_keyboard(),
    )


async def show_names(target, context: ContextTypes.DEFAULT_TYPE, short: bool = False) -> None:
    names = generate_names(8, short=short)
    lines = []
    keyboard = []
    for name in names:
        lines.append(f"• @{name}")
        keyboard.append([
            InlineKeyboardButton("❤️ " + name, callback_data="fav:" + name),
            InlineKeyboardButton("Открыть", url=f"https://t.me/{quote(name)}"),
        ])
    keyboard.append([
        InlineKeyboardButton(
            "🔄 Ещё варианты",
            callback_data="short" if short else "generate",
        )
    ])
    keyboard.append([InlineKeyboardButton("⬅️ Главное меню", callback_data="home")])
    await target.reply_text(
        "Вот идеи для тебя:\n\n"
        + "\n".join(lines)
        + "\n\nНажми «Открыть», чтобы проверить имя в Telegram. "
        "Это идеи, а не подтверждённый список свободных имён.",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "home":
        await query.message.reply_text("Главное меню:", reply_markup=main_keyboard())
    elif data == "generate":
        await show_names(query.message, context)
    elif data == "short":
        await show_names(query.message, context, short=True)
    elif data == "check_prompt":
        context.user_data["waiting_for_name"] = True
        await query.message.reply_text(
            "Отправь юзернейм без @. Я проверю формат и дам ссылку для проверки в Telegram."
        )
    elif data == "favorites":
        favorites = user_favorites(context)
        if not favorites:
            await query.message.reply_text(
                "Избранное пока пустое ❤️", reply_markup=main_keyboard()
            )
        else:
            rows = [
                [InlineKeyboardButton("@" + name, url=f"https://t.me/{quote(name)}")]
                for name in favorites
            ]
            rows.append([InlineKeyboardButton("⬅️ Главное меню", callback_data="home")])
            await query.message.reply_text(
                "Твои избранные имена:", reply_markup=InlineKeyboardMarkup(rows)
            )
    elif data == "info":
        await query.message.reply_text(
            "Я генерирую варианты из сочетаний слов. Telegram Bot API не предоставляет "
            "официальный метод проверки доступности любого произвольного username. "
            "Поэтому кнопка «Открыть» ведёт в Telegram для окончательной проверки. "
            "Ссылка сама по себе не гарантирует, что имя свободно.",
            reply_markup=main_keyboard(),
        )
    elif data.startswith("fav:"):
        name = data.split(":", 1)[1]
        favorites = user_favorites(context)
        if name not in favorites:
            favorites.append(name)
        await query.message.reply_text(f"Добавил @{name} в избранное ❤️")


async def text_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.user_data.get("waiting_for_name"):
        await update.message.reply_text(
            "Выбери действие в меню 👇", reply_markup=main_keyboard()
        )
        return

    context.user_data["waiting_for_name"] = False
    name = update.message.text.strip().lstrip("@")
    if not valid_username(name):
        await update.message.reply_text(
            "Неподходящий формат. Используй 5–32 символа: латинские буквы, цифры и _."
        )
        return

    await update.message.reply_text(
        f"Имя @{name} подходит по формату.\n"
        "Я не могу достоверно подтвердить его свободность через Bot API. "
        "Открой Telegram и проверь окончательно:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton(
                "🔎 Открыть в Telegram", url=f"https://t.me/{quote(name)}"
            )],
            [InlineKeyboardButton("⬅️ Главное меню", callback_data="home")],
        ]),
    )


def main() -> None:
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, text_message)
    )
    app.run_polling()


if __name__ == "__main__":
    main()

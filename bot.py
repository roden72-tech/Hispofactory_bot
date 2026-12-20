import json
import logging
import os

from telegram import KeyboardButton, ReplyKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "884794993"))
CATALOG_PATH = os.path.join(os.path.dirname(__file__), "data", "catalog.json")

SPORT_KEYBOARD = ReplyKeyboardMarkup(
    [["Баскетбол", "Теннис", "Волейбол", "Бадминтон", "Фитнес"]],
    resize_keyboard=True,
)
VOLUME_KEYBOARD = ReplyKeyboardMarkup(
    [["До 20 комплектов", "20–100 комплектов", "Более 100 комплектов"]],
    resize_keyboard=True,
)
TIME_KEYBOARD = ReplyKeyboardMarkup(
    [["В ближайшие 2 недели", "В этом месяце", "Позже / пока изучаю"]],
    resize_keyboard=True,
)
SHARE_KEYBOARD = ReplyKeyboardMarkup([["Поделиться номером"]], resize_keyboard=True)

STEP_SPORT = "sport"
STEP_VOLUME = "volume"
STEP_TIME = "time"
STEP_NAME = "name"
STEP_PHONE = "phone"

STEP_ORDER = [STEP_SPORT, STEP_VOLUME, STEP_TIME, STEP_NAME, STEP_PHONE]
STEP_TITLES = {
    STEP_SPORT: "Вид спорта",
    STEP_VOLUME: "Объём заказа",
    STEP_TIME: "Сроки",
    STEP_NAME: "Имя",
    STEP_PHONE: "Телефон",
}


def load_catalog():
    try:
        with open(CATALOG_PATH, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        logger.exception("Не удалось прочитать каталог")
        return {"items": []}


def next_step(step):
    if step is None:
        return STEP_SPORT
    try:
        idx = STEP_ORDER.index(step)
    except ValueError:
        return STEP_SPORT
    return STEP_ORDER[idx + 1] if idx + 1 < len(STEP_ORDER) else None


def render_catalog(catalog):
    lines = ["<b>Каталог HISPO</b>", ""]
    for item in catalog.get("items", []):
        title = item.get("title", "Товар")
        price = item.get("price", "—")
        note = item.get("note", "")
        lines.append(f"• <b>{title}</b> — {price}")
        if note:
            lines.append(f"  <i>{note}</i>")
    if len(lines) == 2:
        lines.append("Каталог пока заполняется — оставьте заявку, пришлём прайс.")
    lines.append("")
    lines.append(f"Заявки: {catalog.get('contacts', {}).get('phone', '+7 (901) 517-56-04')}")
    lines.append(f"Почта: {catalog.get('contacts', {}).get('email', 'orders@hispofactory.ru')}")
    return "\n".join(lines)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    catalog = load_catalog()
    context.user_data.clear()
    context.user_data["step"] = STEP_SPORT
    await update.message.reply_text(
        render_catalog(catalog),
        parse_mode="HTML",
        reply_markup=SPORT_KEYBOARD,
    )
    await update.message.reply_text(
        "Оставьте заявку — задам несколько вопросов. Начнём с вида спорта:",
        reply_markup=SPORT_KEYBOARD,
    )


async def catalog_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        render_catalog(load_catalog()), parse_mode="HTML", reply_markup=SPORT_KEYBOARD
    )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    step = context.user_data.get("step")
    text = (update.message.text or "").strip()
    if step is None:
        await update.message.reply_text(
            "Нажмите /start, чтобы оставить заявку.", reply_markup=SPORT_KEYBOARD
        )
        return

    if step == STEP_PHONE:
        phone = text
        if update.message.contact is not None:
            phone = update.message.contact.phone_number
        context.user_data["phone"] = phone
        await send_application(update, context)
        return

    context.user_data[step] = text
    upcoming = next_step(step)
    if upcoming is None:
        await send_application(update, context)
        return

    prompt = {
        STEP_SPORT: "Отлично. Сколько комплектов нужно?",
        STEP_VOLUME: "Понял. Когда планируете закупку?",
        STEP_TIME: "Хорошо. Как к вам обращаться?",
        STEP_NAME: "Остался телефон — можно отправить его кнопкой ниже или написать текстом.",
    }[upcoming]
    keyboards = {
        STEP_SPORT: SPORT_KEYBOARD,
        STEP_VOLUME: VOLUME_KEYBOARD,
        STEP_TIME: TIME_KEYBOARD,
        STEP_NAME: SHARE_KEYBOARD,
    }
    await update.message.reply_text(prompt, reply_markup=keyboards[upcoming])


async def handle_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("step") != STEP_PHONE:
        return
    context.user_data["phone"] = update.message.contact.phone_number
    await send_application(update, context)


async def send_application(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = context.user_data
    text = (
        "<b>Новая заявка HISPO</b>\n\n"
        f"Вид спорта: {data.get(STEP_SPORT, '—')}\n"
        f"Объём: {data.get(STEP_VOLUME, '—')}\n"
        f"Сроки: {data.get(STEP_TIME, '—')}\n"
        f"Имя: {data.get(STEP_NAME, '—')}\n"
        f"Телефон: {data.get(STEP_PHONE, '—')}\n"
        f"\nTelegram: @{update.effective_user.username or update.effective_user.first_name}"
    )
    try:
        await context.bot.send_message(chat_id=ADMIN_ID, text=text, parse_mode="HTML")
        delivered = True
    except Exception:
        logger.exception("Не удалось отправить заявку администратору")
        delivered = False

    context.user_data.clear()
    if delivered:
        await update.message.reply_text(
            "Спасибо! Заявка отправлена менеджеру, свяжемся в ближайшее время.",
            reply_markup=ReplyKeyboardMarkup(remove_keyboard=True),
        )
    else:
        await update.message.reply_text(
            "Заявку собрал, но передать менеджеру не удалось. Позвоните, пожалуйста, "
            "по телефону +7 (901) 517-56-04 — или попробуйте ещё раз.",
            reply_markup=ReplyKeyboardMarkup(remove_keyboard=True),
        )


async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Не понял сообщение. Нажмите /start, чтобы начать заново.",
        reply_markup=SPORT_KEYBOARD,
    )


def main():
    if not TOKEN:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("catalog", catalog_cmd))
    app.add_handler(MessageHandler(filters.CONTACT, handle_contact))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
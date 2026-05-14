import logging
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ContextTypes, ConversationHandler
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz
from config import Config
from db import Database
from notifications import send_notifications

# Logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Conversation states
(
    ASK_NAME, ASK_EMAIL,                          # Onboarding
    ADD_EVENT_NAME, ADD_PERSON_NAME, ADD_DATE,    # /add
    EDIT_SELECT, EDIT_FIELD, EDIT_VALUE,          # /edit
    DELETE_SELECT,                                 # /delete
) = range(9)

IST = pytz.timezone("Asia/Kolkata")
db = Database()


# ─────────────────────────── /start ───────────────────────────

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user = db.get_user(user_id)
    if user:
        await update.message.reply_text(
            f"👋 Welcome back, *{user['name']}*!\n\n"
            "Use /add to add an event, /list to see your events, "
            "/edit to edit, /delete to delete.",
            parse_mode="Markdown"
        )
        return ConversationHandler.END
    await update.message.reply_text(
        "👋 Welcome to *Event Reminder Bot*!\n\n"
        "I'll remind you about your events on Telegram & Gmail.\n\n"
        "First, what's your name?",
        parse_mode="Markdown"
    )
    return ASK_NAME


async def ask_email(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["name"] = update.message.text.strip()
    await update.message.reply_text(
        f"Nice to meet you, *{ctx.user_data['name']}*! 🎉\n\nWhat's your Gmail address?",
        parse_mode="Markdown"
    )
    return ASK_EMAIL


async def save_user(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    email = update.message.text.strip()
    if "@" not in email:
        await update.message.reply_text("⚠️ That doesn't look like a valid email. Try again:")
        return ASK_EMAIL
    db.create_user(update.effective_user.id, ctx.user_data["name"], email)
    await update.message.reply_text(
        f"✅ You're all set, *{ctx.user_data['name']}*!\n\n"
        "Use /add to add your first event 🎂",
        parse_mode="Markdown"
    )
    return ConversationHandler.END


# ─────────────────────────── /add ───────────────────────────

async def add_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not db.get_user(update.effective_user.id):
        await update.message.reply_text("Please /start first to set up your account.")
        return ConversationHandler.END
    await update.message.reply_text("📝 What's the event name? (e.g. Birthday, Anniversary, Festival)")
    return ADD_EVENT_NAME


async def add_event_name(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["event_name"] = update.message.text.strip()
    await update.message.reply_text("👤 Whose event is this? (e.g. John, Mom, Self)")
    return ADD_PERSON_NAME


async def add_person_name(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["person_name"] = update.message.text.strip()
    await update.message.reply_text(
        "📅 What's the date?\nFormat: DD-MM (e.g. 25-12 for Dec 25)"
    )
    return ADD_DATE


async def add_date(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    date_str = update.message.text.strip()
    try:
        day, month = map(int, date_str.split("-"))
        if not (1 <= day <= 31 and 1 <= month <= 12):
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ Invalid date. Please use DD-MM format (e.g. 25-12):")
        return ADD_DATE

    db.add_event(
        user_id=update.effective_user.id,
        event_name=ctx.user_data["event_name"],
        person_name=ctx.user_data["person_name"],
        day=day,
        month=month
    )
    await update.message.reply_text(
        f"✅ Saved! I'll remind you about *{ctx.user_data['person_name']}'s {ctx.user_data['event_name']}* "
        f"on {day:02d}-{month:02d} every year! 🎉",
        parse_mode="Markdown"
    )
    return ConversationHandler.END


# ─────────────────────────── /list ───────────────────────────

async def list_events(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not db.get_user(user_id):
        await update.message.reply_text("Please /start first.")
        return
    events = db.get_events(user_id)
    if not events:
        await update.message.reply_text("📭 You have no events yet. Use /add to add one!")
        return
    text = "📋 *Your Events:*\n\n"
    for i, e in enumerate(events, 1):
        text += f"{i}. *{e['person_name']}'s {e['event_name']}* — {e['day']:02d}-{e['month']:02d}\n"
    await update.message.reply_text(text, parse_mode="Markdown")


# ─────────────────────────── /delete ───────────────────────────

async def delete_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    events = db.get_events(user_id)
    if not events:
        await update.message.reply_text("📭 No events to delete.")
        return ConversationHandler.END
    ctx.user_data["events"] = events
    text = "🗑️ Which event do you want to delete?\n\n"
    for i, e in enumerate(events, 1):
        text += f"{i}. {e['person_name']}'s {e['event_name']} ({e['day']:02d}-{e['month']:02d})\n"
    text += "\nReply with the number:"
    await update.message.reply_text(text)
    return DELETE_SELECT


async def delete_confirm(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        idx = int(update.message.text.strip()) - 1
        events = ctx.user_data["events"]
        if idx < 0 or idx >= len(events):
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ Invalid number. Try again:")
        return DELETE_SELECT
    event = events[idx]
    db.delete_event(event["id"])
    await update.message.reply_text(
        f"✅ Deleted *{event['person_name']}'s {event['event_name']}*.", parse_mode="Markdown"
    )
    return ConversationHandler.END


# ─────────────────────────── /edit ───────────────────────────

async def edit_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    events = db.get_events(user_id)
    if not events:
        await update.message.reply_text("📭 No events to edit.")
        return ConversationHandler.END
    ctx.user_data["events"] = events
    text = "✏️ Which event do you want to edit?\n\n"
    for i, e in enumerate(events, 1):
        text += f"{i}. {e['person_name']}'s {e['event_name']} ({e['day']:02d}-{e['month']:02d})\n"
    text += "\nReply with the number:"
    await update.message.reply_text(text)
    return EDIT_SELECT


async def edit_select(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        idx = int(update.message.text.strip()) - 1
        events = ctx.user_data["events"]
        if idx < 0 or idx >= len(events):
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ Invalid number. Try again:")
        return EDIT_SELECT
    ctx.user_data["edit_event"] = events[idx]
    await update.message.reply_text(
        "What do you want to edit?\n\n"
        "1. Event name\n2. Person name\n3. Date\n\nReply with the number:"
    )
    return EDIT_FIELD


async def edit_field(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    choice = update.message.text.strip()
    fields = {"1": "event_name", "2": "person_name", "3": "date"}
    if choice not in fields:
        await update.message.reply_text("⚠️ Please reply with 1, 2, or 3:")
        return EDIT_FIELD
    ctx.user_data["edit_field"] = fields[choice]
    prompts = {
        "event_name": "Enter the new event name:",
        "person_name": "Enter the new person name:",
        "date": "Enter the new date (DD-MM):"
    }
    await update.message.reply_text(prompts[fields[choice]])
    return EDIT_VALUE


async def edit_value(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    value = update.message.text.strip()
    field = ctx.user_data["edit_field"]
    event = ctx.user_data["edit_event"]

    if field == "date":
        try:
            day, month = map(int, value.split("-"))
            if not (1 <= day <= 31 and 1 <= month <= 12):
                raise ValueError
            db.update_event(event["id"], day=day, month=month)
        except ValueError:
            await update.message.reply_text("⚠️ Invalid date. Use DD-MM format:")
            return EDIT_VALUE
    else:
        db.update_event(event["id"], **{field: value})

    await update.message.reply_text("✅ Event updated!", parse_mode="Markdown")
    return ConversationHandler.END


# ─────────────────────────── cancel ───────────────────────────

async def cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Cancelled.")
    return ConversationHandler.END


# ─────────────────────────── main ───────────────────────────

def main():
    db.init_db()

    app = Application.builder().token(Config.TELEGRAM_BOT_TOKEN).build()

    onboarding = ConversationHandler(
    entry_points=[CommandHandler("start", start)],
    per_message=False,
    per_chat=True,
        states={
            ASK_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_email)],
            ASK_EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, save_user)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    add_conv = ConversationHandler(
        entry_points=[CommandHandler("add", add_start)],
    per_message=False,
    per_chat=True,
        states={
            ADD_EVENT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_event_name)],
            ADD_PERSON_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_person_name)],
            ADD_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_date)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    delete_conv = ConversationHandler(
        entry_points=[CommandHandler("delete", delete_start)],
        states={
            DELETE_SELECT: [MessageHandler(filters.TEXT & ~filters.COMMAND, delete_confirm)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    edit_conv = ConversationHandler(
	entry_points=[CommandHandler("delete", delete_start)],
        states={
            EDIT_SELECT: [MessageHandler(filters.TEXT & ~filters.COMMAND, edit_select)],
            EDIT_FIELD: [MessageHandler(filters.TEXT & ~filters.COMMAND, edit_field)],
            EDIT_VALUE: [MessageHandler(filters.TEXT & ~filters.COMMAND, edit_value)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(onboarding)
    app.add_handler(add_conv)
    app.add_handler(CommandHandler("list", list_events))
    app.add_handler(delete_conv)
    app.add_handler(edit_conv)

    # APScheduler — IST timezone
    scheduler = AsyncIOScheduler(timezone=IST)
    scheduler.add_job(
        send_notifications, CronTrigger(hour=9, minute=0, timezone=IST),
        args=[app.bot, "morning"]
    )
    scheduler.add_job(
        send_notifications, CronTrigger(hour=23, minute=30, timezone=IST),
        args=[app.bot, "night"]
    )
    scheduler.start()
    logger.info("Scheduler started — 9:00 AM & 11:30 PM IST")

    logger.info("Bot running...")
    app.run_polling()


if __name__ == "__main__":
    main()

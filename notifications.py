import boto3
import logging
from datetime import datetime, timedelta
import pytz
from db import Database
from config import Config

logger = logging.getLogger(__name__)
IST = pytz.timezone("Asia/Kolkata")
db = Database()


async def send_notifications(bot, notification_type: str):
    """
    notification_type: 'morning' (9 AM) or 'night' (11:30 PM)
    Fires for events happening TOMORROW.
    """
    tomorrow = datetime.now(IST) + timedelta(days=1)
    day = tomorrow.day
    month = tomorrow.month

    events = db.get_tomorrow_events(day, month)
    if not events:
        logger.info(f"[{notification_type}] No events for {day:02d}-{month:02d}")
        return

    for event in events:
        tg_msg, email_subject, email_body = build_messages(event, notification_type)

        # Telegram
        try:
            await bot.send_message(chat_id=event["user_id"], text=tg_msg, parse_mode="Markdown")
            logger.info(f"Telegram sent to {event['user_id']} for {event['person_name']}")
        except Exception as e:
            logger.error(f"Telegram error: {e}")

        # Gmail via SES
        try:
            send_email(event["email"], email_subject, email_body)
            logger.info(f"Email sent to {event['email']} for {event['person_name']}")
        except Exception as e:
            logger.error(f"SES error: {e}")


def build_messages(event, notification_type):
    person = event["person_name"]
    evt = event["event_name"]

    if notification_type == "morning":
        tg_msg = f"🌅 *Good morning!*\n\nTomorrow is *{person}'s {evt}*! Don't forget to wish them! 🎉"
        subject = f"Reminder: Tomorrow is {person}'s {evt}!"
        body = (
            f"Hi {event['user_name']},\n\n"
            f"This is your morning reminder that tomorrow is {person}'s {evt}!\n\n"
            f"Don't forget to wish them! 🎉\n\n"
            f"— Event Reminder Bot"
        )
    else:  # night
        tg_msg = f"🕛 *Heads up!*\n\nAfter 30 minutes it's *{person}'s {evt}*! Get ready to wish them! 🎂"
        subject = f"30 minutes left! {person}'s {evt} starts soon!"
        body = (
            f"Hi {event['user_name']},\n\n"
            f"Just 30 minutes to go — {person}'s {evt} starts at midnight!\n\n"
            f"Time to send that wish! 🎂\n\n"
            f"— Event Reminder Bot"
        )

    return tg_msg, subject, body


def send_email(to_email, subject, body):
    ses = boto3.client(
        "ses",
        region_name=Config.AWS_REGION,
        aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
    )
    ses.send_email(
        Source=Config.SES_SENDER_EMAIL,
        Destination={"ToAddresses": [to_email]},
        Message={
            "Subject": {"Data": subject},
            "Body": {"Text": {"Data": body}},
        }
    )

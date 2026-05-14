import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

    DB_HOST     = os.getenv("DB_HOST")
    DB_USER     = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_NAME     = os.getenv("DB_NAME", "eventbot")
    DB_PORT     = int(os.getenv("DB_PORT", 3306))

    AWS_REGION            = os.getenv("AWS_REGION", "ap-south-1")
    AWS_ACCESS_KEY_ID     = os.getenv("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
    SES_SENDER_EMAIL      = os.getenv("SES_SENDER_EMAIL")

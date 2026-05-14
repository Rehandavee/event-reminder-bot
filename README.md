# 🔔 Event Reminder Bot

A Telegram bot that reminds you about any event (birthdays, anniversaries, etc.) via **Telegram + Gmail**.

---

## Features

- Add any event: Birthday, Anniversary, Festival, etc.
- Stores data in **AWS RDS (MySQL)**
- Sends reminders via **Telegram + Gmail (AWS SES)**
- **9:00 AM IST** — morning reminder (day before)
- **11:30 PM IST** — night reminder (30 min before midnight)
- Events **auto-repeat every year**
- Multi-user support — each user sees only their own events

## Commands

| Command | Description |
|---------|-------------|
| `/start` | Onboard & set up your account |
| `/add` | Add a new event |
| `/list` | View all your events |
| `/edit` | Edit an event |
| `/delete` | Delete an event |
| `/cancel` | Cancel current action |

---

## Setup

### 1. Create Telegram Bot
- Message [@BotFather](https://t.me/BotFather) on Telegram
- Use `/newbot` and follow steps
- Copy the **bot token**

### 2. Set Up AWS RDS (MySQL)
- Create a MySQL instance on AWS RDS
- Note your endpoint, username, password
- Make sure port 3306 is open to your server

### 3. Set Up AWS SES
- Go to AWS SES console
- Verify your sender email address
- If in sandbox mode, also verify recipient emails (or request production access)

### 4. Configure Environment
```bash
cp .env.example .env
# Fill in all values in .env
```

### 5. Install & Run
```bash
pip install -r requirements.txt
python bot.py
```

The bot will:
- Auto-create the database tables on first run
- Start polling for Telegram messages
- Schedule notifications at 9:00 AM & 11:30 PM IST

---

## Project Structure

```
event-reminder-bot/
├── bot.py            # Main bot — commands + scheduler
├── db.py             # MySQL database operations
├── notifications.py  # Telegram + SES email sending
├── config.py         # Environment variable loader
├── requirements.txt
├── .env.example
└── README.md
```

---

## How Notifications Work

```
APScheduler (9:00 AM IST)   →  checks RDS for tomorrow's events
                             →  sends Telegram message to user
                             →  sends Gmail via AWS SES

APScheduler (11:30 PM IST)  →  same flow, different message
```

Notifications fire **the day before** each event, every year automatically.

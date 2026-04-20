# Telegram Booking Bot

A Telegram bot for appointments and customer inquiries management.

## Overview

Ready-to-use booking bot demonstrating:
- Appointment booking system
- Question/ inquiry handling
- Manager dashboard
- User notifications
- Inline reply keyboard

## Features

- Make appointment with date, time, name, phone
- Ask question functionality
- Accept/Reject appointments
- Direct messaging between manager and users
- FSM-based conversation flow

## Tech Stack

- Python
- aiogram 3.x

## Setup

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create `.env`:
```
BOT_TOKEN=your_bot_token
MANAGER_ID=your_telegram_user_id
```

Run:
```bash
python main.py
```

## Customization

- Modify appointment form fields
- Add more conversation states
- Connect to database
- Add notifications

## Demo

Works out of the box. Deploy for booking services, consultations, or customer support.
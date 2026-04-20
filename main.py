import asyncio
from datetime import datetime
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import BOT_TOKEN, MANAGER_ID

router = Router()
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

pending_applications = {}

class ApplicationForm(StatesGroup):
    waiting_date = State()
    waiting_time = State()
    waiting_name = State()
    waiting_phone = State()

class ManagerReply(StatesGroup):
    waiting_message = State()

class AskQuestion(StatesGroup):
    waiting_question = State()

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Welcome to our booking service! 📅\n\n"
        "Choose an option:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Make an appointment")],
                [KeyboardButton(text="Ask a question")]
            ],
            resize_keyboard=True
        )
    )

@router.message(F.text == "Make an appointment")
async def start_booking(message: Message, state: FSMContext):
    await message.answer("Please enter the date for your appointment (e.g., 25.04.2026):")
    await state.set_state(ApplicationForm.waiting_date)

@router.message(F.text == "Ask a question")
async def start_question(message: Message, state: FSMContext):
    await message.answer("Please enter your question:")
    await state.set_state(AskQuestion.waiting_question)

@router.message(StateFilter(AskQuestion.waiting_question))
async def get_question(message: Message, state: FSMContext):
    await state.clear()
    
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✉️ Reply", callback_data=f"reply_{message.from_user.id}")]
        ]
    )

    await bot.send_message(
        MANAGER_ID,
        f"❓ New Question from User\n\n"
        f"👤 Username: @{message.from_user.username or 'No username'}\n"
        f"🆔 ID: {message.from_user.id}\n"
        f"\n{message.text}",
        reply_markup=keyboard
    )

    await message.answer(
        "Your question has been sent to our manager. "
        "We will respond shortly!"
    )

@router.message(StateFilter(ApplicationForm.waiting_date))
async def get_date(message: Message, state: FSMContext):
    await state.update_data(date=message.text)
    await message.answer("Please enter the time for your appointment (e.g., 14:00):")
    await state.set_state(ApplicationForm.waiting_time)

@router.message(StateFilter(ApplicationForm.waiting_time))
async def get_time(message: Message, state: FSMContext):
    await state.update_data(time=message.text)
    await message.answer("Please enter your full name:")
    await state.set_state(ApplicationForm.waiting_name)

@router.message(StateFilter(ApplicationForm.waiting_name))
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Please enter your phone number:")
    await state.set_state(ApplicationForm.waiting_phone)

@router.message(StateFilter(ApplicationForm.waiting_phone))
async def get_phone(message: Message, state: FSMContext):
    await state.update_data(phone=message.text)
    user_data = await state.get_data()
    await state.clear()

    application_id = f"{message.from_user.id}_{datetime.now().timestamp()}"
    pending_applications[application_id] = {
        "user_id": message.from_user.id,
        "name": user_data["name"],
        "phone": user_data["phone"],
        "date": user_data["date"],
        "time": user_data["time"]
    }

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Accept", callback_data=f"accept_{application_id}"),
                InlineKeyboardButton(text="❌ Reject", callback_data=f"reject_{application_id}"),
                InlineKeyboardButton(text="✉️ Write", callback_data=f"write_{application_id}")
            ]
        ]
    )

    await bot.send_message(
        MANAGER_ID,
        f"📋 New Appointment Request\n\n"
        f"👤 Name: {user_data['name']}\n"
        f"📞 Phone: {user_data['phone']}\n"
        f"📅 Date: {user_data['date']}\n"
        f"⏰ Time: {user_data['time']}\n"
        f"\nCustomer: @{message.from_user.username or 'No username'} (ID: {message.from_user.id})",
        reply_markup=keyboard
    )

    await message.answer(
        "Thank you! Your request has been sent to our manager. "
        "We will contact you shortly with a response."
    )

@router.callback_query(F.data.startswith("accept_"))
async def accept_application(callback: CallbackQuery):
    app_id = callback.data.replace("accept_", "")
    if app_id not in pending_applications:
        await callback.answer("Application not found", show_alert=True)
        return

    app = pending_applications[app_id]
    await bot.send_message(
        app["user_id"],
        f"✅ Your appointment has been confirmed!\n\n"
        f"📅 Date: {app['date']}\n"
        f"⏰ Time: {app['time']}\n\n"
        f"We look forward to seeing you!"
    )
    await callback.answer("Application accepted", show_alert=True)
    await callback.message.delete()

@router.callback_query(F.data.startswith("reject_"))
async def reject_application(callback: CallbackQuery):
    app_id = callback.data.replace("reject_", "")
    if app_id not in pending_applications:
        await callback.answer("Application not found", show_alert=True)
        return

    app = pending_applications[app_id]
    await bot.send_message(
        app["user_id"],
        "❌ Unfortunately, your appointment request has been declined.\n\n"
        "Please try booking for a different time or contact us for more details."
    )
    await callback.answer("Application rejected", show_alert=True)
    await callback.message.delete()

@router.callback_query(F.data.startswith("write_"))
async def ask_manager_message(callback: CallbackQuery, state: FSMContext):
    app_id = callback.data.replace("write_", "")
    await state.update_data(application_id=app_id, is_application=True)
    await callback.message.answer("Please enter your message to the customer:")
    await callback.answer()
    await state.set_state(ManagerReply.waiting_message)

@router.message(StateFilter(ManagerReply.waiting_message))
async def send_manager_message(message: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()

    if data.get("is_application"):
        app_id = data["application_id"]
        if app_id in pending_applications:
            app = pending_applications[app_id]
            await bot.send_message(
                app["user_id"],
                f"📬 Message from manager:\n\n{message.text}"
            )
            await message.answer("Message sent to customer!")
        else:
            await message.answer("Application not found")
    else:
        user_id = data.get("user_id")
        if user_id:
            await bot.send_message(
                user_id,
                f"📬 Message from manager:\n\n{message.text}"
            )
            await message.answer("Message sent to customer!")
        else:
            await message.answer("User not found")

@router.message()
async def handle_other_messages(message: Message):
    if message.from_user.id == MANAGER_ID:
        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✉️ Reply", callback_data=f"reply_{message.from_user.id}")]
        ]
    )

    await bot.send_message(
        MANAGER_ID,
        f"💬 New message from user:\n\n"
        f"👤 Username: @{message.from_user.username or 'No username'}\n"
        f"🆔 ID: {message.from_user.id}\n"
        f"\n{message.text}",
        reply_markup=keyboard
    )

    await message.answer("Your message has been sent to our manager. We will respond shortly!")

@router.callback_query(F.data.startswith("reply_"))
async def reply_to_user(callback: CallbackQuery, state: FSMContext):
    user_id = int(callback.data.replace("reply_", ""))
    await state.update_data(user_id=user_id, is_application=False)
    await callback.message.answer("Enter your message to the user:")
    await callback.answer()
    await state.set_state(ManagerReply.waiting_message)

async def main():
    dp.include_router(router)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
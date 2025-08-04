from aiogram import Bot, Dispatcher, types, executor
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
import re
import asyncio
from telethon.sync import TelegramClient
from telethon.errors import ChannelInvalidError, UsernameNotOccupiedError
from db import init_db, set_lang, get_lang
from language import lang_data

API_ID = '25338554'         # ← أدخل API ID الخاص بك
API_HASH = 'cc87ca1a27bf36404717beb8031c3034'     # ← أدخل API HASH الخاص بك
API_TOKEN = '8069876803:AAEoqwWtPku65ccYR-T3TgENE-5oep7w8zU'   # ← أدخل توكن البوت الخاص بك

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)
init_db()

def get_keyboard(lang):
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    button = "🔄 تغيير اللغة" if lang == "ar" else "🔄 Change Language"
    keyboard.add(KeyboardButton(button))
    return keyboard

@dp.message_handler(commands=['start'])
async def start_cmd(message: types.Message):
    user_id = message.from_user.id
    lang = get_lang(user_id)
    set_lang(user_id, lang)
    await message.answer(lang_data[lang]["welcome"], reply_markup=get_keyboard(lang))

@dp.message_handler(lambda msg: msg.text in ["🔄 تغيير اللغة", "🔄 Change Language"])
async def change_language(message: types.Message):
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(KeyboardButton("🇸🇦 العربية"), KeyboardButton("🇬🇧 English"))
    await message.answer(lang_data["ar"]["choose_lang"], reply_markup=keyboard)

@dp.message_handler(lambda msg: msg.text in ["🇸🇦 العربية", "🇬🇧 English"])
async def set_language(message: types.Message):
    user_id = message.from_user.id
    lang = "ar" if "العربية" in message.text else "en"
    set_lang(user_id, lang)
    await message.answer(lang_data[lang]["set_lang"], reply_markup=get_keyboard(lang))

@dp.message_handler()
async def handle_links(message: types.Message):
    user_id = message.from_user.id
    lang = get_lang(user_id)
    text = message.text.strip()

    match = re.search(r'(https://t.me/([\w\d_]+))', text)
    if not match:
        await message.answer(lang_data[lang]['send_link'])
        return

    tg_link = match.group(1)
    channel_username = match.group(2)

    loading_msg = await message.answer(lang_data[lang]["analyzing"])
    await asyncio.sleep(1)

    try:
        async with TelegramClient('session', API_ID, API_HASH) as client:
            entity = await client.get_entity(channel_username)

            # ✅ التعديل هنا: التأكد أن القيمة ليست None
            participants = getattr(entity, 'participants_count', None) or 0

            # الحصول على آخر 10 منشورات وتحليل عدد المشاهدات
            messages = await client.get_messages(entity, limit=10)
            views = [msg.views for msg in messages if msg.views]
            avg_views = sum(views) // len(views) if views else 0

            engagement_rate = round((avg_views / participants) * 100, 2) if participants else 0
            fake_followers = participants - avg_views

            suspicious_keywords = [
                "ربح", "استثمار", "أرباح", "مضمون", "دعم فوري", "تحويل الأموال", "سحب الأرباح",
                "profit", "guaranteed", "investment", "earn", "instant payout", "bit.ly", "t.me/joinchat"
            ]
            suspicious_found = [kw for kw in suspicious_keywords if kw.lower() in text.lower()]

            if engagement_rate < 2 or fake_followers > (participants * 0.8) or suspicious_found:
                verdict = lang_data[lang]["verdict_scam"]
            elif 2 <= engagement_rate < 10 or suspicious_found:
                verdict = lang_data[lang]["verdict_warning"]
            else:
                verdict = lang_data[lang]["verdict_safe"]

            if lang == "ar":
                report = f"""📊 نتائج فحص الرابط:

📎 الرابط: {tg_link}
👥 عدد الأعضاء التقريبي: {participants}
📉 التفاعل الحقيقي المقدّر: {avg_views}
📊 نسبة التفاعل: {engagement_rate}%
🤖 المتابعون الوهميون (تقديري): {fake_followers}

"""
                if suspicious_found:
                    report += "🚨 كلمات مشبوهة تم رصدها:\n- " + "\n- ".join(suspicious_found) + "\n\n"
            else:
                report = f"""📊 Scan Results:

📎 Link: {tg_link}
👥 Estimated Members: {participants}
📉 Estimated Real Engagement: {avg_views}
📊 Engagement Rate: {engagement_rate}%
🤖 Estimated Fake Followers: {fake_followers}

"""
                if suspicious_found:
                    report += "🚨 Suspicious keywords found:\n- " + "\n- ".join(suspicious_found) + "\n\n"

            report += verdict
            await loading_msg.edit_text(report)

    except (ChannelInvalidError, UsernameNotOccupiedError):
        await message.answer(lang_data[lang]['invalid_link'])

if __name__ == '__main__':
    executor.start_polling(dp, skip_updates=True)

import telebot
import yt_dlp
import os
import uuid
from config import API_TOKEN

bot = telebot.TeleBot(API_TOKEN)

# حافظه موقت برای ذخیره URL ها
user_data = {}


# ---------------- START ----------------
@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(
        message,
        "👋 Send a YouTube link and choose quality."
    )


# ---------------- HANDLE URL ----------------
@bot.message_handler(func=lambda message: True, content_types=['text'])
def handle_url(message):
    url = message.text

    try:
        bot.send_message(message.chat.id, "🔍 Fetching video info...")

        ydl_opts = {'quiet': True, 'skip_download': True}

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

        formats = info.get('formats', [])

        markup = telebot.types.InlineKeyboardMarkup()
        seen = set()

        for f in formats:
            if f.get('vcodec') != 'none' and f.get('height'):

                res = f.get('height')

                if res in seen:
                    continue
                seen.add(res)

                key = str(uuid.uuid4())
                user_data[key] = url

                callback_data = f"dl|{f['format_id']}|{key}"

                btn = telebot.types.InlineKeyboardButton(
                    f"📺 {res}p",
                    callback_data=callback_data
                )

                markup.add(btn)

        bot.send_message(
            message.chat.id,
            "🎬 Choose quality:",
            reply_markup=markup
        )

    except Exception as e:
        bot.reply_to(message, f"❌ Error: {str(e)}")


# ---------------- DOWNLOAD ----------------
@bot.callback_query_handler(func=lambda call: True)
def download(call):
    try:
        _, format_id, key = call.data.split('|')

        url = user_data.get(key)

        if not url:
            bot.send_message(call.message.chat.id, "❌ Session expired. Send link again.")
            return

        file_id = str(uuid.uuid4())
        output_file = f"video_{file_id}.mp4"

        bot.edit_message_text(
            "⬇️ Downloading... Please wait",
            call.message.chat.id,
            call.message.message_id
        )

        ydl_opts = {
            'format': f"{format_id}+bestaudio/best",
            'outtmpl': output_file,
            'merge_output_format': 'mp4'
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        with open(output_file, 'rb') as video:
            bot.send_video(call.message.chat.id, video)

        os.remove(output_file)

        del user_data[key]

    except Exception as e:
        bot.send_message(call.message.chat.id, f"❌ Download failed: {e}")


# ---------------- RUN BOT ----------------
bot.polling(none_stop=True)
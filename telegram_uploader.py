from telegram import Bot

BOT_TOKEN = "8502479976:AAGqCAsJYicUa9vwr0CFWphjZ3punxSv6AY"
CHANNEL_ID = -1003688088902

bot = Bot(token=BOT_TOKEN)

def upload_file_to_telegram(file_path, file_name):
    with open(file_path, "rb") as f:
        msg = bot.send_document(chat_id=CHANNEL_ID, document=f, filename=file_name)
    return msg.document.file_id


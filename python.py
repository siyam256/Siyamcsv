import os
import csv
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# বটের কনফিগারেশন এবং স্টেট স্টোর করার ডিকশনারি
config = {
    "channel_id": None,          
    "interval": 10,              
    "credit_text": "[TCC]\n",    
    "exp_text": "\n\nJoin our channel!", 
    "csv_filename": "polls.csv", 
    "is_sending": False,         # পোল কি এখন পাঠানো হচ্ছে?
    "is_paused": False,          # পোল কি পজ করা আছে?
    "current_index": 0           # কত নম্বর পোল পর্যন্ত পাঠানো হয়েছে তার হিসাব
}

# /start কমান্ড
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome_msg = (
        "🤖 *Telegram Poll Bot এ স্বাগতম!*\n\n"
        "প্রথমে আমাকে আপনার চ্যানেলের এডমিন বানান, তারপর কমান্ডগুলো ব্যবহার করুন:\n"
        "১. ফাইল আপলোড: শুধু CSV ফাইলটি সেন্ড করুন।\n"
        "২. /setchannel @yourchannel : চ্যানেল কানেক্ট করুন।\n"
        "৩. /setdelay 30 : পোল পাঠানোর মাঝে বিরতি (সেকেন্ডে) সেট করুন।\n"
        "৪. /setcredit আপনার টেক্সট : প্রশ্নের শুরুতে ক্রেডিট সেট করুন।\n"
        "৫. /setexp আপনার টেক্সট : ব্যাখ্যার ডিফল্ট টেক্সট সেট করুন।\n"
        "৬. /sendpolls : চ্যানেলে পোল পাঠানো শুরু করুন।\n"
        "৭. /pause : চলমান পোল পাঠানো পজ (Pause) করুন।\n"
        "৮. /resume : পজ করা জায়গা থেকে আবার শুরু (Resume) করুন।\n"
        "৯. /stop : পোল পাঠানো পুরোপুরি বন্ধ করুন এবং রিস্টার্ট করুন।\n"
        "১০. /clear : সেভ করা CSV ফাইল মুছুন।"
    )
    await update.message.reply_text(welcome_msg, parse_mode='Markdown')

# চ্যানেল সেট করার কমান্ড
async def set_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) == 0:
        await update.message.reply_text("সঠিক নিয়ম: /setchannel @yourchannel")
        return
    config["channel_id"] = context.args[0]
    await update.message.reply_text(f"✅ চ্যানেল সেট করা হয়েছে: {config['channel_id']}")

# ডিলি সেট করার কমান্ড
async def set_delay(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        delay = int(context.args[0])
        config["interval"] = delay
        await update.message.reply_text(f"✅ বিরতি সেট করা হয়েছে: {delay} সেকেন্ড।")
    except (IndexError, ValueError):
        await update.message.reply_text("সঠিক নিয়ম: /setdelay 30")

# ক্রেডিট টেক্সট সেট করার কমান্ড
async def set_credit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) == 0:
        config["credit_text"] = ""
        await update.message.reply_text("✅ ক্রেডিট টেক্সট ফাঁকা করা হয়েছে।")
        return
    credit = " ".join(context.args)
    config["credit_text"] = f"{credit}\n"
    await update.message.reply_text(f"✅ ক্রেডিট টেক্সট সেট করা হয়েছে:\n{config['credit_text']}")

# ব্যাখ্যার টেক্সট সেট করার কমান্ড
async def set_exp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) == 0:
        config["exp_text"] = ""
        await update.message.reply_text("✅ ব্যাখ্যার টেক্সট ফাঁকা করা হয়েছে।")
        return
    exp = " ".join(context.args)
    config["exp_text"] = f"\n\n{exp}"
    await update.message.reply_text(f"✅ ব্যাখ্যার টেক্সট সেট করা হয়েছে:\n{config['exp_text']}")

# CSV ফাইল রিসিভ করার হ্যান্ডলার
async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    document = update.message.document
    if not document.file_name.endswith('.csv'):
        await update.message.reply_text("❌ দয়া করে শুধুমাত্র CSV ফাইল দিন।")
        return

    file = await context.bot.get_file(document.file_id)
    await file.download_to_drive(config["csv_filename"])
    config["current_index"] = 0 # নতুন ফাইল দিলে ইনডেক্স জিরো হয়ে যাবে
    await update.message.reply_text("✅ CSV ফাইল সফলভাবে সেভ করা হয়েছে! পোল পাঠাতে /sendpolls কমান্ড দিন।")

# CSV ক্লিয়ার করার কমান্ড
async def clear_csv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if config["is_sending"]:
        await update.message.reply_text("❌ পোল পাঠানো চলমান অবস্থায় ফাইল মুছা যাবে না। আগে /stop দিন।")
        return
        
    if os.path.exists(config["csv_filename"]):
        os.remove(config["csv_filename"])
        config["current_index"] = 0
        await update.message.reply_text("✅ সেভ করা CSV ফাইল সফলভাবে মুছে ফেলা হয়েছে।")
    else:
        await update.message.reply_text("❌ কোনো CSV ফাইল সেভ করা নেই।")

# পোল সেন্ড করার ব্যাকগ্রাউন্ড টাস্ক
async def poll_sender_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        with open(config["csv_filename"], mode='r', encoding='utf-8-sig') as file:
            rows = list(csv.DictReader(file))
        
        total_polls = len(rows)

        while config["current_index"] < total_polls:
            if config["is_paused"]:
                await update.message.reply_text("⏸ পোল পাঠানো পজ (Pause) করা হয়েছে। আবার শুরু করতে /resume দিন।")
                config["is_sending"] = False
                return

            row = rows[config["current_index"]]
            
            # প্রশ্ন তৈরি করা
            question = f"{config['credit_text']}{row['Question']}"
            if len(question) > 300:
                question = question[:297] + "..."

            # অপশন লিস্ট তৈরি করা
            options = [row['Option 1'], row['Option 2'], row['Option 3'], row['Option 4']]
            options = [opt for opt in options if opt.strip() != ""]

            try:
                correct_idx = int(row['Correct Answer (Number)']) - 1
            except ValueError:
                correct_idx = 0 

            # ব্যাখ্যা তৈরি করা
            explanation = f"{row.get('Explanation', '')}{config['exp_text']}".strip()
            if len(explanation) > 200:
                explanation = explanation[:197] + "..."

            # পোল সেন্ড করা
            await context.bot.send_poll(
                chat_id=config["channel_id"],
                question=question,
                options=options,
                type='quiz',
                correct_option_id=correct_idx,
                explanation=explanation if explanation else None
            )
            
            config["current_index"] += 1

            if config["current_index"] >= total_polls:
                await update.message.reply_text("✅ সব পোল পাঠানো শেষ হয়েছে!")
                config["is_sending"] = False
                config["current_index"] = 0
                return

            # পজ রেসপন্সিভ করার জন্য ১ সেকেন্ড করে ওয়েট করা
            for _ in range(config["interval"]):
                if config["is_paused"]:
                    break
                await asyncio.sleep(1)

    except Exception as e:
        await update.message.reply_text(f"❌ পোল পাঠানোর সময় এরর হয়েছে: {e}")
        config["is_sending"] = False

# পোল সেন্ড করার কমান্ড
async def send_polls(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not config["channel_id"]:
        await update.message.reply_text("❌ চ্যানেল সেট করা নেই! আগে /setchannel @yourchannel ব্যবহার করুন।")
        return
    if not os.path.exists(config["csv_filename"]):
        await update.message.reply_text("❌ কোনো CSV ফাইল নেই! আগে একটি CSV ফাইল আপলোড করুন।")
        return
    if config["is_sending"]:
        await update.message.reply_text("⚠️ ইতিমধ্যেই পোল পাঠানো চলছে! বন্ধ করতে চাইলে /stop দিন বা পজ করতে /pause দিন।")
        return
    if config["current_index"] > 0:
        await update.message.reply_text("⚠️ আগের কিছু পোল বাকি আছে! সেখান থেকে শুরু করতে /resume দিন। আর একদম প্রথম থেকে শুরু করতে চাইলে আগে /stop দিন, তারপর /sendpolls দিন।")
        return

    config["is_sending"] = True
    config["is_paused"] = False
    await update.message.reply_text(f"🚀 {config['channel_id']} চ্যানেলে পোল পাঠানো শুরু হচ্ছে...")
    asyncio.create_task(poll_sender_task(update, context))

# পজ করার কমান্ড
async def pause_polls(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if config["is_sending"]:
        config["is_paused"] = True
        # মেসেজটি poll_sender_task থেকে যাবে
    else:
        await update.message.reply_text("❌ বর্তমানে কোনো পোল পাঠানো হচ্ছে না।")

# রিজিউম করার কমান্ড
async def resume_polls(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if config["is_sending"]:
        await update.message.reply_text("⚠️ পোল পাঠানো তো ইতিমধ্যেই চলছে!")
        return
    if config["current_index"] == 0:
        await update.message.reply_text("❌ রিজিউম করার মতো কোনো পোল বাকি নেই। নতুন করে শুরু করতে /sendpolls দিন।")
        return

    config["is_paused"] = False
    config["is_sending"] = True
    await update.message.reply_text(f"▶️ পজ করা জায়গা (পোল নং: {config['current_index'] + 1}) থেকে আবার পাঠানো শুরু হচ্ছে...")
    asyncio.create_task(poll_sender_task(update, context))

# স্টপ করার কমান্ড
async def stop_polls(update: Update, context: ContextTypes.DEFAULT_TYPE):
    config["is_paused"] = True  # লুপ ভাঙ্গার জন্য
    config["is_sending"] = False
    config["current_index"] = 0 # ইনডেক্স রিসেট
    await update.message.reply_text("⏹ পোল পাঠানো পুরোপুরি বন্ধ করা হয়েছে এবং ইনডেক্স জিরো করা হয়েছে। নতুন করে শুরু করতে /sendpolls দিন।")

def main():
    # এখানে আপনার বটের টোকেন দিন
    TOKEN = "8510390237:AAEf9zpzBG02rEUPiyUemqg04zqPSLBEteY"
    
    app = Application.builder().token(TOKEN).build()

    # কমান্ড হ্যান্ডলারগুলো যুক্ত করা
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("setchannel", set_channel))
    app.add_handler(CommandHandler("setdelay", set_delay))
    app.add_handler(CommandHandler("setcredit", set_credit))
    app.add_handler(CommandHandler("setexp", set_exp))
    
    app.add_handler(CommandHandler("sendpolls", send_polls))
    app.add_handler(CommandHandler("pause", pause_polls))
    app.add_handler(CommandHandler("resume", resume_polls))
    app.add_handler(CommandHandler("stop", stop_polls))
    
    app.add_handler(CommandHandler("clear", clear_csv))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))

    print("বট সফলভাবে চালু হয়েছে...")
    app.run_polling()

if __name__ == '__main__':
    main()

import os
import glob
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)
import yt_dlp

TOKEN = "8392609491:AAEbre0L-MBJwPm_kQLrx85nixZPvfH4fJk"
TARGET_CHAT_ID = "@yoooooootbot5"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

def main_menu_keyboard():
    keyboard = [
        [KeyboardButton("📋 تحميل قائمة تشغيل (Playlist)")],
        [KeyboardButton("🎬 تحميل فيديو عادي")],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def media_type_inline_keyboard(url: str, is_playlist: bool):
    p_type = "playlist" if is_playlist else "video"
    keyboard = [
        [
            InlineKeyboardButton("🎵 بصيغة صوت MP3", callback_data=f"dl|audio|{p_type}"),
            InlineKeyboardButton("🎥 بصيغة فيديو MP4", callback_data=f"dl|video|{p_type}"),
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    welcome_text = (
        "⚡ **أهلاً بك في بوت تحميل اليوتيوب المباشر!**\n\n"
        "يرجى اختيار نوع التحميل من القائمة أدناه:"
    )
    await update.message.reply_text(
        welcome_text, reply_markup=main_menu_keyboard(), parse_mode="Markdown"
    )

async def handle_menu_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "📋 تحميل قائمة تشغيل (Playlist)":
        context.user_data["mode"] = "playlist"
        await update.message.reply_text(
            "📥 **أرسل الآن رابط قائمة التشغيل (Playlist) من اليوتيوب:**",
            parse_mode="Markdown",
        )
    elif text == "🎬 تحميل فيديو عادي":
        context.user_data["mode"] = "video"
        await update.message.reply_text(
            "🎬 **أرسل الآن رابط الفيديو أو اسم المقطع للبحث عنه:**",
            parse_mode="Markdown",
        )
    else:
        mode = context.user_data.get("mode")
        if not mode:
            await update.message.reply_text(
                "⚠️ يرجى اختيار نوع التحميل أولاً من الأزرار بالأسفل.",
                reply_markup=main_menu_keyboard(),
            )
            return

        url_or_query = text.strip()
        context.user_data["target_url"] = url_or_query
        is_playlist = mode == "playlist"

        await update.message.reply_text(
            f" اختر الصيغة المطلوبة للتحميل ({'قائمة تشغيل' if is_playlist else 'فيديو'}):",
            reply_markup=media_type_inline_keyboard(url_or_query, is_playlist),
        )

async def handle_download_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data_parts = query.data.split("|")
    download_format = data_parts[1]
    mode = data_parts[2]

    url = context.user_data.get("target_url")
    if not url:
        await query.edit_message_text("❌ انتهت الجلسة، يرجى إرسال الرابط من جديد.")
        return

    status_msg = await query.edit_message_text("🚀 جاري معالجة التحميل والتنزيل...")

    user_id = query.from_user.id
    base_prefix = f"down_{user_id}"

    if download_format == "audio":
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": f"{base_prefix}_%(title)s.%(ext)s",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "128",
            }],
            "quiet": True,
            "noplaylist": True if mode == "video" else False,
            "max_downloads": 10 if mode == "playlist" else 1,
        }
    else:
        ydl_opts = {
            "format": "best[ext=mp4]/best",
            "outtmpl": f"{base_prefix}_%(title)s.%(ext)s",
            "quiet": True,
            "noplaylist": True if mode == "video" else False,
            "max_downloads": 10 if mode == "playlist" else 1,
        }

    try:
        search_target = url if url.startswith("http") else f"ytsearch1:{url}"

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([search_target])

        downloaded_files = glob.glob(f"{base_prefix}_*")

        if not downloaded_files:
            await status_msg.edit_text("❌ لم يتم العثور على أي ملفات للتحميل.")
            return

        await status_msg.edit_text(f"📤 جاري رفع {len(downloaded_files)} ملف إلى القناة...")

        for file_path in downloaded_files:
            caption = f"✅ تم التحميل بواسطة البوت\n🔗 المصدر: {url}"

            with open(file_path, "rb") as f:
                if download_format == "audio":
                    await context.bot.send_audio(
                        chat_id=TARGET_CHAT_ID, audio=f, caption=caption
                    )
                else:
                    await context.bot.send_video(
                        chat_id=TARGET_CHAT_ID, video=f, caption=caption
                    )

            try:
                os.remove(file_path)
            except Exception:
                pass

        await status_msg.edit_text("🎉 تم النشر بنجاح داخل القناة!")

    except Exception as e:
        logging.error(f"Download error: {e}")
        await status_msg.edit_text("❌ حدث خطأ أثناء التحميل، تأكد من صحة الرابط وسرعة الاتصال.")

if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_download_callback, pattern="^dl\|"))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_menu_selection))

    print("🚀 بوت تحميل اليوتيوب المباشر يعمل الآن...")
    app.run_polling()

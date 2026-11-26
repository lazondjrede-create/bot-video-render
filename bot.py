import logging
import os
import subprocess
from pathlib import Path

from google import genai
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

logging.basicConfig(level=logging.INFO)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not GEMINI_API_KEY or not TELEGRAM_BOT_TOKEN:
    raise ValueError("Les variables GEMINI_API_KEY et TELEGRAM_BOT_TOKEN sont obligatoires.")

client = genai.Client(api_key=GEMINI_API_KEY)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👋 Envoie-moi une vidéo pour lancer le recadrage en 4:5 avec FFmpeg !")


async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    status_msg = await update.message.reply_text("⏳ Téléchargement de la vidéo...")
    
    input_file = "input_rush.mp4"
    output_file = "output_short.mp4"
    
    try:
        file = await update.message.video.get_file()
        await file.download_to_drive(input_file)
        
        await status_msg.edit_text("⚙️ Traitement FFmpeg en cours (recadrage 4:5 1080x1350)...")
        
        cmd = [
            "ffmpeg", "-y", "-i", input_file,
            "-vf", "scale=1080:1350:force_original_aspect_ratio=increase,crop=1080:1350",
            "-c:v", "libx264", "-preset", "fast", "-crf", "22",
            "-c:a", "aac", "-b:a", "192k",
            output_file
        ]
        
        subprocess.run(cmd, check=True)
        
        await status_msg.edit_text("📤 Envoi de la vidéo traitée...")
        with open(output_file, "rb") as v_out:
            await update.message.reply_video(video=v_out, caption="✅ Montage terminé !")
            
    except Exception as e:
        await status_msg.edit_text(f"❌ Erreur lors du traitement : {str(e)}")
    finally:
        Path(input_file).unlink(missing_ok=True)
        Path(output_file).unlink(missing_ok=True)


def main():
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.VIDEO, handle_video))
    app.run_polling()


if __name__ == "__main__":
    main()
  

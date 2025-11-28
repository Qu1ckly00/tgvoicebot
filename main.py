import os
import logging
import tempfile
import subprocess
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters
from speech_service import SpeechService
from summarizer import SummarizerService
import config

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Load credentials from config.py
TELEGRAM_TOKEN = config.TELEGRAM_TOKEN
GEMINI_API_KEY = config.GEMINI_API_KEY
GOOGLE_APPLICATION_CREDENTIALS = config.GOOGLE_APPLICATION_CREDENTIALS_PATH

# Set the Google Cloud credentials environment variable for the library to pick it up
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = GOOGLE_APPLICATION_CREDENTIALS

if "YOUR_" in TELEGRAM_TOKEN or "YOUR_" in GEMINI_API_KEY:
    logging.warning("Please update config.py with your actual keys!")

# Initialize services
speech_service = SpeechService()
summarizer_service = SummarizerService(api_key=GEMINI_API_KEY)

async def handle_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    status_msg = await update.message.reply_text("Обробляю аудіо...")
    
    try:
        # Get the audio file
        if update.message.voice:
            file_id = update.message.voice.file_id
        elif update.message.audio:
            file_id = update.message.audio.file_id
        else:
            await status_msg.edit_text("Будь ласка, надішліть голосове повідомлення або аудіофайл.")
            return

        new_file = await context.bot.get_file(file_id)
        
        # Download to a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".ogg") as temp_audio:
            await new_file.download_to_drive(custom_path=temp_audio.name)
            temp_audio_path = temp_audio.name

        # Convert to WAV (Linear16) using ffmpeg directly (bypassing pydub/audioop issues on Py3.14)
        wav_path = temp_audio_path + ".wav"
        
        # ffmpeg command: -i input -ar 16000 (sample rate) -ac 1 (mono) output
        command = [
            "ffmpeg", "-y", 
            "-i", temp_audio_path, 
            "-ar", "16000", 
            "-ac", "1", 
            wav_path
        ]
        
        # Run ffmpeg
        process = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        if process.returncode != 0:
            logging.error(f"FFmpeg failed: {process.stderr.decode()}")
            await status_msg.edit_text("Помилка під час конвертації аудіо. Перевірте, чи встановлено ffmpeg.")
            return

        # Transcribe
        await status_msg.edit_text("Перетворюю мовлення на текст...")
        transcript = speech_service.transcribe_audio(wav_path)

        if not transcript:
            await status_msg.edit_text("Не вдалося розпізнати мовлення.")
            return

        # Summarize
        await status_msg.edit_text("Створюю короткий переказ...")
        summary = summarizer_service.summarize_text(transcript)

        # Send Transcript File
        with tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix=".txt", encoding='utf-8') as transcript_file:
            transcript_file.write(transcript)
            transcript_file_path = transcript_file.name
        
        await update.message.reply_document(document=open(transcript_file_path, 'rb'), filename="transcript.txt", caption="Повний текст")
        
        # Send Summary
        await update.message.reply_text(f"📝 **Короткий переказ:**\n\n{summary}", parse_mode='Markdown')
        
        # Cleanup
        await status_msg.delete()
        os.remove(temp_audio_path)
        os.remove(wav_path)
        os.remove(transcript_file_path)

    except Exception as e:
        logging.error(f"Error processing audio: {e}")
        await status_msg.edit_text(f"Виникла помилка: {str(e)}")

if __name__ == '__main__':
    application = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    
    audio_handler = MessageHandler(filters.VOICE | filters.AUDIO, handle_audio)
    application.add_handler(audio_handler)
    
    logging.info("Bot started...")
    application.run_polling()

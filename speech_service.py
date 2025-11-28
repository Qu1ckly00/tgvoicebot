from google.cloud import speech
import io
import os

class SpeechService:
    def __init__(self):
        self.client = speech.SpeechClient()

    def transcribe_audio(self, file_path: str) -> str:
        """Transcribes the given audio file using Google Cloud Speech-to-Text."""
        
        # Reads the audio file
        with io.open(file_path, "rb") as audio_file:
            content = audio_file.read()

        audio = speech.RecognitionAudio(content=content)
        
        # Configure for typical Telegram voice messages (OGG/OPUS) or converted WAV
        # We will assume the main bot logic converts everything to WAV for better compatibility
        # or we can try to detect. For now, let's assume Linear16 WAV as it's standard.
        config = speech.RecognitionConfig(
            encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
            # sample_rate_hertz=16000, # Optional, API can often detect
            language_code="uk-UA", # Defaulting to Russian as per user request context
            enable_automatic_punctuation=True,
        )

        response = self.client.recognize(config=config, audio=audio)

        transcript_parts = []
        for result in response.results:
            transcript_parts.append(result.alternatives[0].transcript)

        return " ".join(transcript_parts)

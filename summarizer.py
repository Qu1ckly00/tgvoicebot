import google.generativeai as genai
import os

class SummarizerService:
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        # Using gemini-flash-latest as confirmed by list_models()
        self.model = genai.GenerativeModel('gemini-flash-latest')

    def summarize_text(self, text: str) -> str:
        """Summarizes the given text using Gemini."""
        if not text:
            return "Текст відсутній, неможливо створити переказ."
            
        prompt = f"Зроби короткий переказ наступного тексту українською мовою:\n\n{text}"
        
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"Помилка під час створення переказу: {str(e)}"

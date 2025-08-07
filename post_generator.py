from config import (
    CONTENT_GENERATION_PROMPT,
    CONTENT_FORMATS,
    CONTENT_PRINCIPLES,
    CONTENT_LIMITATIONS,
    TELEGRAM_BOT_LINK,
    PRO_TALK_API_KEY,
    PRO_TALK_BASE_URL,
    PRO_TALK_DEFAULT_MODEL
)
from openai import OpenAI
import logging
import random

# Создаем логгер с именем файла
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Отключаем распространение на корневой логгер
logger.propagate = False

# Создаем файловый обработчик
file_handler = logging.FileHandler(f'{__name__}.log', encoding='utf-8')
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
logger.addHandler(file_handler)

def generate_post(analysis, original_post):
    """Генерация поста через ProTalk API с использованием клиента OpenAI"""
    try:
        # Инициализация клиента ProTalk
        client = OpenAI(
            api_key=PRO_TALK_API_KEY,
            base_url=PRO_TALK_BASE_URL
        )
        
        # Выбираем случайный формат
        formats = CONTENT_FORMATS.split('"')
        selected_format = random.choice([f for f in formats if f.strip()])
        
        # Подготовка промта
        full_prompt = CONTENT_GENERATION_PROMPT.format(
            formats=selected_format,
            principles=CONTENT_PRINCIPLES,
            limitations=CONTENT_LIMITATIONS
        )
        
        # Аналитические данные
        analysis_data = f"""
        === ДАННЫЕ ИЗ APIFY ===
        Тренды: {analysis.get('emotional_triggers', [])}
        Популярные форматы: {analysis.get('content_structure', '')}
        Уникальные элементы: {analysis.get('unique_elements', [])}
        Оригинальный пост: "{original_post['text'][:300]}..."
        """
        
        # Финальный промт
        prompt = f"""
        {full_prompt}
        {analysis_data}
        
        ЗАДАНИЕ:
        Используя ВСЕ инструкции выше и данные из Apify, сгенерируй пост по выбранному формату.
        
        ТРЕБОВАНИЯ:
        1. Привяжи к знакам зодиака
        2. Используй разговорный стиль с элементами мата (дозировано!)
        3. Обязательно включи ЖЕСТКИЙ ПЕРЕЛИВ в бота: {TELEGRAM_BOT_LINK}
        4. Максимум 2-3 эмодзи
        5. Длина: не более 280 символов
        
        ФОРМАТ ОТВЕТА:
        [Название формата]
        [Сгенерированный текст]
        """
        
        logger.info("Генерация контента через ProTalk API...")
        
        # Отправка запроса
        response = client.chat.completions.create(
            model=PRO_TALK_DEFAULT_MODEL,
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.85,
            max_tokens=700
        )
        
        return response.choices[0].message.content
    
    except Exception as e:
        logger.error(f"Ошибка генерации через ProTalk: {str(e)}")
        return ""
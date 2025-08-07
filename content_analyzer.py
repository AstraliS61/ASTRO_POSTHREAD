from config import PRO_TALK_API_KEY, PRO_TALK_BASE_URL, PRO_TALK_DEFAULT_MODEL, ANALYSIS_PROMPT
from utils import log
from openai import OpenAI
import sys
import logging

# Настройка логирования только для этого бота
logger = logging.getLogger('SubscriptionBot')
logger.setLevel(logging.INFO)

# Удаляем все существующие обработчики
for handler in logger.handlers[:]:
    logger.removeHandler(handler)

# Создаем новые обработчики
bot_handler = logging.FileHandler('subscription_bot.log', encoding='utf-8')
console_handler = logging.StreamHandler(sys.stdout)

formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
bot_handler.setFormatter(formatter)
console_handler.setFormatter(formatter)

# Добавляем только файловый обработчик (без дублирования в консоль)
logger.addHandler(bot_handler)
# logger.addHandler(console_handler)  # Закомментировано, чтобы избежать дублирования

# Отключаем распространение логов на корневой логгер
logger.propagate = False

def analyze_post(post):
    """Анализирует пост с помощью AI и возвращает структурированный анализ"""
    try:
        # Проверка наличия необходимых данных
        if 'text' not in post or not post['text']:
            log("Пост не содержит текста для анализа", 'error')
            return None
        
        # Инициализация клиента ProTalk
        client = OpenAI(
            api_key=PRO_TALK_API_KEY,
            base_url=PRO_TALK_BASE_URL
        )
        
        # Формируем полный промпт для анализа
        full_prompt = f"{ANALYSIS_PROMPT}\n\nПост: {post['text']}"
        
        log(f"Отправка запроса в ProTalk для анализа поста с {post.get('likes', 0)} лайками...")
        
        # Отправка запроса
        response = client.chat.completions.create(
            model=PRO_TALK_DEFAULT_MODEL,
            messages=[
                {"role": "system", "content": "Ты профессиональный аналитик контента."},
                {"role": "user", "content": full_prompt}
            ],
            temperature=0.3,
            max_tokens=500
        )
        
        # Получаем сырой ответ от AI
        raw_analysis = response.choices[0].message.content.strip()
        log(f"Получен ответ анализа:\n{raw_analysis}")
        
        # Парсим структурированные данные из ответа
        return parse_analysis(raw_analysis)
    
    except Exception as e:
        log(f"Ошибка анализа поста: {str(e)}", 'error')
        return None

def parse_analysis(raw_analysis):
    """Парсит структурированный анализ из текстового ответа AI"""
    try:
        key_elements = {
            "emotional_triggers": [],
            "content_structure": "",
            "unique_elements": []
        }
        
        # Улучшенный парсинг ответа
        lines = raw_analysis.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Эмоциональные триггеры
            if line.lower().startswith("1.") or "эмоциональные триггеры:" in line.lower():
                if ":" in line:
                    triggers = line.split(":", 1)[1].strip()
                else:
                    triggers = line[2:].strip()
                key_elements["emotional_triggers"] = [t.strip() for t in triggers.split(",") if t.strip()]
            
            # Структура контента
            elif line.lower().startswith("2.") or "структура контента:" in line.lower():
                if ":" in line:
                    structure = line.split(":", 1)[1].strip()
                else:
                    structure = line[2:].strip()
                key_elements["content_structure"] = structure
            
            # Уникальные элементы
            elif line.lower().startswith("3.") or "уникальные элементы:" in line.lower():
                if ":" in line:
                    elements = line.split(":", 1)[1].strip()
                else:
                    elements = line[2:].strip()
                key_elements["unique_elements"] = [e.strip() for e in elements.split(",") if e.strip()]
        
        log(f"Успешно распарсен анализ: {key_elements}")
        return key_elements
        
    except Exception as e:
        log(f"Ошибка парсинга анализа: {str(e)}", 'error')
        # Возвращаем сырые данные если не удалось распарсить
        return {
            "raw_analysis": raw_analysis,
            "emotional_triggers": [],
            "content_structure": "",
            "unique_elements": []
        }
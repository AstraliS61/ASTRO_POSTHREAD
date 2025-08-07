import logging
import os
from datetime import datetime
import sys

# Инициализация логгера при загрузке модуля
logger = logging.getLogger('astro_bot')
logger.setLevel(logging.INFO)

# Форматтер для логов
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

# 1. Файловый обработчик с UTF-8
file_handler = logging.FileHandler("astro_bot.log", encoding='utf-8')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

# 2. Консольный обработчик с поддержкой UTF-8
class UTF8ConsoleHandler(logging.StreamHandler):
    def emit(self, record):
        try:
            message = self.format(record)
            # Принудительное кодирование в UTF-8 для Windows
            if sys.stdout.encoding != 'utf-8':
                message = message.encode('utf-8', errors='replace').decode('utf-8', errors='replace')
            self.stream.write(message + self.terminator)
            self.flush()
        except Exception:
            self.handleError(record)

console_handler = UTF8ConsoleHandler()
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

# Попытка установить системную кодировку
try:
    if sys.stdout.encoding != 'utf-8':
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
except AttributeError:
    # Для старых версий Python
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.detach())
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.detach())
except:
    pass

def log(message, level='info'):
    """Унифицированная функция логирования"""
    if level == 'info':
        logger.info(message)
    elif level == 'error':
        logger.error(message)
    elif level == 'warning':
        logger.warning(message)
    elif level == 'debug':
        logger.debug(message)
    else:
        logger.info(message)  # По умолчанию info

def ensure_results_dir():
    """Создает директорию для результатов если ее нет"""
    if not os.path.exists("results"):
        try:
            os.makedirs("results")
            log("Создана директория results")
        except Exception as e:
            log(f"Ошибка создания директории results: {str(e)}", 'error')

def clear_log_file():
    """Очищает файл логов (для отладки)"""
    try:
        open("astro_bot.log", "w", encoding="utf-8").close()
        log("Файл логов очищен")
    except Exception as e:
        log(f"Ошибка очистки логов: {str(e)}", 'error')

# Инициализация при импорте
ensure_results_dir()

import requests
from config import ASTRO_ASSISTANT_SECRET

def send_to_astro_assistant(post_content):
    """Отправка поста в астропомощник для генерации Telegram-версии"""
    try:
        logger.info("Отправка поста ассистенту для генерации Telegram-версии")
        response = requests.post(
            "http://localhost:5000/add_post",
            json={
                "content": post_content,
                "secret": ASTRO_ASSISTANT_SECRET
            },
            timeout=5
        )
        if response.status_code == 200:
            logger.info("Пост успешно отправлен ассистенту!")
        else:
            logger.error(f"Ошибка отправки: {response.status_code} - {response.text}")
    except Exception as e:
        logger.error(f"Ошибка подключения к ассистенту: {str(e)}")
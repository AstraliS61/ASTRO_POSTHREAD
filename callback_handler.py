import json
import requests
from config import PUBLICATION_BOT_TOKEN
from utils import log

def handle_callback(callback_data, message_id, chat_id, user_id):
    """Обрабатывает нажатия кнопок"""
    try:
        data = json.loads(callback_data)
        
        if data.get("action") == "copied":
            # Обновляем сообщение - убираем кнопку
            url = f"https://api.telegram.org/bot{PUBLICATION_BOT_TOKEN}/editMessageReplyMarkup"
            payload = {
                "chat_id": chat_id,
                "message_id": message_id,
                "reply_markup": {"inline_keyboard": []}  # Пустая клавиатура
            }
            response = requests.post(url, json=payload)
            response.raise_for_status()
            
            # Отправляем подтверждение
            answer_url = f"https://api.telegram.org/bot{PUBLICATION_BOT_TOKEN}/answerCallbackQuery"
            requests.post(answer_url, json={"callback_query_id": data.get("id", "")})
            
            log(f"Пользователь {user_id} отметил пост #{data.get('post_index', '?')} как скопированный")
            return True
            
        return False
    except Exception as e:
        log(f"Ошибка обработки callback: {str(e)}", 'error')
        return False
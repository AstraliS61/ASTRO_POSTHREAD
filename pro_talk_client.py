import requests
import json
from config import PRO_TALK_API_URL, PRO_TALK_API_TOKEN, PRO_TALK_BOT_ID
import logging
from utils import log

logger = logging.getLogger(__name__)

def pro_talk_chat_completion(messages, model="gpt-4o-mini", temperature=0.7, max_tokens=1000):
    """Отправка запроса к API ProTalk"""
    headers = {
        "Authorization": f"Bearer {PRO_TALK_API_TOKEN}",
        "Content-Type": "application/json",
        "X-Employee-Id": PRO_TALK_BOT_ID
    }
    
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    
    try:
        log(f"Отправка запроса к ProTalk API: модель {model}, токены {max_tokens}")
        response = requests.post(PRO_TALK_API_URL, headers=headers, json=payload)
        response.raise_for_status()
        
        result = response.json()
        return result['choices'][0]['message']['content']
    
    except requests.exceptions.RequestException as e:
        logger.error(f"Ошибка API ProTalk: {str(e)}")
        if response.status_code == 401:
            logger.error("Неверный API токен или bot_id")
        elif response.status_code == 429:
            logger.error("Лимит запросов исчерпан")
        return None
    
    except (KeyError, IndexError) as e:
        logger.error(f"Ошибка формата ответа ProTalk: {str(e)}")
        return None
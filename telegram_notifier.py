from config import TELEGRAM_BOT_LINK, MANAGER_CHAT_ID, TELEGRAM_BOT_TOKEN
from utils import log
import config
import requests
import time
import json

def format_results_message(results):
    """Форматирует результаты для отправки в Telegram (для менеджера)"""
    if not results:
        return "⚠️ Нет данных для отчета"
    
    try:
        message = "📊 ОТЧЕТ О ГЕНЕРАЦИИ КОНТЕНТА\n\n"
        message += f"Сгенерировано постов: {len(results)}\n"
        
        # Статистика по лайкам
        total_likes = sum(p['original_post'].get('likes', 0) for p in results)
        avg_likes = total_likes / len(results) if len(results) > 0 else 0
        message += f"Среднее число лайков в исходных постах: {avg_likes:.1f}\n\n"
        
        # Топ исходных постов
        message += "🔥 САМЫЕ УСПЕШНЫЕ ИСХОДНЫЕ ПОСТЫ:\n"
        for i, res in enumerate(results[:3], 1):
            original_text = res['original_post'].get('text', '')
            truncated_text = original_text[:100] + "..." if len(original_text) > 100 else original_text
            message += f"{i}. Лайки: {res['original_post'].get('likes', 'N/A')}\n"
            message += f"{truncated_text}\n\n"
        
        return message
    except Exception as e:
        log(f"Ошибка форматирования: {str(e)}", 'error')
        # Возвращаем простой отчет
        simple_msg = "📊 Отчет о генерации контента\n\n"
        simple_msg += f"Сгенерировано постов: {len(results)}\n"
        if results:
            simple_msg += f"Пример поста:\n{results[0]['generated_content'][:300].replace('```', '')}"
        else:
            simple_msg += "Примеры постов отсутствуют."
        return simple_msg

def send_telegram_message(text, chat_id=None, parse_mode=None, 
                          disable_web_page_preview=True, is_publication=False):
    """
    Отправляет сообщение в Telegram с разделением ботов
    :param text: Текст сообщения
    :param chat_id: ID чата (если None, используется стандартный для типа сообщения)
    :param parse_mode: Форматирование (Markdown/HTML)
    :param disable_web_page_preview: Отключить превью ссылок
    :param is_publication: True - использовать бот для публикации, False - бот для отчетов
    :param reply_markup: Клавиатура для сообщения
    :return: True при успехе, False при ошибке
    """
    """
    Отправляет сообщение в Telegram
    Для публикаций используем обычный текст, для отчетов - Markdown
    """
    try:
        # Выбираем бота и чат в зависимости от типа сообщения
        if is_publication:
            bot_token = config.PUBLICATION_BOT_TOKEN
            default_chat_id = config.PUBLICATION_CHAT_ID
            # Для публикаций всегда используем обычный текст
            parse_mode = None
        else:
            bot_token = config.MANAGER_BOT_TOKEN
            default_chat_id = config.MANAGER_CHAT_ID
            # Для отчетов используем Markdown, если не указано иное
            if parse_mode is None:
                parse_mode = "Markdown"
        
        # Если chat_id не указан, используем дефолтный
        if chat_id is None:
            chat_id = default_chat_id
        
        # Проверка конфигурации
        if not bot_token:
            log(f"Токен {'публикационного' if is_publication else 'менеджерского'} бота не настроен!", 'error')
            return False
        
        if not chat_id:
            log(f"Chat ID для {'публикаций' if is_publication else 'отчетов'} не настроен!", 'error')
            return False
        
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        MAX_LENGTH = 4096
        
        # Если текст превышает лимит - разбиваем на части
        if len(text) > MAX_LENGTH:
            parts = [text[i:i+MAX_LENGTH] for i in range(0, len(text), MAX_LENGTH)]
            for i, part in enumerate(parts):
                payload = {
                    "chat_id": chat_id,
                    "text": f"({i+1}/{len(parts)})\n\n{part}",
                    "disable_web_page_preview": disable_web_page_preview
                }
                
                # Добавляем parse_mode только если он указан
                if parse_mode:
                    payload["parse_mode"] = parse_mode
                
                response = requests.post(url, json=payload)
                response.raise_for_status()
            return True
        else:
            payload = {
                "chat_id": chat_id,
                "text": text,
                "disable_web_page_preview": disable_web_page_preview
            }
            
            # Добавляем parse_mode только если он указан
            if parse_mode:
                payload["parse_mode"] = parse_mode
                
            response = requests.post(url, json=payload)
            response.raise_for_status()
            return True
            
    except requests.exceptions.RequestException as e:
        error_details = ""
        if hasattr(e, 'response') and e.response is not None:
            try:
                error_details = e.response.json().get('description', '')
            except:
                error_details = str(e.response.text)
        
        log(f"Ошибка сети при отправке в Telegram: {str(e)} | Details: {error_details}", 'error')
        return False
    except Exception as e:
        log(f"Общая ошибка при отправке в Telegram: {str(e)}", 'error')
        return False
    
def send_post_for_publication(content, post_index, total_posts, platform="Threads"):
    """Отправляет пост для публикации в обычном формате"""
    try:
        # Убираем Markdown-форматирование кода (блоки ```)
        clean_content = content.replace("```", "")
        
        # Форматируем сообщение
        message = f"📝 Пост для публикации в {platform} ({post_index}/{total_posts})\n\n"
        message += clean_content
        
        # Отправляем через публикационного бота
        return send_telegram_message(
            text=message,
            is_publication=True
        )
    except Exception as e:
        log(f"Ошибка отправки поста для публикации: {str(e)}", 'error')
        return False
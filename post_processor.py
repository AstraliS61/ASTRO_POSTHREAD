import datetime
import urllib.parse

def process_generated_content(content, campaign_name):
    """Добавляет CTA со ссылкой на бота-проверщика"""
    try:
        # Базовый URL бота-проверщика
        bot_url = "https://t.me/Control_podplski_bot"
        
        # Формируем призыв к действию
        cta = f"""
🌟 *Хочешь эксклюзивный прогноз?*
👉 Нажми и подпишись на канал для доступа!
👉 [ПОЛУЧИТЬ ПЕРСОНАЛЬНЫЙ ПРОГНОЗ]({bot_url})
        """.strip()
        
        # Удаляем все прямые ссылки на бота-астролога
        content = content.replace("https://t.me/ASTROARD_bot", "")
        
        # Добавляем CTA к контенту
        return f"{content}\n\n{cta}"
    
    except Exception as e:
        print(f"Ошибка обработки контента: {str(e)}")
        return content
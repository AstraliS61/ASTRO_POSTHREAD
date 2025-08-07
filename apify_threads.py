from apify_client import ApifyClient
from config import HASHTAGS, MIN_LIKES, MIN_COMMENTS, MAX_POSTS, APIFY_API_KEY
import logging
import re
import time

logger = logging.getLogger(__name__)

def extract_hashtags(text):
    """Извлекает хэштеги из текста поста"""
    return [tag.lower() for tag in re.findall(r"#(\w+)", text)]

def try_scrape_with_actor(client, actor_id, run_input):
    """Пытается выполнить парсинг с указанным актором"""
    try:
        logger.info(f"Пробуем актор: {actor_id}")
        run = client.actor(actor_id).call(run_input=run_input)
        logger.info(f"Успешно запущен актор: {actor_id}")
        return run
    except Exception as e:
        logger.warning(f"Актор {actor_id} недоступен: {str(e)}")
        return None

def scrape_threads():
    """Парсинг Threads с автоматическим выбором работающего актора"""
    try:
        logger.info("Инициализация парсера Threads...")
        client = ApifyClient(APIFY_API_KEY)
        
        run_input = {
            "hashtags": HASHTAGS,
            "resultsLimit": MAX_POSTS,
            "searchType": "hashtags"
        }
        
        # Список акторов для Threads (проверенных)
        actors = [
            "nubunto/threads-scraper",       # Самый популярный
            "sauermar23/threads-net-scraper", # Альтернатива
            "lucasrizzini/threads-scraper",   # Резервный
            "tugkan/threads-net-scraper"      # Еще один вариант
        ]
        
        # Пытаемся использовать доступного актора
        run = None
        for actor_id in actors:
            run = try_scrape_with_actor(client, actor_id, run_input)
            if run:
                break
            time.sleep(2)  # Пауза между попытками
        
        if not run:
            logger.error("Все акторы недоступны! Проверьте баланс на Apify.")
            return []
        
        # Сбор результатов
        posts = []
        dataset = client.dataset(run["defaultDatasetId"])
        items = list(dataset.iterate_items())
        logger.info(f"Получено {len(items)} постов")
        
        for item in items:
            try:
                # Обработка разных форматов данных от разных акторов
                text = item.get("text") or item.get("caption") or ""
                likes = item.get("like_count") or item.get("likes") or 0
                comments = item.get("reply_count") or item.get("comments") or 0
                
                if not text or likes < MIN_LIKES or comments < MIN_COMMENTS:
                    continue
                
                # Извлекаем хэштеги
                post_hashtags = extract_hashtags(text)
                matched_hashtags = [tag for tag in post_hashtags if tag in HASHTAGS]
                
                if not matched_hashtags:
                    continue
                    
                posts.append({
                    "text": text,
                    "likes": likes,
                    "comments": comments,
                    "url": item.get("url") or f"https://threads.net/post/{item.get('id', '')}",
                    "hashtags": matched_hashtags
                })
            except Exception as e:
                logger.warning(f"Ошибка обработки поста: {str(e)}")
        
        logger.info(f"Найдено {len(posts)} подходящих постов")
        return posts
        
    except Exception as e:
        logger.error(f"Критическая ошибка парсинга: {str(e)}")
        return []
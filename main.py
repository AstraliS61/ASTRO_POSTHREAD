from apify_threads import scrape_threads
from content_analyzer import analyze_post
from post_generator import generate_post
from post_processor import process_generated_content
from telegram_notifier import send_telegram_message, format_results_message, send_post_for_publication
from data_analyzer import analyze_posts
from utils import log, ensure_results_dir
from config import (
    WORK_MODE,
    DATA_SOURCES,
    HASHTAGS,
    MIN_LIKES,
    MAX_POSTS,
    MAX_POSTS_TO_PROCESS,
    APIFY_API_KEY,
    PRO_TALK_API_KEY,
    PRO_TALK_BASE_URL,
    PRO_TALK_DEFAULT_MODEL,
    TELEGRAM_BOT_LINK
)
import pandas as pd
import json
import time
from openai import OpenAI  # Импорт для теста
import sys  # Добавьте эту строку в начало файла
import threading
from subscription_bot import run_bot as run_subscription_bot

import logging

# Настройка корневого логгера
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('main.log', encoding='utf-8')
    ]
)
logger = logging.getLogger('main')
logger.propagate = False  # Важно: отключаем распространение

def run_job():
    try:
        log("Запуск задачи генерации контента")
        
        # 1. Получение данных в зависимости от режима
        if WORK_MODE == "manual":
            log("РЕЖИМ: Ручной ввод данных")
            try:
                file_path = DATA_SOURCES["manual"]
                with open(file_path, 'r', encoding='utf-8') as f:
                    top_posts = json.load(f)
                log(f"Загружено {len(top_posts)} ручных постов")
            except FileNotFoundError:
                log(f"Файл {file_path} не найден! Создайте файл или переключите режим.", 'error')
                return
            except Exception as e:
                log(f"Ошибка загрузки ручных данных: {str(e)}", 'error')
                return
                
        elif WORK_MODE == "test":
            log("РЕЖИМ: Тестовые данные")
            try:
                file_path = DATA_SOURCES["test"]
                with open(file_path, 'r', encoding='utf-8') as f:
                    top_posts = json.load(f)
                log(f"Загружено {len(top_posts)} тестовых постов")
            except FileNotFoundError:
                # Создаем тестовые данные, если файл не найден
                top_posts = [
                    {
                        "text": "Тестовый пост 1: Стрельцы, готовьтесь к успеху! #гороскоп",
                        "likes": 300,
                        "comments": 40,
                        "url": "https://example.com/test1",
                        "hashtags": ["гороскоп"],
                        "timestamp": "2025-07-29T08:00:00Z"
                    },
                    {
                        "text": "Тестовый пост 2: Рыбы, ваше время пришло! #астрология",
                        "likes": 250,
                        "comments": 35,
                        "url": "https://example.com/test2",
                        "hashtags": ["астрология"],
                        "timestamp": "2025-07-29T09:30:00Z"
                    }
                ]
                log("⚠️ Файл тестовых данных не найден! Используются встроенные тестовые данные")
                
        else:  # auto - режим по умолчанию
            log("РЕЖИМ: Автоматический парсинг Threads")
            
            # Проверка наличия API ключа Apify
            if not APIFY_API_KEY:
                log("API ключ Apify не найден!", 'error')
                send_telegram_message("❌ API ключ Apify не настроен. Проверьте .env файл.")
                return
                
            # Выполнение парсинга
            try:
                top_posts = scrape_threads()
            except Exception as e:
                log(f"Ошибка парсинга: {str(e)}", 'error')
                send_telegram_message(f"❌ Ошибка парсинга Threads: {str(e)[:200]}")
                return
                
            if not top_posts:
                log("Не удалось собрать посты. Завершение задачи.", 'error')
                send_telegram_message("❌ Задача парсинга Threads не собрала данные. Проверьте логи.")
                return
            else:
                log(f"Успешно собрано {len(top_posts)} постов")
        
        # 2. Анализ данных (общий для всех режимов)
        if not top_posts:
            log("Нет данных для анализа! Завершение задачи.", 'error')
            send_telegram_message("❌ Нет данных для анализа. Проверьте источник данных.")
            return
            
        log(f"Найдено {len(top_posts)} постов для анализа")
        
        try:
            analysis_report = analyze_posts(top_posts)
        except Exception as e:
            log(f"Ошибка анализа данных: {str(e)}", 'error')
            send_telegram_message(f"❌ Ошибка анализа данных: {str(e)[:200]}")
            return
            
        campaign_name = f"astro_{pd.Timestamp.now().strftime('%Y%m%d')}"
        
        # Ограничение количества обрабатываемых постов
        posts_to_process = top_posts[:min(len(top_posts), MAX_POSTS_TO_PROCESS)]
        log(f"Будет обработано {len(posts_to_process)} постов")
        
        results = []
        
        # 3. Генерация контента (общая для всех режимов)
        for i, post in enumerate(posts_to_process, 1):
            try:
                log(f"Этап 3/6: Анализ поста {i}/{len(posts_to_process)}...")
                ai_analysis = analyze_post(post)
        
                log(f"Этап 4/6: Генерация контента для поста {i}...")
                generated_content = generate_post(ai_analysis, post)
        
                # Проверка успешности генерации
                if not generated_content or not generated_content.strip():
                    log(f"Не удалось сгенерировать контент для поста #{i}", 'error')
                    continue
            
                log(f"Этап 5/6: Обработка UTM-меток для поста {i}...")
                processed_content = process_generated_content(generated_content, campaign_name)

                # ======= ДОБАВЛЯЕМ ЭТОТ БЛОК ======= #
                # Отправка сгенерированного поста ассистенту
                log(f"Отправка поста {i} ассистенту для генерации Telegram-версии...")
                from utils import send_to_astro_assistant
                send_to_astro_assistant(processed_content)
                # ======= КОНЕЦ ДОБАВКИ ======= #
        
                # Отправляем пост для публикации
                log(f"Отправка поста {i} в Telegram для публикации...")
                success = send_post_for_publication(processed_content, i, len(posts_to_process))
        
                # Проверка успешности отправки
                if not success:
                    log(f"Не удалось отправить пост #{i} для публикации", 'warning')
                else:
                    log(f"Пост #{i} успешно отправлен для публикации")
        
                # Вывод в консоль
                print(f"\n{'='*50}")
                print(f"СГЕНЕРИРОВАННЫЙ ПОСТ #{i}")
                print(f"{'='*50}")
                print(processed_content.replace("```", ""))  # Убираем форматирование кода
                print(f"{'='*50}\n")
        
                results.append({
                    "original_post": post,
                    "analysis": ai_analysis,
                    "generated_content": processed_content
                })
        
                time.sleep(1)
        
            except Exception as e:
                log(f"Ошибка обработки поста #{i}: {str(e)}", 'error')
                continue
        
        # 4. Отправка отчета в Telegram (общая для всех режимов)
        if not results:
            log("Не удалось сгенерировать ни одного поста!", 'error')
            send_telegram_message("❌ Не удалось сгенерировать ни одного поста!")
            return
            
        try:
            log("Этап 6/6: Отправка отчета в Telegram...")
            telegram_msg = format_results_message(results)
            send_telegram_message(telegram_msg)
        except Exception as e:
            log(f"Ошибка отправки в Telegram: {str(e)}", 'error')
        
        # 5. Сохранение результатов (общая для всех режимов)
        try:
            save_results(results, analysis_report)
        except Exception as e:
            log(f"Ошибка сохранения результатов: {str(e)}", 'error')
        
        log("Задача успешно завершена")
    
    except Exception as e:
        log(f"Критическая ошибка в run_job: {str(e)}", 'error')
        send_telegram_message(f"❌ Критическая ошибка: {str(e)[:200]}")

def save_results(results, analysis):
    try:
        ensure_results_dir()
        timestamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M")
        filename = f"results/astro_{timestamp}.json"
        
        data = {
            "generated_posts": results,
            "analysis": analysis,
            "timestamp": timestamp
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            
        log(f"Результаты сохранены в {filename}")
        return filename
    except Exception as e:
        log(f"Ошибка сохранения: {e}", 'error')
        return None

def test_pro_talk():
    """Тестирование генерации контента через ProTalk API"""
    from post_generator import generate_post
    
    # Тестовые данные
    test_analysis = {
        "emotional_triggers": ["гнев", "смех", "удивление"],
        "content_structure": "провокация + личный факап + жесткий перелив",
        "unique_elements": ["мат", "цифры", "личный опыт"]
    }
    
    test_post = {
        "text": "Рыбы, хватит ныть! Ваши слезы – не вода для Козерога!",
        "likes": 250,
        "comments": 45
    }
    
    print("\n" + "="*50)
    print("ТЕСТИРОВАНИЕ GENERATE_POST ЧЕРЕЗ PROTALK API")
    print("="*50)
    
    print("\nТестовые данные:")
    print(f"Анализ: {test_analysis}")
    print(f"Пост: '{test_post['text']}'")
    
    print("\nГенерация контента...")
    result = generate_post(test_analysis, test_post)
    
    print("\n" + "="*50)
    print("РЕЗУЛЬТАТ ГЕНЕРАЦИИ:")
    print("="*50)
    print(result if result else "❌ Ошибка генерации!")
    print("="*50)

def test_protalk_connection():
    """Тест подключения к ProTalk API"""
    print("\n" + "="*50)
    print("ТЕСТ ПОДКЛЮЧЕНИЯ К PROTALK API")
    print("="*50)
    
    try:
        print("Инициализация клиента ProTalk...")
        client = OpenAI(
            api_key=PRO_TALK_API_KEY,
            base_url=PRO_TALK_BASE_URL
        )
        
        print("Отправка тестового запроса...")
        response = client.chat.completions.create(
            model=PRO_TALK_DEFAULT_MODEL,
            messages=[{"role": "user", "content": "Ответь одним словом: работает?"}],
            max_tokens=10
        )
        
        answer = response.choices[0].message.content
        print(f"✅ Успешное подключение! Ответ: {answer}")
        return True
    except Exception as e:
        print(f"❌ Ошибка подключения: {str(e)}")
        print("Проверьте настройки в .env файле:")
        print(f"- PRO_TALK_API_KEY: {PRO_TALK_API_KEY[:5]}...")
        print(f"- PRO_TALK_BASE_URL: {PRO_TALK_BASE_URL}")
        print(f"- PRO_TALK_DEFAULT_MODEL: {PRO_TALK_DEFAULT_MODEL}")
        return False
    
if __name__ == "__main__":
    
     # Создаем и запускаем поток для бота проверки подписки
    subscription_thread = threading.Thread(
        target=run_subscription_bot,
        daemon=True,
        name="SubscriptionBot"
    )
    subscription_thread.start()
    
    # Проверяем подключение к ProTalk
    if test_protalk_connection():
        # Тест генерации
        test_pro_talk()
        
        # Спрашиваем пользователя о запуске основного задания
        user_input = input("\nПродолжить с основным заданием? (y/n): ")
        
        if user_input.lower() == 'y':
            print("\nЗапуск основного задания...")
            run_job()
        else:
            print("Тестирование завершено.")
            
        # Важное изменение: оставляем программу работать после выполнения заданий
        print("\nБот проверки подписки продолжает работать в фоне...")
        print("Для остановки нажмите Ctrl+C")
        
        # Бесконечный цикл, чтобы программа не завершалась
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nЗавершение работы...")
    else:
        print("\nНе удалось подключиться к ProTalk API. Основное задание не запущено.")
        # Но бот все равно продолжает работать
        print("Бот проверки подписки работает. Для остановки нажмите Ctrl+C")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nЗавершение работы...")
    
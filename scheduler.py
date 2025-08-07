import schedule
import time
from main import run_job
from utils import log

def run_job_with_logging():
    try:
        log("⏰ Запуск по расписанию...")
        run_job()
    except Exception as e:
        log(f"Ошибка в задаче: {e}", 'error')
        from telegram_notifier import send_telegram_message
        send_telegram_message(f"❌ Критическая ошибка: {str(e)[:200]}")

def run_scheduler():
    schedule.every().day.at("07:00").do(run_job_with_logging)
    
    log("Планировщик запущен. Очередь задач:")
    for job in schedule.jobs:
        log(f"- {job}")
    
    log("Ожидание запланированных задач...")
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    run_scheduler()
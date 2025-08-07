import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import logging
import sys
from config import SUBSCRIPTION_BOT_TOKEN, TELEGRAM_CHANNEL_USERNAME, ASTRO_BOT_LINK

# ================ НАСТРОЙКА ЛОГГИРОВАНИЯ ================
logger = logging.getLogger('SubscriptionBot')
logger.setLevel(logging.INFO)

# Удаляем все существующие обработчики
for handler in logger.handlers[:]:
    logger.removeHandler(handler)

# Создаем файловый обработчик
bot_handler = logging.FileHandler('subscription_bot.log', encoding='utf-8')

# Форматирование логов
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
bot_handler.setFormatter(formatter)

# Добавляем только файловый обработчик
logger.addHandler(bot_handler)

# Отключаем распространение логов на корневой логгер
logger.propagate = False

# ================ ИНИЦИАЛИЗАЦИЯ БОТА ================
bot = telebot.TeleBot(SUBSCRIPTION_BOT_TOKEN)

# ================ ФУНКЦИЯ ПРОВЕРКИ ПОДПИСКИ ================
def is_user_subscribed(user_id):
    """
    Проверяет, подписан ли пользователь на канал
    Возвращает True если подписан, False если нет
    """
    try:
        # Проверяем статус пользователя в канале
        chat_member = bot.get_chat_member(TELEGRAM_CHANNEL_USERNAME, user_id)
        return chat_member.status in ['member', 'administrator', 'creator']
    except Exception as e:
        logger.error(f"Ошибка проверки подписки: {str(e)}")
        return False

# ================ ФУНКЦИЯ ОТПРАВКИ ССЫЛКИ НА АСТРОБОТА ================
def send_astro_bot_link(chat_id, first_name):
    """
    Отправляет пользователю ссылку на бота астролога
    """
    try:
        # Создаем кнопку для перехода к астроботу
        keyboard = InlineKeyboardMarkup()
        button = InlineKeyboardButton(
            text="✨ ПОЛУЧИТЬ АСТРОПРОГНОЗ",
            url=ASTRO_BOT_LINK
        )
        keyboard.add(button)
        
        # Отправляем сообщение со ссылкой
        bot.send_message(
            chat_id,
            f"🎉 Отлично, {first_name}!\n\n"
            "Ваша подписка подтверждена! Теперь вы можете получить свой персональный астропрогноз.\n\n"
            "Нажмите кнопку ниже, чтобы перейти к астроботу и узнать, что звезды приготовили для вас:",
            reply_markup=keyboard
        )
        logger.info(f"Ссылка на астробота отправлена пользователю {chat_id}")
        
    except Exception as e:
        logger.error(f"Ошибка отправки ссылки на астробота: {str(e)}")

# ================ ОБРАБОТЧИК КОМАНДЫ /START ================
@bot.message_handler(commands=['start'])
def send_welcome(message):
    try:
        chat_id = message.chat.id
        user_id = message.from_user.id
        first_name = message.from_user.first_name or "Пользователь"
        
        logger.info(f"Получен /start от {user_id}")
        
        # Проверяем сразу, может пользователь уже подписан
        if is_user_subscribed(user_id):
            send_astro_bot_link(chat_id, first_name)
            return
        
        # Создаем кнопку для подписки
        keyboard = InlineKeyboardMarkup()
        button = InlineKeyboardButton(
            text="✅ ПОДПИСАТЬСЯ НА КАНАЛ",
            url=f"https://t.me/{TELEGRAM_CHANNEL_USERNAME.replace('@', '')}"
        )
        keyboard.add(button)
        
        # Добавляем кнопку для проверки подписки
        check_button = InlineKeyboardButton(
            text="🔍 Я ПОДПИСАЛСЯ, ПРОВЕРИТЬ",
            callback_data="check_subscription"
        )
        keyboard.add(check_button)
        
        # Отправляем сообщение с кнопками
        bot.send_message(
            chat_id,
            f"👋 Привет, {first_name}!\n\n"
            "Для получения доступа к персональному астропрогнозу:\n"
            "1. Нажмите кнопку ниже, чтобы подписаться на наш канал\n"
            "2. После подписки нажмите 'Я ПОДПИСАЛСЯ, ПРОВЕРИТЬ'\n\n"
            "⬇️ ⬇️ ⬇️",
            reply_markup=keyboard
        )
        
    except Exception as e:
        logger.error(f"Ошибка при отправке кнопки: {str(e)}")

# ================ ОБРАБОТЧИК КНОПКИ ПРОВЕРКИ ПОДПИСКИ ================
@bot.callback_query_handler(func=lambda call: call.data == "check_subscription")
def check_subscription(call):
    try:
        chat_id = call.message.chat.id
        user_id = call.from_user.id
        first_name = call.from_user.first_name or "Пользователь"
        
        logger.info(f"Проверка подписки для пользователя {user_id}")
        
        # Удаляем кнопки "Проверить" из сообщения
        bot.edit_message_reply_markup(
            chat_id=chat_id,
            message_id=call.message.message_id,
            reply_markup=None
        )
        
        # Проверяем подписку
        if is_user_subscribed(user_id):
            bot.answer_callback_query(call.id, "✅ Подписка подтверждена! Спасибо!")
            send_astro_bot_link(chat_id, first_name)
        else:
            bot.answer_callback_query(call.id, "❌ Вы еще не подписались на канал!")
            # Предлагаем подписаться снова
            keyboard = InlineKeyboardMarkup()
            button = InlineKeyboardButton(
                text="✅ ПОДПИСАТЬСЯ НА КАНАЛ",
                url=f"https://t.me/{TELEGRAM_CHANNEL_USERNAME.replace('@', '')}"
            )
            keyboard.add(button)
            
            bot.send_message(
                chat_id,
                f"😢 {first_name}, мы не видим вашу подписку.\n\n"
                "Пожалуйста, подпишитесь на канал и нажмите кнопку ниже:",
                reply_markup=keyboard
            )
            
    except Exception as e:
        logger.error(f"Ошибка проверки подписки: {str(e)}")
        bot.answer_callback_query(call.id, "❌ Ошибка проверки подписки. Попробуйте позже.")

# ================ ОБРАБОТЧИК ТЕКСТОВЫХ СООБЩЕНИЙ ================
@bot.message_handler(func=lambda message: True, content_types=['text'])
def handle_text(message):
    try:
        chat_id = message.chat.id
        user_id = message.from_user.id
        
        logger.info(f"Получено текстовое сообщение от {user_id}: {message.text}")
        
        # Проверяем подписку при любом сообщении
        if is_user_subscribed(user_id):
            send_astro_bot_link(chat_id, message.from_user.first_name)
        else:
            # Отправляем инструкцию
            bot.send_message(
                chat_id,
                "ℹ️ Для получения доступа к астропрогнозу нужно подписаться на канал.\n"
                "Отправьте команду /start чтобы начать."
            )
        
    except Exception as e:
        logger.error(f"Ошибка обработки текста: {str(e)}")

# ================ ФУНКЦИЯ ЗАПУСКА БОТА ================
def run_bot():
    """
    Функция для запуска бота в фоновом режиме
    """
    logger.info("=" * 60)
    logger.info("🚀 ЗАПУСК БОТА ПРОВЕРКИ ПОДПИСКИ В ФОНОВОМ РЕЖИМЕ")
    logger.info("=" * 60)
    
    try:
        me = bot.get_me()
        logger.info(f"Бот: @{me.username}")
        logger.info(f"ID: {me.id}")
        
        print("\n" + "=" * 60)
        print(f"Бот проверки подписки запущен: @{me.username}")
        print("Работает в фоновом режиме")
        print("=" * 60 + "\n")
        
        bot.infinity_polling()
        
    except Exception as e:
        logger.exception(f"ОШИБКА ЗАПУСКА: {str(e)}")
        print(f"Критическая ошибка бота проверки: {str(e)}")

# ================ ЗАПУСК ПРИ ПРЯМОМ ВЫПОЛНЕНИИ ФАЙЛА ================
if __name__ == "__main__":
    # Для ручного запуска файла отдельно
    run_bot()
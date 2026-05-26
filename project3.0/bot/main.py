import asyncio
import logging
from telegram import Update
from telegram.ext import Application
from bot.config import BOT_TOKEN
from bot.models.database import db
from bot.handlers.main import handlers
from bot.utils.scheduler import init_scheduler
from bot.utils.market import market_data

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

async def post_init(application: Application):
    """Инициализация после запуска бота"""
    await db.connect()
    await market_data.connect()
    
    # Инициализация планировщика
    scheduler = init_scheduler(application)
    await scheduler.start()
    
    logging.info("Бот успешно запущен!")

async def post_shutdown(application: Application):
    """Очистка при остановке бота"""
    from bot.utils.scheduler import scheduler
    
    if scheduler:
        await scheduler.stop()
    
    await market_data.close()
    await db.close()
    
    logging.info("Бот остановлен")

def main():
    """Основная функция запуска бота"""
    
    # Создание приложения
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Регистрация обработчиков
    handlers.register_all(application)
    
    # Регистрация хуков инициализации
    application.post_init = post_init
    application.post_shutdown = post_shutdown
    
    # Запуск бота
    logging.info("Запуск бота...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()

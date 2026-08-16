import logging
import os
from datetime import datetime
from config.settings import settings
from core.bot_engine import BotEngine
from telegram_bot.bot_handler import TelegramBotHandler

# Создаём папку logs
os.makedirs("logs", exist_ok=True)

# Настраиваем логирование в файл и консоль
log_filename = f"logs/bot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename, encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def main():
    logger.info("=" * 60)
    logger.info("Запуск Bitcoin Futures Trading Bot (Gate.io)")
    logger.info("=" * 60)

    # ВАЖНО: Выводим текущие настройки для диагностики
    logger.info(f"🔍 НАСТРОЙКИ:")
    logger.info(f"   TRADE_SYMBOL = {settings.TRADE_SYMBOL}")
    logger.info(f"   TRADE_TIMEFRAME = {settings.TRADE_TIMEFRAME}")
    logger.info(f"   LEVERAGE = x{settings.LEVERAGE}")
    logger.info(f"   INITIAL_BALANCE = ${settings.INITIAL_BALANCE:.2f} (виртуальный счет)")
    logger.info(f"   MIN_CONFIDENCE = {settings.MIN_CONFIDENCE:.2%}")
    logger.info(f"   STOP_LOSS = {settings.STOP_LOSS_PCT}%")
    logger.info(f"   TAKE_PROFIT = {settings.TAKE_PROFIT_PCT}%")
    logger.info(f"   MIN_TRAINING_SAMPLES = {settings.MIN_TRAINING_SAMPLES}")
    logger.info(f"   Файл логов: {log_filename}")

    try:
        # Инициализация движка
        bot_engine = BotEngine()
        bot_engine.initialize()

        logger.info("✅ Все компоненты инициализированы")
        logger.info(f"💰 Виртуальный баланс: ${bot_engine.wallet.balance:.2f}")

        # Запуск Telegram бота
        telegram_bot = TelegramBotHandler(bot_engine)

        logger.info("Запуск Telegram бота...")
        telegram_bot.run()

    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    main()

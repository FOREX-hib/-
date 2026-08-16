from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    GATE_API_KEY: str
    GATE_API_SECRET: str
    TELEGRAM_BOT_TOKEN: str
    TELEGRAM_USER_ID: int
    
    # Фьючерсы Bitcoin
    TRADE_SYMBOL: str = "BTC_USDT"
    TRADE_TIMEFRAME: str = "5m"
    
    # Торговые параметры
    TRADE_AMOUNT_USDT: float = 10.0  # Размер позиции по умолчанию
    LEVERAGE: int = 5  # Кредитное плечо для фьючерсов
    
    # Параметры модели
    MIN_CONFIDENCE: float = 0.65  # Снижен для более частой торговли
    STOP_LOSS_PCT: float = 0.5  # 0.5% стоп-лосс
    TAKE_PROFIT_PCT: float = 1.0  # 1% тейк-профит
    LOOKBACK_PERIODS: int = 60
    RETRAIN_EVERY_HOURS: int = 12
    MIN_TRAINING_SAMPLES: int = 300
    
    # Виртуальный счет
    INITIAL_BALANCE: float = 100.0  # Стартовый баланс для обучения
    
    class Config:
        env_file = ".env"
        extra = 'ignore'

settings = Settings()
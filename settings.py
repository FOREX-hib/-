from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    GATE_API_KEY: str
    GATE_API_SECRET: str
    GATE_API_PASSPHRASE: str
    TELEGRAM_BOT_TOKEN: str
    TELEGRAM_USER_ID: int
    TRADE_SYMBOL: str = "PAXG_USDT"
    TRADE_TIMEFRAME: str = "1m"
    TRADE_AMOUNT_USDT: float = 5.0
    MIN_CONFIDENCE: float = 0.75
    STOP_LOSS_PCT: float = 0.1
    TAKE_PROFIT_PCT: float = 0.2
    LOOKBACK_PERIODS: int = 60
    RETRAIN_EVERY_HOURS: int = 24
    MIN_TRAINING_SAMPLES: int = 500
    
    class Config:
        env_file = ".env"
        extra = 'ignore'

settings = Settings()
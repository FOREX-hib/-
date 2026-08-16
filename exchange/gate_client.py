import logging
from config.settings import settings

logger = logging.getLogger(__name__)


class GateClient:
    def __init__(self):
        self.api_key = settings.GATE_API_KEY
        self.api_secret = settings.GATE_API_SECRET
        self.symbol = settings.TRADE_SYMBOL  # BTC_USDT для фьючерсов
        self.base_url = "https://api.gateio.ws/api/v4"
        self.connected = False
        self._last_price = None
        # Минимальный размер ордера для BTC/USDT
        self.min_amount = 0.0001  # Минимальный размер для BTC
    
    def _sign(self, method: str, url: str, query_string: str = "", body: str = "") -> dict:
        """Правильная подпись для Gate.io API v4"""
        import hashlib
        import hmac
        import time
        import json
        t = str(int(time.time()))
        body_hash = hashlib.sha512(body.encode('utf-8')).hexdigest()
        sign_str = f"{method}\n{url}\n{query_string}\n{body_hash}\n{t}"
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            sign_str.encode('utf-8'),
            hashlib.sha512
        ).hexdigest()
        
        return {
            "KEY": self.api_key,
            "Timestamp": t,
            "SIGN": signature,
            "Content-Type": "application/json"
        }
    
    def connect(self) -> bool:
        try:
            logger.info("🔌 Проверка подключения к Gate.io (BTC/USDT)...")
            # Для получения данных нам достаточно публичного API
            price = self.get_current_price()
            if price is not None:
                self.connected = True
                logger.info(f"✅ Подключено к Gate.io. Текущая цена BTC: ${price:.2f}")
                return True
            else:
                logger.error("❌ Не удалось получить цену BTC")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка подключения: {e}")
            return False
    
    def get_balance(self) -> float:
        """Возвращаем баланс для совместимости (используем виртуальный кошелек)"""
        return 0.0
    
    def get_candles(self, limit: int = 100) -> list:
        """Получение свечей через ПУБЛИЧНЫЙ API (без подписи)"""
        import requests
        try:
            url = f"{self.base_url}/spot/candlesticks"
            params = {
                "currency_pair": self.symbol,
                "interval": settings.TRADE_TIMEFRAME,
                "limit": limit
            }
            
            logger.info(f"📡 Запрос свечей BTC/USDT ({settings.TRADE_TIMEFRAME})")
            response = requests.get(url, params=params, timeout=15)
            
            if response.status_code != 200:
                logger.error(f"❌ Ошибка API: {response.status_code}")
                return []
            
            candles = response.json()
            logger.info(f"📥 Получено {len(candles)} свечей BTC/USDT")
            
            result = []
            for c in candles:
                result.append({
                    "time": int(c[0]),
                    "open": float(c[1]),
                    "high": float(c[3]),
                    "low": float(c[4]),
                    "close": float(c[2]),
                    "volume": float(c[5]) if len(c) > 5 else 0
                })
            
            result.sort(key=lambda x: x["time"])
            logger.info(f"✅ Обработано {len(result)} свечей")
            return result
            
        except requests.exceptions.Timeout:
            logger.error("❌ Таймаут запроса")
            return []
        except Exception as e:
            logger.error(f"❌ Ошибка получения свечей: {e}")
            return []
    
    def get_current_price(self) -> float:
        """Получение текущей цены BTC через публичный API"""
        import requests
        try:
            url = f"{self.base_url}/spot/tickers"
            params = {"currency_pair": self.symbol}
            
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                tickers = response.json()
                if tickers:
                    price = float(tickers[0]["last"])
                    self._last_price = price
                    return price
            return self._last_price
        except Exception as e:
            logger.error(f"Ошибка получения цены: {e}")
            return self._last_price
    
    def place_order(self, side: str, size_usdt: float, price: float = None) -> dict:
        """Заглушка для реальной торговли (сейчас только виртуальная)"""
        logger.warning("⚠️ Реальная торговля отключена - используется виртуальный счет")
        return None
    
    def close_position(self) -> bool:
        """Заглушка для закрытия позиции"""
        return True
    
    def get_position(self) -> dict:
        """Заглушка для получения позиции"""
        return None
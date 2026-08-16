import requests
import hashlib
import hmac
import time
import json
import logging
from typing import Optional, List, Dict
from config.settings import settings

logger = logging.getLogger(__name__)


class GateClient:
    def __init__(self):
        self.api_key = settings.GATE_API_KEY
        self.api_secret = settings.GATE_API_SECRET
        self.symbol = settings.TRADE_SYMBOL
        self.base_url = "https://api.gateio.ws/api/v4"
        self.connected = False
        self._last_price = None
        # Минимальный размер ордера для PAXG_USDT
        self.min_amount = 0.01  # 0.01 PAXG = 0.01 унции = ~$40-50 при цене $4000-5000
    
    def _sign(self, method: str, url: str, query_string: str = "", body: str = "") -> dict:
        """Правильная подпись для Gate.io API v4"""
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
            logger.info("🔌 Проверка подключения к Gate.io...")
            balance = self.get_balance()
            if balance is not None:
                self.connected = True
                logger.info(f"✅ Подключено к Gate.io (СПОТ). Баланс USDT: ${balance:.2f}")
                return True
            else:
                logger.error("❌ Не удалось получить баланс")
                return False
        except Exception as e:
            logger.error(f"❌ Ошибка подключения: {e}")
            return False
    
    def get_balance(self) -> Optional[float]:
        """Получение баланса"""
        try:
            url_path = "/api/v4/spot/accounts"
            full_url = f"https://api.gateio.ws{url_path}"
            headers = self._sign("GET", url_path)
            
            logger.info(f"💰 Запрос баланса...")
            response = requests.get(full_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                accounts = response.json()
                for acc in accounts:
                    if acc.get("currency") == "USDT":
                        return float(acc.get("available", 0))
                return 0.0
            else:
                logger.error(f"❌ Ошибка: {response.status_code}")
                logger.error(f"   Ответ: {response.text[:200]}")
                return None
                
        except Exception as e:
            logger.error(f"Ошибка получения баланса: {e}")
            return None
    
    def get_candles(self, limit: int = 100) -> List[Dict]:
        """Получение свечей через ПУБЛИЧНЫЙ API (без подписи)"""
        try:
            url = f"{self.base_url}/spot/candlesticks"
            params = {
                "currency_pair": self.symbol,
                "interval": settings.TRADE_TIMEFRAME,
                "limit": limit
            }
            
            logger.info(f"📡 Публичный запрос свечей: {self.symbol}")
            response = requests.get(url, params=params, timeout=15)
            
            if response.status_code != 200:
                logger.error(f"❌ Ошибка API: {response.status_code}")
                logger.error(f"   Ответ: {response.text[:200]}")
                return []
            
            candles = response.json()
            logger.info(f"📥 Получено {len(candles)} свечей от API")
            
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
            logger.info(f"✅ Обработано {len(result)} свечей {self.symbol}")
            return result
            
        except requests.exceptions.Timeout:
            logger.error("❌ Таймаут запроса (15 сек)")
            return []
        except requests.exceptions.ConnectionError as e:
            logger.error(f"❌ Ошибка соединения: {e}")
            return []
        except Exception as e:
            logger.error(f"❌ Ошибка получения свечей: {e}")
            return []
    
    def get_current_price(self) -> Optional[float]:
        """Получение текущей цены через публичный API"""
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
    
    def place_order(self, side: str, size_usdt: float, price: Optional[float] = None) -> Optional[Dict]:
        """Выставление ордера с учётом минимального размера"""
        try:
            current_price = self.get_current_price()
            if not current_price:
                logger.error("Не удалось получить текущую цену")
                return None
            
            # Рассчитываем размер в PAXG (не в USDT!)
            amount_paxg = size_usdt / current_price
            
            # Округляем до 2 знаков после запятой (для PAXG)
            amount_paxg = round(amount_paxg, 2)
            
            # Проверяем минимальный размер
            if amount_paxg < self.min_amount:
                amount_paxg = self.min_amount
                logger.info(f"⚠️ Размер ордера увеличен до минимального: {self.min_amount} PAXG")
            
            order_side = "buy" if side == "long" else "sell"
            
            url_path = "/api/v4/spot/orders"
            full_url = f"https://api.gateio.ws{url_path}"
            
            order_data = {
                "currency_pair": self.symbol,
                "type": "market",
                "account": "spot",
                "side": order_side,
                "amount": str(amount_paxg),
                "time_in_force": "ioc"
            }
            
            body = json.dumps(order_data)
            headers = self._sign("POST", url_path, "", body)
            
            logger.info(f"📊 Создаю ордер: {order_side.upper()} {amount_paxg} PAXG по ~${current_price:.2f} (=${size_usdt:.2f})")
            
            response = requests.post(full_url, headers=headers, data=body, timeout=10)
            
            if response.status_code == 201:
                result = response.json()
                logger.info(f"✅ Ордер создан: {order_side.upper()} {amount_paxg} {self.symbol}")
                logger.info(f"   Order ID: {result.get('id')}")
                
                # Обновляем внутреннюю цену
                self._last_price = current_price
                
                return {
                    "success": True,
                    "order_id": result.get("id"),
                    "side": side,
                    "amount": amount_paxg,
                    "price": current_price,
                    "cost_usdt": amount_paxg * current_price
                }
            else:
                logger.error(f"❌ Ошибка ордера: {response.status_code}")
                logger.error(f"   Ответ: {response.text[:200]}")
                return None
            
        except Exception as e:
            logger.error(f"❌ Ошибка ордера: {e}")
            return None
    
    def close_position(self) -> bool:
        """Закрытие позиции"""
        try:
            symbol_base = self.symbol.split('_')[0]
            
            url_path = "/api/v4/spot/accounts"
            full_url = f"https://api.gateio.ws{url_path}"
            headers = self._sign("GET", url_path)
            
            response = requests.get(full_url, headers=headers, timeout=10)
            if response.status_code != 200:
                logger.error(f"❌ Ошибка получения баланса: {response.status_code}")
                return False
            
            accounts = response.json()
            balance = 0.0
            for acc in accounts:
                if acc.get("currency") == symbol_base:
                    balance = float(acc.get("available", 0))
                    break
            
            if balance <= 0:
                logger.info(f"💡 Нет {symbol_base} для продажи (баланс: {balance})")
                return True
            
            logger.info(f"📊 Продаю {balance} {symbol_base}...")
            
            url_path = "/api/v4/spot/orders"
            full_url = f"https://api.gateio.ws{url_path}"
            
            order_data = {
                "currency_pair": self.symbol,
                "type": "market",
                "account": "spot",
                "side": "sell",
                "amount": str(balance),
                "time_in_force": "ioc"
            }
            
            body = json.dumps(order_data)
            headers = self._sign("POST", url_path, "", body)
            
            response = requests.post(full_url, headers=headers, data=body, timeout=10)
            
            if response.status_code == 201:
                logger.info(f"✅ Продано {balance:.6f} {symbol_base}")
                return True
            else:
                logger.error(f"❌ Ошибка закрытия: {response.status_code}")
                logger.error(f"   Ответ: {response.text[:200]}")
                return False
                
        except Exception as e:
            logger.error(f"Ошибка закрытия: {e}")
            return False
    
    def get_position(self) -> Optional[Dict]:
        """Получение позиции"""
        try:
            symbol_base = self.symbol.split('_')[0]
            url_path = "/api/v4/spot/accounts"
            full_url = f"https://api.gateio.ws{url_path}"
            headers = self._sign("GET", url_path)
            
            response = requests.get(full_url, headers=headers, timeout=10)
            if response.status_code != 200:
                logger.error(f"❌ Ошибка получения баланса: {response.status_code}")
                return None
            
            accounts = response.json()
            for acc in accounts:
                if acc.get("currency") == symbol_base:
                    balance = float(acc.get("available", 0))
                    if balance > 0:
                        current_price = self.get_current_price() or 0
                        return {
                            "size": balance,
                            "entry_price": 0,  # Не можем получить из баланса, нужно отслеживать в ордерах
                            "unrealized_pnl": balance * current_price,
                            "side": "long",
                            "cost_usdt": balance * current_price
                        }
            return None
            
        except Exception as e:
            logger.error(f"Ошибка получения позиции: {e}")
            return None
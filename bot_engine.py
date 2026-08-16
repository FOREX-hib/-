import logging
import time
import threading
from datetime import datetime
from exchange.gate_client import GateClient
from data.collector import DataCollector
from strategy.trading_strategy import TradingStrategy
from core.virtual_wallet import VirtualWallet
from data.external_data import ExternalDataAnalyzer
from data.enhanced_analyzer import EnhancedMarketAnalyzer
from config.settings import settings

logger = logging.getLogger(__name__)


class BotEngine:
    def __init__(self):
        self.client = GateClient()
        self.collector = DataCollector(self.client)
        self.strategy = TradingStrategy()
        self.wallet = VirtualWallet(initial_balance=100.0)
        self.analyzer = ExternalDataAnalyzer()
        self.enhanced_analyzer = EnhancedMarketAnalyzer()
        
        # Инициализируем модель (ансамбль RF + MLP)
        self.model = self._init_model()
        
        self.is_running = False
        self.current_data = None
        self.last_retrain_time = None
        self.stats = {
            "total_trades": 0,
            "wins": 0,
            "losses": 0,
            "profit": 0.0,
            "last_signal": None,
            "last_prediction": None
        }
        self.trade_history = []
    
    def _init_model(self):
        """Инициализация модели (ансамбль или только RF)"""
        try:
            from ml.model import EnsembleModel
            model = EnsembleModel()
            logger.info("🧠 Используем ансамбль: RandomForest + MLP")
            return model
        except Exception as e:
            logger.warning(f"⚠️ Ансамбль недоступен: {e}")
            try:
                from ml.model import TradingModel
                model = TradingModel()
                logger.info("🧠 Используем только RandomForest")
                return model
            except Exception as e2:
                logger.error(f"❌ Не удалось загрузить модель: {e2}")
                return None
    
    def initialize(self):
        """Инициализация компонентов"""
        # Подключение к бирже (только для получения данных)
        if not self.client.connect():
            raise Exception("Не удалось подключиться к Gate.io")
        
        # Загрузка или обучение модели
        if self.model is None:
            logger.error("❌ Модель не инициализирована")
            raise Exception("Модель не инициализирована")
        
        # Проверяем, есть ли обученная модель
        if not self.model.load():
            logger.info("📚 Обучение модели на исторических данных...")
            data = self.collector.collect_data(num_candles=500)
            if len(data) > 0:
                # Обогащаем данные внешними факторами
                data = self.analyzer.get_enriched_features(data)
                # Добавляем расширенный анализ
                data = self.enhanced_analyzer.get_comprehensive_data(data)
                # Обучаем модель
                self.model.train(data)
                self.last_retrain_time = datetime.now()
            else:
                logger.error("❌ Нет данных для обучения!")
                raise Exception("Нет данных для обучения")
        else:
            logger.info("✅ Модель загружена из файла")
        
        self.current_data = self.collector.load_data()
        logger.info("✅ Бот инициализирован")
        logger.info(f"💰 Виртуальный баланс: ${self.wallet.balance:.2f}")
    
    def start(self):
        """Запуск торгового цикла"""
        if self.is_running:
            logger.warning("⚠️ Бот уже запущен")
            return False
        
        self.is_running = True
        logger.info("🚀 Торговый цикл запущен")
        
        # Запускаем в отдельном потоке
        self.trade_thread = threading.Thread(target=self._trade_loop)
        self.trade_thread.daemon = True
        self.trade_thread.start()
        
        return True
    
    def stop(self):
        """Остановка"""
        self.is_running = False
        logger.info("🛑 Торговый цикл остановлен")
    
    def _trade_loop(self):
        """Основной торговый цикл"""
        while self.is_running:
            try:
                # Проверяем необходимость переобучения
                self.check_retrain()
                
                # Выполняем торговый цикл
                self._execute_trade_cycle()
            except Exception as e:
                logger.error(f"❌ Ошибка в торговом цикле: {e}")
            
            # Ждем 1 минуту (для активной торговли)
            time.sleep(60)
    
    def check_retrain(self):
        """Проверка необходимости переобучения модели"""
        if self.last_retrain_time is None:
            self.last_retrain_time = datetime.now()
            return
        
        hours_since_retrain = (datetime.now() - self.last_retrain_time).total_seconds() / 3600
        
        if hours_since_retrain >= settings.RETRAIN_EVERY_HOURS:
            logger.info(f"🔄 Время переобучения модели (прошло {hours_since_retrain:.1f} часов)...")
            self.force_retrain()
            self.last_retrain_time = datetime.now()
    
    def _execute_trade_cycle(self):
        """Выполнение одного торгового цикла"""
        # 1. Получаем свежие данные
        fresh_data = self.collector.collect_data(num_candles=100)
        if len(fresh_data) == 0:
            logger.warning("⚠️ Нет данных для анализа")
            return
        
        # 2. Обогащаем данными из внешних источников
        logger.info("🌐 Загрузка внешних факторов (50+ индикаторов)...")
        fresh_data = self.analyzer.get_enriched_features(fresh_data)
        # Добавляем расширенный анализ
        fresh_data = self.enhanced_analyzer.get_comprehensive_data(fresh_data)
        
        # Текущая цена
        current_price = fresh_data.iloc[-1]["close"]
        
        # 3. Предсказание модели (теперь с 50+ факторами!)
        prediction = self.model.predict(fresh_data)
        
        # 4. Генерация сигнала
        signal = self.strategy.generate_signal(prediction)
        
        logger.info(f"📊 Сигнал: {signal['action']} (confidence: {prediction['confidence']:.2%}) "
                   f"(factors: {prediction.get('features_count', 'unknown')})")
        logger.info(f"💰 Текущая цена PAXG: ${current_price:.2f}")
        
        # 5. Проверка открытых виртуальных позиций
        open_positions = self.wallet.get_open_positions()
        
        # 6. Проверяем стоп-лосс/тейк-профит для открытых позиций
        for pos in open_positions:
            if pos["side"] == "long":
                pnl_pct = (current_price - pos["entry_price"]) / pos["entry_price"]
            else:
                pnl_pct = (pos["entry_price"] - current_price) / pos["entry_price"]
            
            # Стоп-лосс 0.1%
            if pnl_pct <= -0.001:
                logger.info(f"🛑 Стоп-лосс для позиции {pos['id']} (PnL: {pnl_pct:.2%})")
                self.wallet.close_position(pos["id"], current_price)
            # Тейк-профит 0.2%
            elif pnl_pct >= 0.002:
                logger.info(f"🎯 Тейк-профит для позиции {pos['id']} (PnL: {pnl_pct:.2%})")
                self.wallet.close_position(pos["id"], current_price)
        
        # 7. Торговля по сигналу (если нет открытых позиций)
        if signal["action"] in ["long", "short"] and len(open_positions) < 5:
            balance = self.wallet.balance
            if balance > 0:
                size = self.strategy.calculate_position_size(balance, prediction["confidence"])
                
                # Открываем виртуальную позицию
                position = self.wallet.open_position(signal["action"], current_price, size)
                
                if position:
                    self.stats["total_trades"] += 1
                    self.stats["last_signal"] = signal
                    logger.info(f"✅ Открыта виртуальная позиция: {signal['action']} на ${size:.2f}")
        
        # 8. Сохраняем последнее предсказание
        self.stats["last_prediction"] = prediction
    
    def get_status(self) -> dict:
        """Получение статуса бота"""
        wallet_stats = self.wallet.get_stats()
        open_positions = self.wallet.get_open_positions()
        
        return {
            "is_running": self.is_running,
            "balance": wallet_stats["current_balance"],
            "initial_balance": wallet_stats["initial_balance"],
            "roi": wallet_stats["roi"],
            "total_trades": wallet_stats["total_trades"],
            "wins": wallet_stats["wins"],
            "losses": wallet_stats["losses"],
            "win_rate": wallet_stats["win_rate"],
            "total_pnl": wallet_stats["total_pnl"],
            "open_positions": len(open_positions),
            "model_trained": self.model is not None,
            "last_signal": self.stats.get("last_signal"),
            "last_prediction": self.stats.get("last_prediction"),
            "last_retrain": self.last_retrain_time.isoformat() if self.last_retrain_time else None
        }
    
    def force_retrain(self) -> dict:
        """Принудительное переобучение модели"""
        logger.info("🔄 Принудительное переобучение...")
        data = self.collector.collect_data(num_candles=2000)
        if len(data) > 0 and self.model is not None:
            # Обогащаем данные внешними факторами
            data = self.analyzer.get_enriched_features(data)
            # Добавляем расширенный анализ
            data = self.enhanced_analyzer.get_comprehensive_data(data)
            metrics = self.model.train(data)
            self.last_retrain_time = datetime.now()
            return {"trained": True, "metrics": metrics}
        return {"trained": False}
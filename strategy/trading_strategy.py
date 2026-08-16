import logging
from config.settings import settings

logger = logging.getLogger(__name__)

class TradingStrategy:
    def __init__(self):
        self.min_confidence = settings.MIN_CONFIDENCE
        # Параметры для фьючерсов Bitcoin
        self.stop_loss_pct = settings.STOP_LOSS_PCT  # 0.5% стоп-лосс
        self.take_profit_pct = settings.TAKE_PROFIT_PCT  # 1% тейк-профит
        self.leverage = settings.LEVERAGE  # Кредитное плечо
    
    def generate_signal(self, prediction: dict) -> dict:
        """
        Генерация торгового сигнала на основе предсказания модели
        """
        signal = prediction["signal"]
        confidence = prediction["confidence"]
        
        # Проверяем уверенность
        if confidence < self.min_confidence:
            return {
                "action": "hold",
                "reason": f"Низкая уверенность: {confidence:.2%} < {self.min_confidence:.2%}"
            }
        
        if signal == 1:
            return {
                "action": "long",
                "confidence": confidence,
                "reason": f"🟢 Модель предсказывает рост BTC с уверенностью {confidence:.2%}"
            }
        else:
            return {
                "action": "short",
                "confidence": confidence,
                "reason": f"🔴 Модель предсказывает падение BTC с уверенностью {confidence:.2%}"
            }
    
    def calculate_position_size(self, balance: float, confidence: float) -> float:
        """Расчет размера позиции на основе баланса и уверенности"""
        # Базовый размер для Bitcoin фьючерсов
        base_amount = settings.TRADE_AMOUNT_USDT
        
        # Увеличиваем при высокой уверенности
        if confidence > 0.85:
            multiplier = 2.5  # Крупная позиция при высокой уверенности
        elif confidence > 0.75:
            multiplier = 1.5  # Средняя позиция
        else:
            multiplier = 1.0  # Маленькая позиция
        
        amount = base_amount * multiplier
        
        # Не более 10% баланса за одну позицию (для фьючерсов)
        max_amount = balance * 0.10
        return min(amount, max_amount)
    
    def check_stop_loss_take_profit(self, entry_price: float, current_price: float, side: str) -> str:
        """Проверка стоп-лосса и тейк-профита"""
        if side == "long":
            pnl_pct = (current_price - entry_price) / entry_price
        else:
            pnl_pct = (entry_price - current_price) / entry_price
        
        if pnl_pct <= -self.stop_loss_pct / 100:
            return "stop_loss"
        elif pnl_pct >= self.take_profit_pct / 100:
            return "take_profit"
        
        return "hold"
import logging
from config.settings import settings

logger = logging.getLogger(__name__)

class TradingStrategy:
    def __init__(self):
        self.min_confidence = settings.MIN_CONFIDENCE
        # Уменьшаем стоп-лосс и тейк-профит для активной торговли
        self.stop_loss_pct = 0.1  # Было settings.STOP_LOSS_PCT (1.0)
        self.take_profit_pct = 0.2  # Было settings.TAKE_PROFIT_PCT (2.0)
    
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
                "reason": f"Модель предсказывает рост с уверенностью {confidence:.2%}"
            }
        else:
            return {
                "action": "short",
                "confidence": confidence,
                "reason": f"Модель предсказывает падение с уверенностью {confidence:.2%}"
            }
    
    def calculate_position_size(self, balance: float, confidence: float) -> float:
        """Расчет размера позиции на основе баланса и уверенности"""
        # Уменьшили базовый размер для активной торговли
        base_amount = 20.0  # Было settings.TRADE_AMOUNT_USDT (10)
        
        # Увеличиваем при высокой уверенности
        if confidence > 0.85:
            multiplier = 2.0  # Открываем крупную позицию при высокой уверенности
        elif confidence > 0.75:
            multiplier = 1.5  # Средняя позиция
        else:
            multiplier = 1.0  # Маленькая позиция при низкой уверенности
        
        amount = base_amount * multiplier
        
        # Не более 5% баланса за одну позицию
        max_amount = balance * 0.05
        return min(amount, max_amount)
    
    def check_stop_loss_take_profit(self, entry_price: float, current_price: float, side: str) -> str:
        """Проверка стоп-лосса и тейк-профита"""
        if side == "long":
            pnl_pct = (current_price - entry_price) / entry_price
        else:
            pnl_pct = (entry_price - current_price) / entry_price
        
        # Увеличили чувствительность для быстрого закрытия
        if pnl_pct <= -self.stop_loss_pct / 100:
            return "stop_loss"
        elif pnl_pct >= self.take_profit_pct / 100:
            return "take_profit"
        
        return "hold"
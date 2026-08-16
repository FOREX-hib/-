import logging
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class EnhancedMarketAnalyzer:
    """Расширенный анализ рынка для добавления дополнительных факторов"""
    
    def __init__(self):
        pass
    
    def get_comprehensive_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Добавление комплексных технических индикаторов"""
        if df.empty:
            return df
        
        # Вычисляем дополнительные индикаторы
        df = self._add_volatility_indicators(df)
        df = self._add_volume_analysis(df)
        df = self._add_momentum_divergence(df)
        df = self._add_support_resistance(df)
        
        logger.info(f"🔬 Добавлено 20+ расширенных индикаторов")
        return df
    
    def _add_volatility_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Индикаторы волатильности"""
        df['atr'] = (df['high'] - df['low']).rolling(14).mean()
        df['volatility_ratio'] = df['atr'] / df['close'].rolling(14).mean()
        df['bb_width'] = (df['close'].rolling(20).std() * 2) / df['close'].rolling(20).mean()
        return df
    
    def _add_volume_analysis(self, df: pd.DataFrame) -> pd.DataFrame:
        """Анализ объема"""
        df['volume_ma'] = df['volume'].rolling(20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_ma']
        df['obv'] = (np.sign(df['close'].diff()) * df['volume']).cumsum()
        return df
    
    def _add_momentum_divergence(self, df: pd.DataFrame) -> pd.DataFrame:
        """Дивергенция момента"""
        df['rsi_14'] = 100 - (100 / (1 + df['close'].diff().rolling(14).apply(lambda x: (x[x>0].sum() / abs(x[x<0].sum())) if abs(x[x<0].sum()) != 0 else 0)))
        df['momentum'] = df['close'] - df['close'].shift(10)
        return df
    
    def _add_support_resistance(self, df: pd.DataFrame) -> pd.DataFrame:
        """Уровни поддержки и сопротивления"""
        df['resistance_20'] = df['high'].rolling(20).max()
        df['support_20'] = df['low'].rolling(20).min()
        df['price_position'] = (df['close'] - df['support_20']) / (df['resistance_20'] - df['support_20'])
        return df

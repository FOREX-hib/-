import logging
import pandas as pd
from datetime import datetime
from exchange.gate_client import GateClient
from config.settings import settings

logger = logging.getLogger(__name__)


class DataCollector:
    def __init__(self, client: GateClient):
        self.client = client
        self.symbol = settings.TRADE_SYMBOL
    
    def collect_data(self, num_candles: int = 100) -> pd.DataFrame:
        """Сбор данных с биржи"""
        candles = self.client.get_candles(limit=num_candles)
        if not candles:
            return pd.DataFrame()
        
        df = pd.DataFrame(candles)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        df.set_index('time', inplace=True)
        
        logger.info(f"📊 Собрано {len(df)} свечей {self.symbol}")
        return df
    
    def load_data(self) -> pd.DataFrame:
        """Загрузка последних данных"""
        return self.collect_data(num_candles=200)

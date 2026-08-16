import yfinance as yf
import requests
from bs4 import BeautifulSoup
from textblob import TextBlob
import pandas as pd
import numpy as np
import logging
import time

logger = logging.getLogger(__name__)


class ExternalDataAnalyzer:
    """Анализатор внешних факторов, влияющих на золото"""
    
    def __init__(self):
        self.cache = {}
        self.cache_time = {}
        self.cache_duration = 300  # Кэш на 5 минут
    
    def get_all_factors(self) -> dict:
        """Получение всех внешних факторов"""
        return {
            "dxy": self.get_dxy(),           # Индекс доллара
            "us10y": self.get_us10y(),       # Доходность облигаций
            "vix": self.get_vix(),           # Индекс страха
            "btc": self.get_btc_correlation(), # Корреляция с BTC
            "sentiment": self.get_news_sentiment() # Новостной сентимент
        }
    
    def get_dxy(self) -> float:
        """Индекс доллара (DXY)"""
        try:
            ticker = yf.Ticker("DX-Y.NYB")
            hist = ticker.history(period="5d")
            if len(hist) > 0:
                return float(hist["Close"].iloc[-1])
        except Exception as e:
            logger.error(f"Ошибка получения DXY: {e}")
        return 100.0  # Дефолтное значение
    
    def get_us10y(self) -> float:
        """Доходность 10-летних облигаций США"""
        try:
            ticker = yf.Ticker("^TNX")
            hist = ticker.history(period="5d")
            if len(hist) > 0:
                return float(hist["Close"].iloc[-1])
        except Exception as e:
            logger.error(f"Ошибка получения US10Y: {e}")
        return 4.0  # Дефолтное значение (~4%)
    
    def get_vix(self) -> float:
        """Индекс волатильности VIX"""
        try:
            ticker = yf.Ticker("^VIX")
            hist = ticker.history(period="5d")
            if len(hist) > 0:
                return float(hist["Close"].iloc[-1])
        except Exception as e:
            logger.error(f"Ошибка получения VIX: {e}")
        return 15.0  # Дефолтное значение
    
    def get_btc_correlation(self) -> float:
        """Корреляция золота с Биткоином (последние 30 дней)"""
        try:
            gold = yf.Ticker("GC=F").history(period="30d")["Close"]
            btc = yf.Ticker("BTC-USD").history(period="30d")["Close"]
            
            # Приводим к одному индексу
            common_idx = gold.index.intersection(btc.index)
            if len(common_idx) > 10:
                corr = gold.loc[common_idx].corr(btc.loc[common_idx])
                return float(corr) if not np.isnan(corr) else 0.0
        except Exception as e:
            logger.error(f"Ошибка корреляции BTC: {e}")
        return 0.0
    
    def get_news_sentiment(self) -> float:
        """Анализ новостного сентимента по золоту (-1 до +1)"""
        try:
            # Парсим заголовки новостей о золоте
            url = "https://www.investing.com/news/commodities-news/gold-news"
            headers = {"User-Agent": "Mozilla/5.0"}
            response = requests.get(url, headers=headers, timeout=10)
            
            soup = BeautifulSoup(response.text, 'html.parser')
            headlines = []
            
            for article in soup.find_all('h3', class_='article__title')[:5]:
                headlines.append(article.get_text(strip=True))
            
            if not headlines:
                return 0.0
            
            # Анализируем сентимент каждого заголовка
            sentiments = []
            for headline in headlines:
                blob = TextBlob(headline)
                sentiments.append(blob.sentiment.polarity)
            
            avg_sentiment = np.mean(sentiments)
            return float(avg_sentiment)
            
        except Exception as e:
            logger.error(f"Ошибка анализа новостей: {e}")
            return 0.0
    
    def get_enriched_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Добавление внешних факторов к данным свечей"""
        factors = self.get_all_factors()
        
        logger.info(f" Внешние факторы: DXY={factors['dxy']:.2f}, "
                   f"US10Y={factors['us10y']:.2f}%, "
                   f"VIX={factors['vix']:.2f}, "
                   f"BTC_corr={factors['btc']:.2f}, "
                   f"Sentiment={factors['sentiment']:.2f}")
        
        # Добавляем константные признаки для каждой свечи
        df["dxy"] = factors["dxy"]
        df["us10y"] = factors["us10y"]
        df["vix"] = factors["vix"]
        df["btc_corr"] = factors["btc"]
        df["news_sentiment"] = factors["sentiment"]
        
        return df
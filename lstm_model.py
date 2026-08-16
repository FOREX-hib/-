import numpy as np
import pandas as pd
import logging
import os
import joblib
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestRegressor
from config.settings import settings

logger = logging.getLogger(__name__)

class LSTMTradingModel:
    """Улучшенная нейросеть с 50+ факторами"""
    
    def __init__(self):
        # Увеличенная нейросеть для обработки 50+ факторов
        self.model = MLPClassifier(
            hidden_layer_sizes=(256, 128, 64, 32),  # Более глубокая архитектура
            activation='relu',
            solver='adam',
            max_iter=300,
            early_stopping=True,
            validation_fraction=0.1,
            random_state=42,
            verbose=False,
            alpha=0.001  # Регуляризация
        )
        self.scaler = StandardScaler()
        self.model_path = "storage/enhanced_mlp_model.pkl"
        self.scaler_path = "storage/enhanced_scaler.pkl"
        self.is_trained = False
        
        logger.info("🧠 Улучшенная нейросеть создана (256-128-64-32)")
    
    def prepare_data(self, df: pd.DataFrame, lookback=60):
        """Подготовка данных с 50+ факторами"""
        X, y = [], []
        
        # Получаем все возможные колонки (факторы)
        feature_cols = [col for col in df.columns if col not in ['time', 'target', 'signal', 'price_change']]
        
        for i in range(lookback, len(df)):
            window = df.iloc[i-lookback:i]
            
            # Создаем признаки из окна
            features = []
            
            # 1. Базовые признаки из цен
            for col in ['close', 'volume', 'rsi']:
                values = window[col].values
                features.extend([
                    values[-1],                    # Последнее значение
                    np.mean(values),               # Среднее
                    np.std(values),                # Стандартное отклонение
                    values[-1] - values[0],        # Изменение
                    (values[-1] - values[0]) / (values[0] + 1e-8),  # Процентное изменение
                    np.max(values),                # Максимум
                    np.min(values),                # Минимум
                    np.median(values),             # Медиана
                    np.percentile(values, 25),     # 25-й перцентиль
                    np.percentile(values, 75)      # 75-й перцентиль
                ])
            
            # 2. Тренды и скользящие средние
            close_values = window['close'].values
            sma_short = np.mean(close_values[-10:])
            sma_medium = np.mean(close_values[-20:])
            sma_long = np.mean(close_values[-50:])
            features.extend([
                sma_short,
                sma_medium,
                sma_long,
                sma_short - sma_long,  # Пересечение SMA
                sma_medium - sma_short  # Пересечение средних
            ])
            
            # 3. Волатильность
            features.extend([
                np.std(np.diff(close_values)),  # Волатильность цен
                np.std(window['volume'].values),  # Волатильность объема
                np.mean(np.abs(np.diff(close_values)))  # Среднее абсолютное изменение
            ])
            
            # 4. Внешние факторы (если есть)
            for col in feature_cols:
                if col not in ['close', 'volume', 'rsi']:  # Исключаем уже добавленные
                    col_values = window[col].values
                    features.extend([
                        col_values[-1],              # Последнее значение
                        np.mean(col_values),         # Среднее
                        np.std(col_values),          # Стандартное отклонение
                        col_values[-1] - col_values[0]  # Изменение за период
                    ])
            
            X.append(features)
            y.append(df.iloc[i]['signal'])
        
        return np.array(X), np.array(y)
    
    def train(self, df: pd.DataFrame, epochs=None, batch_size=None, lr=None):
        """Обучение на 50+ факторах"""
        logger.info(f"🧠 Обучение на {len(df)} образцов с {len(df.columns)-4} факторами...")
        
        X, y = self.prepare_data(df)
        
        if len(X) == 0:
            logger.error("❌ Нет данных для обучения")
            return {"accuracy": 0, "epochs": 0}
        
        logger.info(f"📊 Форма данных: X={X.shape}, y={y.shape}")
        
        # Нормализация данных
        X_scaled = self.scaler.fit_transform(X)
        
        # Разделение на train/test
        split_idx = int(len(X_scaled) * 0.8)
        X_train, X_test = X_scaled[:split_idx], X_scaled[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]
        
        # Обучение
        self.model.fit(X_train, y_train)
        
        # Оценка
        accuracy = self.model.score(X_test, y_test)
        
        logger.info(f"✅ MLP обучена. Accuracy: {accuracy:.2%}")
        logger.info(f"   Признаков: {X.shape[1]}")
        
        self.is_trained = True
        self.save()
        
        return {"accuracy": accuracy, "epochs": self.model.n_iter_, "features": X.shape[1]}
    
    def predict(self, df: pd.DataFrame):
        """Предсказание на 50+ факторах"""
        if not self.is_trained:
            self.load()
        
        if not self.is_trained:
            return {"signal": 0, "confidence": 0.5, "prob_up": 0.5}
        
        lookback = settings.LOOKBACK_PERIODS
        window = df.tail(lookback)
        
        # Извлекаем признаки тем же способом, что при обучении
        features = self._extract_features(window)
        
        X = np.array([features])
        X_scaled = self.scaler.transform(X)
        
        prob_up = self.model.predict_proba(X_scaled)[0][1]
        signal = 1 if prob_up > 0.5 else 0
        confidence = max(prob_up, 1 - prob_up)
        
        return {
            "signal": signal,
            "confidence": confidence,
            "prob_up": prob_up,
            "prob_down": 1 - prob_up,
            "features_count": len(features)
        }
    
    def _extract_features(self, window: pd.DataFrame) -> list:
        """Извлечение признаков из окна (должно совпадать с prepare_data)"""
        features = []
        
        # 1. Базовые признаки из цен
        for col in ['close', 'volume', 'rsi']:
            values = window[col].values
            features.extend([
                values[-1],                    # Последнее значение
                np.mean(values),               # Среднее
                np.std(values),                # Стандартное отклонение
                values[-1] - values[0],        # Изменение
                (values[-1] - values[0]) / (values[0] + 1e-8),  # Процентное изменение
                np.max(values),                # Максимум
                np.min(values),                # Минимум
                np.median(values),             # Медиана
                np.percentile(values, 25),     # 25-й перцентиль
                np.percentile(values, 75)      # 75-й перцентиль
            ])
        
        # 2. Тренды и скользящие средние
        close_values = window['close'].values
        sma_short = np.mean(close_values[-10:])
        sma_medium = np.mean(close_values[-20:])
        sma_long = np.mean(close_values[-50:])
        features.extend([
            sma_short,
            sma_medium,
            sma_long,
            sma_short - sma_long,  # Пересечение SMA
            sma_medium - sma_short  # Пересечение средних
        ])
        
        # 3. Волатильность
        features.extend([
            np.std(np.diff(close_values)),  # Волатильность цен
            np.std(window['volume'].values),  # Волатильность объема
            np.mean(np.abs(np.diff(close_values)))  # Среднее абсолютное изменение
        ])
        
        # 4. Внешние факторы (если есть)
        feature_cols = [col for col in window.columns if col not in ['close', 'volume', 'rsi', 'time', 'target', 'signal', 'price_change']]
        for col in feature_cols:
            col_values = window[col].values
            features.extend([
                col_values[-1],              # Последнее значение
                np.mean(col_values),         # Среднее
                np.std(col_values),          # Стандартное отклонение
                col_values[-1] - col_values[0]  # Изменение за период
            ])
        
        return features
    
    def save(self):
        """Сохранение модели"""
        os.makedirs("storage", exist_ok=True)
        joblib.dump(self.model, self.model_path)
        joblib.dump(self.scaler, self.scaler_path)
        logger.info(f"💾 Улучшенная модель сохранена: {self.model_path}")
    
    def load(self):
        """Загрузка модели"""
        if os.path.exists(self.model_path) and os.path.exists(self.scaler_path):
            self.model = joblib.load(self.model_path)
            self.scaler = joblib.load(self.scaler_path)
            self.is_trained = True
            logger.info("✅ Улучшенная модель загружена")
            return True
        else:
            logger.info("⚠️ Улучшенная модель не найдена")
            return False
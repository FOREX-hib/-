import logging
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from config.settings import settings

logger = logging.getLogger(__name__)


class TradingModel:
    def __init__(self):
        self.model = RandomForestClassifier(
            n_estimators=200,
            max_depth=15,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        )
        self.feature_columns = None
        self.model_path = "storage/trading_model.pkl"
        self.is_trained = False
    
    def train(self, df: pd.DataFrame):
        """Обучение модели"""
        logger.info(f"🧠 Обучение модели на {len(df)} образцов...")
        
        # Выбираем признаки (все колонки кроме целевой)
        # Исключаем временные метки и другие нечисловые признаки
        exclude_cols = ['signal', 'target', 'price_change', 'time', 'timestamp', 'date']
        feature_cols = [col for col in df.columns if col not in exclude_cols]
        X = df[feature_cols].fillna(0)
        y = df['signal'].fillna(0).astype(int)
        
        if len(X) < settings.MIN_TRAINING_SAMPLES:
            logger.warning(f"⚠️ Мало данных: {len(X)} (нужно {settings.MIN_TRAINING_SAMPLES})")
            if len(X) < 100:
                logger.error("❌ Слишком мало данных для обучения")
                return {"accuracy": 0, "samples": len(X)}
        
        # Сохраняем названия признаков
        self.feature_columns = X.columns.tolist()
        
        # Обучение
        self.model.fit(X, y)
        
        # Оценка
        predictions = self.model.predict(X)
        accuracy = accuracy_score(y, predictions)
        
        logger.info(f"✅ Модель обучена. Accuracy: {accuracy:.2%}")
        
        self.is_trained = True
        self.save()
        
        return {"accuracy": accuracy, "samples": len(X)}
    
    def predict(self, df: pd.DataFrame):
        """Предсказание"""
        if not self.is_trained:
            self.load()
        
        if not self.is_trained:
            return {"signal": 0, "confidence": 0.5, "prob_up": 0.5}
        
        # Используем те же признаки, что при обучении
        if self.feature_columns is None:
            logger.error("❌ Не определены признаки модели")
            return {"signal": 0, "confidence": 0.5, "prob_up": 0.5}
        
        # Исключаем временные метки при предсказании
        feature_cols = [col for col in self.feature_columns if col not in ['time', 'timestamp', 'date']]
        X = df[feature_cols].fillna(0).tail(1)
        
        # Предсказание вероятности
        proba = self.model.predict_proba(X)[0]
        prob_up = proba[1] if len(proba) > 1 else 0.5
        confidence = max(prob_up, 1 - prob_up)
        
        return {
            "signal": 1 if prob_up > 0.5 else 0,
            "confidence": confidence,
            "prob_up": prob_up,
            "prob_down": 1 - prob_up
        }
    
    def save(self):
        """Сохранение модели"""
        os.makedirs("storage", exist_ok=True)
        joblib.dump(self.model, self.model_path)
        logger.info(f"💾 Модель сохранена: {self.model_path}")
    
    def load(self):
        """Загрузка модели"""
        if os.path.exists(self.model_path):
            self.model = joblib.load(self.model_path)
            self.is_trained = True
            logger.info("✅ Модель загружена")
            return True
        else:
            logger.info("⚠️ Модель не найдена")
            return False


class EnsembleModel:
    """Ансамбль моделей: RandomForest + MLP"""
    
    def __init__(self):
        self.rf_model = TradingModel()
        self.mlp_model = None
        self.model_path = os.path.join("storage", "ensemble_model.pkl")
        
        # Пытаемся загрузить MLP
        try:
            from ml.lstm_model import LSTMTradingModel
            self.mlp_model = LSTMTradingModel()
            self.mlp_model.load()
            logger.info("✅ Ансамбль готов: RF + MLP")
        except Exception as e:
            logger.warning(f"⚠️ MLP не загружена: {e}")
    
    def train(self, df: pd.DataFrame):
        """Обучение обеих моделей"""
        logger.info("🎯 Обучение ансамбля моделей...")
        
        # Обучаем RandomForest
        rf_metrics = self.rf_model.train(df)
        
        # Обучаем MLP (если доступна)
        mlp_metrics = None
        if self.mlp_model:
            try:
                mlp_metrics = self.mlp_model.train(df, epochs=200)
            except Exception as e:
                logger.error(f"❌ Ошибка обучения MLP: {e}")
        
        result = {
            "rf_accuracy": rf_metrics["accuracy"],
            "samples": rf_metrics["samples"]
        }
        
        if mlp_metrics:
            result["mlp_accuracy"] = mlp_metrics["accuracy"]
        
        return result
    
    def predict(self, df: pd.DataFrame):
        """Предсказание ансамбля"""
        rf_pred = self.rf_model.predict(df)
        
        # Если MLP доступна, используем ансамбль
        if self.mlp_model and self.mlp_model.is_trained:
            mlp_pred = self.mlp_model.predict(df)
            
            # Усредняем предсказания (взвешенное среднее)
            # MLP получает больший вес если её accuracy выше
            rf_weight = 0.4
            mlp_weight = 0.6
            
            avg_prob_up = (rf_pred["prob_up"] * rf_weight + 
                          mlp_pred["prob_up"] * mlp_weight)
            
            signal = 1 if avg_prob_up > 0.5 else 0
            confidence = max(avg_prob_up, 1 - avg_prob_up)
            
            return {
                "signal": signal,
                "confidence": confidence,
                "prob_up": avg_prob_up,
                "rf_confidence": rf_pred["confidence"],
                "mlp_confidence": mlp_pred["confidence"],
                "ensemble": True
            }
        else:
            # Только RandomForest
            return rf_pred
    
    def save(self):
        """Сохранение ансамбля"""
        self.rf_model.save()
        if self.mlp_model:
            self.mlp_model.save()
    
    def load(self):
        """Загрузка ансамбля"""
        rf_loaded = self.rf_model.load()
        
        if self.mlp_model:
            mlp_loaded = self.mlp_model.load()
            return rf_loaded and mlp_loaded
        
        return rf_loaded
import logging
import json
import os
from datetime import datetime

logger = logging.getLogger(__name__)


class VirtualWallet:
    def __init__(self, initial_balance: float = 100.0):
        self.balance = initial_balance
        self.initial_balance = initial_balance
        self.positions = []  # Открытые позиции
        self.trade_history = []  # История сделок
        self.wallet_file = "storage/virtual_wallet.json"
        
        # Загружаем сохраненный кошелек
        self.load()
    
    def open_position(self, side: str, entry_price: float, amount_usdt: float) -> dict:
        """Открытие виртуальной позиции"""
        if amount_usdt > self.balance:
            logger.error(f"❌ Недостаточно средств: {self.balance:.2f} < {amount_usdt:.2f}")
            return None
        
        # Размер контракта (для PAXG_USDT: 1 контракт = 0.01 унции)
        contract_size = 0.01
        contracts = int(amount_usdt / (entry_price * contract_size))
        
        if contracts < 1:
            contracts = 1
        
        position = {
            "id": len(self.positions) + 1,
            "side": side,
            "entry_price": entry_price,
            "contracts": contracts,
            "amount_usdt": amount_usdt,
            "timestamp": datetime.now().isoformat(),
            "status": "open"
        }
        
        self.positions.append(position)
        self.balance -= amount_usdt
        
        logger.info(f"✅ Открыта виртуальная позиция: {side.upper()} {contracts} контрактов по ${entry_price:.2f}")
        
        self.save()
        return position
    
    def close_position(self, position_id: int, current_price: float) -> dict:
        """Закрытие виртуальной позиции"""
        position = None
        for pos in self.positions:
            if pos["id"] == position_id and pos["status"] == "open":
                position = pos
                break
        
        if not position:
            logger.error(f"❌ Позиция {position_id} не найдена")
            return None
        
        # Расчет PnL
        if position["side"] == "long":
            pnl_pct = (current_price - position["entry_price"]) / position["entry_price"]
        else:
            pnl_pct = (position["entry_price"] - current_price) / position["entry_price"]
        
        pnl_usdt = position["amount_usdt"] * pnl_pct
        
        # Возвращаем средства
        self.balance += position["amount_usdt"] + pnl_usdt
        
        # Закрываем позицию
        position["status"] = "closed"
        position["exit_price"] = current_price
        position["pnl_usdt"] = pnl_usdt
        position["pnl_pct"] = pnl_pct
        position["closed_at"] = datetime.now().isoformat()
        
        # Добавляем в историю
        self.trade_history.append(position)
        
        logger.info(f"✅ Закрыта позиция {position_id}: PnL ${pnl_usdt:.2f} ({pnl_pct:.2%})")
        
        self.save()
        return position
    
    def get_open_positions(self) -> list:
        """Получение открытых позиций"""
        return [pos for pos in self.positions if pos["status"] == "open"]
    
    def get_stats(self) -> dict:
        """Статистика торговли"""
        total_trades = len(self.trade_history)
        wins = sum(1 for t in self.trade_history if t["pnl_usdt"] > 0)
        losses = sum(1 for t in self.trade_history if t["pnl_usdt"] < 0)
        total_pnl = sum(t["pnl_usdt"] for t in self.trade_history)
        
        win_rate = (wins / total_trades * 100) if total_trades > 0 else 0
        
        return {
            "total_trades": total_trades,
            "wins": wins,
            "losses": losses,
            "win_rate": win_rate,
            "total_pnl": total_pnl,
            "current_balance": self.balance,
            "initial_balance": self.initial_balance,
            "roi": ((self.balance - self.initial_balance) / self.initial_balance * 100)
        }
    
    def save(self):
        """Сохранение кошелька"""
        os.makedirs("storage", exist_ok=True)
        data = {
            "balance": self.balance,
            "initial_balance": self.initial_balance,
            "positions": self.positions,
            "trade_history": self.trade_history
        }
        with open(self.wallet_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        logger.debug(f"💾 Кошелек сохранен: {self.wallet_file}")
    
    def load(self):
        """Загрузка кошелька"""
        if os.path.exists(self.wallet_file):
            try:
                with open(self.wallet_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.balance = data.get("balance", self.initial_balance)
                self.initial_balance = data.get("initial_balance", self.initial_balance)
                self.positions = data.get("positions", [])
                self.trade_history = data.get("trade_history", [])
                logger.info(f"✅ Кошелек загружен. Баланс: ${self.balance:.2f}")
            except Exception as e:
                logger.error(f"Ошибка загрузки кошелька: {e}")
        else:
            logger.info(f"💰 Создан новый виртуальный кошелек: ${self.initial_balance:.2f}")
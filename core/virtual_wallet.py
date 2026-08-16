import logging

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
        """Открытие виртуальной позиции (фьючерсы BTC)"""
        if amount_usdt > self.balance:
            logger.error(f"❌ Недостаточно средств: {self.balance:.2f} < {amount_usdt:.2f}")
            return None
        
        # Для Bitcoin фьючерсов: размер в USDT
        # Кредитное плечо уже учтено в стратегии
        contracts = amount_usdt / entry_price  # Количество BTC
        
        if contracts < 0.0001:  # Минимальный размер для BTC
            contracts = 0.0001
        
        position = {
            "id": len(self.positions) + 1,
            "side": side,
            "entry_price": entry_price,
            "contracts": contracts,
            "amount_usdt": amount_usdt,
            "timestamp": __import__('datetime').datetime.now().isoformat(),
            "status": "open"
        }
        
        self.positions.append(position)
        self.balance -= amount_usdt
        
        logger.info(f"✅ Открыта виртуальная позиция: {side.upper()} {contracts:.6f} BTC по ${entry_price:.2f}")
        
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
        
        # Расчет PnL для фьючерсов
        if position["side"] == "long":
            pnl_pct = (current_price - position["entry_price"]) / position["entry_price"]
        else:
            pnl_pct = (position["entry_price"] - current_price) / position["entry_price"]
        
        pnl_usdt = position["amount_usdt"] * pnl_pct
        
        # Возвращаем средства + PnL
        self.balance += position["amount_usdt"] + pnl_usdt
        
        # Закрываем позицию
        position["status"] = "closed"
        position["exit_price"] = current_price
        position["pnl_usdt"] = pnl_usdt
        position["pnl_pct"] = pnl_pct
        position["closed_at"] = __import__('datetime').datetime.now().isoformat()
        
        # Добавляем в историю
        self.trade_history.append(position)
        
        logger.info(f"✅ Закрыта позиция {position_id}: PnL ${pnl_usdt:+.2f} ({pnl_pct:+.2%})")
        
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
        import os
        import json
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
        import os
        import json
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
            logger.info(f"💰 Создан новый виртуальный кошелек: ${self.initial_balance:.2f} (обучение)")
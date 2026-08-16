import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from config.settings import settings
from core.bot_engine import BotEngine

logger = logging.getLogger(__name__)


class TelegramBotHandler:
    def __init__(self, bot_engine: BotEngine):
        self.bot_engine = bot_engine
        self.app = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()
        self._register_handlers()
    
    def _register_handlers(self):
        self.app.add_handler(CommandHandler("start", self.start_command))
        self.app.add_handler(CommandHandler("status", self.status_command))
        self.app.add_handler(CommandHandler("balance", self.balance_command))
        self.app.add_handler(CommandHandler("stop", self.stop_command))
        self.app.add_handler(CommandHandler("retrain", self.retrain_command))
        self.app.add_handler(CommandHandler("trade", self.trade_command))
        self.app.add_handler(CommandHandler("stats", self.stats_command))
        self.app.add_handler(CommandHandler("report", self.report_command))
        self.app.add_handler(CallbackQueryHandler(self.button_callback))
    
    async def _check_user(self, update: Update) -> bool:
        if update.effective_user.id != settings.TELEGRAM_USER_ID:
            if update.message:
                try:
                    await update.message.reply_text("⛔ Доступ запрещен", parse_mode='HTML')
                except Exception as e:
                    logger.error(f"❌ Ошибка отправки сообщения: {e}")
            return False
        return True
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await self._check_user(update):
            return
        
        # Красивое меню с эмодзи
        keyboard = [
            [
                InlineKeyboardButton("🚀 Запустить бота", callback_data="start_bot"),
                InlineKeyboardButton("⏸️ Остановить", callback_data="stop_bot")
            ],
            [
                InlineKeyboardButton("📊 Статус", callback_data="status"),
                InlineKeyboardButton("💰 Баланс", callback_data="balance")
            ],
            [
                InlineKeyboardButton("📈 Торговать сейчас", callback_data="trade_now"),
                InlineKeyboardButton("🧠 Переобучить модель", callback_data="retrain")
            ],
            [
                InlineKeyboardButton("📉 Полная статистика", callback_data="full_stats"),
                InlineKeyboardButton("📋 Отчёт", callback_data="report")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        try:
            await update.message.reply_text(
                "🤖 <b>Bitcoin Futures Trading Bot</b>\n\n"
                "💰 Виртуальный депозит: <b>$100 USDT</b> (обучение)\n"
                "📈 Инструмент: <b>BTC/USDT фьючерсы</b>\n"
                "🧠 Модель: <b>RandomForest + MLP нейросеть</b>\n"
                "🎯 leverage: <b>x{}</b>\n\n"
                "<i>Бот использует 50+ индикаторов для анализа рынка и принимает торговые решения на основе машинного обучения.</i>\n\n"
                "<b>Выберите действие:</b>".format(settings.LEVERAGE),
                parse_mode='HTML',
                reply_markup=reply_markup
            )
        except Exception as e:
            logger.error(f"❌ Ошибка отправки /start: {e}")
            pass
    
    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await self._check_user(update):
            return
        
        try:
            status = self.bot_engine.get_status()
            
            text = (
                f"📊 <b>Статус бота</b>\n\n"
                f"{'🟢 Работает' if status['is_running'] else '⚪ Остановлен'}\n\n"
                f"💰 <b>Виртуальный счет (обучение):</b>\n"
                f"   Баланс: <b>${status['balance']:.2f}</b>\n"
                f"   Начальный: ${status['initial_balance']:.2f}\n"
                f"   ROI: <b>{status['roi']:+.2f}%</b>\n\n"
                f"📈 <b>Торговая статистика:</b>\n"
                f"   Всего сделок: {status['total_trades']}\n"
                f"   ✅ Выигрышных: {status['wins']}\n"
                f"   ❌ Проигрышных: {status['losses']}\n"
                f"   🎯 Win Rate: {status['win_rate']:.1f}%\n"
                f"   💵 PnL: <b>${status['total_pnl']:+.2f}</b>\n\n"
                f"🧠 <b>Модель:</b>\n"
                f"   Обучена: {'✅' if status['model_trained'] else '❌'}\n"
                f"   Открытых позиций: {status['open_positions']}\n"
            )
            
            await update.message.reply_text(text, parse_mode='HTML')
        except Exception as e:
            logger.error(f"❌ Ошибка /status: {e}")
            try:
                await update.message.reply_text("⚠️ Ошибка получения статуса", parse_mode='HTML')
            except:
                pass
    
    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Полная статистика"""
        if not await self._check_user(update):
            return
        
        try:
            status = self.bot_engine.get_status()
            
            text = (
                f"📉 <b>ПОЛНАЯ СТАТИСТИКА</b>\n\n"
                f"💰 Баланс: <b>${status['balance']:.2f}</b> / ${status['initial_balance']:.2f}\n"
                f"📊 ROI: <b>{status['roi']:+.2f}%</b>\n\n"
                f"Всего сделок: {status['total_trades']}\n"
                f"✅ Выигрышных: {status['wins']}\n"
                f"❌ Проигрышных: {status['losses']}\n"
                f"🎯 Win Rate: {status['win_rate']:.1f}%\n"
                f"💵 Общий PnL: <b>${status['total_pnl']:+.2f}</b>\n\n"
                f"📍 Открытых позиций: {status['open_positions']}\n"
            )
            
            await update.message.reply_text(text, parse_mode='HTML')
        except Exception as e:
            logger.error(f"❌ Ошибка /stats: {e}")
            try:
                await update.message.reply_text("⚠️ Ошибка получения статистики", parse_mode='HTML')
            except:
                pass
    
    async def report_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Детальный отчёт о работе бота"""
        if not await self._check_user(update):
            return
        
        try:
            status = self.bot_engine.get_status()
            wallet_stats = self.bot_engine.wallet.get_stats()
            
            text = (
                f"📋 <b>ДЕТАЛЬНЫЙ ОТЧЁТ БОТА</b>\n\n"
                f"⏰ <b>Время работы:</b>\n"
                f"   Последнее переобучение: {status.get('last_retrain', 'Неизвестно')}\n\n"
                
                f"💰 <b>Финансы:</b>\n"
                f"   Начальный баланс: ${status['initial_balance']:.2f}\n"
                f"   Текущий баланс: <b>${status['balance']:.2f}</b>\n"
                f"   Прибыль/Убыток: <b>${status['total_pnl']:+.2f}</b>\n"
                f"   ROI: <b>{status['roi']:+.2f}%</b>\n\n"
                
                f"📈 <b>Торговая статистика:</b>\n"
                f"   Всего сделок: {status['total_trades']}\n"
                f"   ✅ Выигрышных: {status['wins']}\n"
                f"   ❌ Проигрышных: {status['losses']}\n"
                f"   🎯 Win Rate: {status['win_rate']:.1f}%\n"
                f"   📍 Открытых позиций: {status['open_positions']}\n\n"
                
                f"🧠 <b>Модель:</b>\n"
                f"   Обучена: {'✅ Да' if status['model_trained'] else '❌ Нет'}\n"
            )
            
            # Последние 5 сделок
            trade_history = self.bot_engine.wallet.trade_history[-5:]
            if trade_history:
                text += "\n📖 <b>Последние 5 сделок:</b>\n"
                for i, trade in enumerate(trade_history, 1):
                    pnl_sign = "✅" if trade["pnl_usdt"] >= 0 else "❌"
                    text += f"   {pnl_sign} #{i}: {trade['pnl_usdt']:+.2f}$ ({trade['pnl_pct']:+.2%})\n"
            else:
                text += "\n📖 <b>Последние сделки:</b>\n   Пока нет сделок\n"
            
            await update.message.reply_text(text, parse_mode='HTML')
        except Exception as e:
            logger.error(f"❌ Ошибка /report: {e}")
            try:
                await update.message.reply_text("⚠️ Ошибка генерации отчёта", parse_mode='HTML')
            except:
                pass
    
    async def balance_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await self._check_user(update):
            return
        
        try:
            status = self.bot_engine.get_status()
            text = (
                f"💰 <b>Виртуальный баланс (обучение)</b>\n\n"
                f"Текущий: <b>${status['balance']:.2f}</b>\n"
                f"Начальный: ${status['initial_balance']:.2f}\n"
                f"ROI: <b>{status['roi']:+.2f}%</b>"
            )
            await update.message.reply_text(text, parse_mode='HTML')
        except Exception as e:
            logger.error(f"❌ Ошибка /balance: {e}")
            try:
                await update.message.reply_text("⚠️ Ошибка получения баланса", parse_mode='HTML')
            except:
                pass
    
    async def stop_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await self._check_user(update):
            return
        
        try:
            self.bot_engine.stop()
            await update.message.reply_text("🛑 <b>Бот остановлен</b>", parse_mode='HTML')
        except Exception as e:
            logger.error(f"❌ Ошибка /stop: {e}")
            try:
                await update.message.reply_text("⚠️ Ошибка остановки", parse_mode='HTML')
            except:
                pass
    
    async def retrain_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await self._check_user(update):
            return
        
        try:
            await update.message.reply_text("🔄 Начинаю переобучение модели (это займёт 1-2 минуты)...")
            result = self.bot_engine.force_retrain()
            
            if result.get("trained"):
                metrics = result["metrics"]
                text = (
                    f"✅ <b>Модель переобучена!</b>\n\n"
                    f"Accuracy: <b>{metrics['accuracy']:.2%}</b>\n"
                    f"Выборок: {metrics['samples']}\n"
                )
                if "mlp_accuracy" in metrics:
                    text += f"MLP Accuracy: <b>{metrics['mlp_accuracy']:.2%}</b>\n"
                await update.message.reply_text(text, parse_mode='HTML')
            else:
                await update.message.reply_text("❌ Ошибка переобучения", parse_mode='HTML')
        except Exception as e:
            logger.error(f"❌ Ошибка /retrain: {e}")
            try:
                await update.message.reply_text("⚠️ Ошибка переобучения", parse_mode='HTML')
            except:
                pass
    
    async def trade_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await self._check_user(update):
            return
        
        try:
            await update.message.reply_text("📈 Выполняю торговый цикл...")
            self.bot_engine._execute_trade_cycle()
            status = self.bot_engine.get_status()
            text = (
                f"✅ <b>Цикл выполнен</b>\n"
                f"Баланс: ${status['balance']:.2f}\n"
                f"Позиций: {status['open_positions']}"
            )
            await update.message.reply_text(text, parse_mode='HTML')
        except Exception as e:
            logger.error(f"❌ Ошибка /trade: {e}")
            try:
                await update.message.reply_text("⚠️ Ошибка выполнения цикла", parse_mode='HTML')
            except:
                pass
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        
        if not await self._check_user(update):
            return
        
        data = query.data
        
        try:
            if data == "start_bot":
                if self.bot_engine.start():
                    await query.edit_message_text("🚀 <b>Бот запущен! Торговля началась.</b>", parse_mode='HTML')
                else:
                    await query.edit_message_text("❌ Ошибка запуска")
            
            elif data == "stop_bot":
                self.bot_engine.stop()
                await query.edit_message_text("🛑 <b>Бот остановлен</b>", parse_mode='HTML')
            
            elif data == "status":
                status = self.bot_engine.get_status()
                text = (
                    f"📊 <b>Статус</b>\n\n"
                    f"Работает: {'🟢' if status['is_running'] else '⚪'}\n"
                    f"Баланс: <b>${status['balance']:.2f}</b>\n"
                    f"ROI: <b>{status['roi']:+.2f}%</b>\n"
                    f"Сделок: {status['total_trades']}\n"
                    f"Win Rate: {status['win_rate']:.1f}%\n"
                    f"PnL: <b>${status['total_pnl']:+.2f}</b>\n"
                    f"Позиций: {status['open_positions']}\n"
                )
                await query.edit_message_text(text, parse_mode='HTML')
            
            elif data == "balance":
                status = self.bot_engine.get_status()
                text = (
                    f"💰 <b>Баланс (обучение)</b>\n\n"
                    f"Текущий: <b>${status['balance']:.2f}</b>\n"
                    f"Начальный: ${status['initial_balance']:.2f}\n"
                    f"ROI: <b>{status['roi']:+.2f}%</b>"
                )
                await query.edit_message_text(text, parse_mode='HTML')
            
            elif data == "trade_now":
                await query.edit_message_text("📈 Выполняю торговый цикл...")
                self.bot_engine._execute_trade_cycle()
                status = self.bot_engine.get_status()
                text = (
                    f"✅ <b>Цикл выполнен</b>\n"
                    f"Баланс: ${status['balance']:.2f}\n"
                    f"Позиций: {status['open_positions']}"
                )
                await query.message.reply_text(text, parse_mode='HTML')
            
            elif data == "retrain":
                await query.edit_message_text("🔄 Переобучение модели...")
                result = self.bot_engine.force_retrain()
                if result.get("trained"):
                    await query.message.reply_text(f"✅ Accuracy: <b>{result['metrics']['accuracy']:.2%}</b>", parse_mode='HTML')
                else:
                    await query.message.reply_text("❌ Ошибка переобучения")
            
            elif data == "full_stats":
                status = self.bot_engine.get_status()
                text = (
                    f"📉 <b>ПОЛНАЯ СТАТИСТИКА</b>\n\n"
                    f"💰 Баланс: <b>${status['balance']:.2f}</b> / ${status['initial_balance']:.2f}\n"
                    f"📊 ROI: <b>{status['roi']:+.2f}%</b>\n\n"
                    f"Всего сделок: {status['total_trades']}\n"
                    f"✅ Выигрышных: {status['wins']}\n"
                    f"❌ Проигрышных: {status['losses']}\n"
                    f"🎯 Win Rate: {status['win_rate']:.1f}%\n"
                    f"💵 Общий PnL: <b>${status['total_pnl']:+.2f}</b>\n"
                    f"📍 Открытых позиций: {status['open_positions']}\n"
                )
                await query.edit_message_text(text, parse_mode='HTML')
            
            elif data == "report":
                # Вызываем report_command
                await self.report_command(update, context)
        
        except Exception as e:
            logger.error(f"❌ Ошибка в кнопке {data}: {e}")
            try:
                await query.edit_message_text("⚠️ Ошибка обработки запроса")
            except:
                pass
    
    def run(self):
        logger.info("Запуск Telegram бота")
        self.app.run_polling(allowed_updates=Update.ALL_TYPES)
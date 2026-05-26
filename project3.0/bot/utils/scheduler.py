import asyncio
from datetime import datetime, time
from bot.models.database import db
from bot.utils.ai import groq_client
from bot.utils.market import market_data
from telegram.ext import Application

class Scheduler:
    def __init__(self, app: Application):
        self.app = app
        self.running = False
        self.tasks = []
    
    async def start(self):
        """Запуск планировщика"""
        self.running = True
        self.tasks = [
            asyncio.create_task(self.morning_posts_loop()),
            asyncio.create_task(self.analysis_posts_loop()),
            asyncio.create_task(self.idea_posts_loop()),
            asyncio.create_task(self.signal_monitoring_loop())
        ]
    
    async def stop(self):
        """Остановка планировщика"""
        self.running = False
        for task in self.tasks:
            task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
    
    async def morning_posts_loop(self):
        """Цикл публикации утренних постов"""
        while self.running:
            try:
                channels = await db.get_all_active_channels()
                
                for channel in channels:
                    channel_id = channel['channel_id']
                    settings = await db.get_morning_settings(channel_id) or await db.get_schedule_settings(channel_id)
                    
                    if not settings:
                        continue
                    
                    # Проверка времени
                    post_time = settings.get('post_time') or settings.get('morning_time', '08:00')
                    current_time = datetime.now().strftime('%H:%M')
                    
                    if current_time == post_time and settings.get('enabled', True):
                        await self.send_morning_post(channel_id, settings)
                
                await asyncio.sleep(60)  # Проверка каждую минуту
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Error in morning posts loop: {e}")
                await asyncio.sleep(60)
    
    async def analysis_posts_loop(self):
        """Цикл публикации аналитических постов"""
        while self.running:
            try:
                channels = await db.get_all_active_channels()
                
                for channel in channels:
                    channel_id = channel['channel_id']
                    settings = await db.get_analysis_settings(channel_id) or await db.get_schedule_settings(channel_id)
                    
                    if not settings:
                        continue
                    
                    post_time = settings.get('post_time') or settings.get('analysis_time', '12:00')
                    current_time = datetime.now().strftime('%H:%M')
                    
                    if current_time == post_time and settings.get('enabled', True):
                        await self.send_analysis_post(channel_id, settings)
                
                await asyncio.sleep(60)
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Error in analysis posts loop: {e}")
                await asyncio.sleep(60)
    
    async def idea_posts_loop(self):
        """Цикл публикации постов-разбавлений"""
        while self.running:
            try:
                channels = await db.get_all_active_channels()
                
                for channel in channels:
                    channel_id = channel['channel_id']
                    settings = await db.get_idea_settings(channel_id) or await db.get_schedule_settings(channel_id)
                    
                    if not settings:
                        continue
                    
                    post_time = settings.get('post_time') or settings.get('idea_time', '18:00')
                    current_time = datetime.now().strftime('%H:%M')
                    
                    if current_time == post_time and settings.get('enabled', True):
                        await self.send_idea_post(channel_id, settings)
                
                await asyncio.sleep(60)
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Error in idea posts loop: {e}")
                await asyncio.sleep(60)
    
    async def signal_monitoring_loop(self):
        """Цикл мониторинга сигналов"""
        while self.running:
            try:
                signals = await db.get_active_signals()
                
                for signal in signals:
                    symbol = signal['symbol']
                    entry_price = signal['entry_price']
                    stop_loss = signal['stop_loss']
                    take_profit = signal['take_profit']
                    channel_id = signal['channel_id']
                    
                    # Получение текущей цены
                    ticker = await market_data.get_ticker(symbol)
                    if ticker:
                        current_price = ticker['last']
                        
                        # Получение настроек мониторинга
                        monitor_settings = await db.get_signal_monitor_settings(channel_id) or {}
                        
                        # Проверка статуса сигнала
                        status_message, new_status = await groq_client.monitor_signal(
                            symbol, entry_price, current_price,
                            stop_loss, take_profit, monitor_settings
                        )
                        
                        if status_message:
                            # Отправка уведомления в канал
                            try:
                                bot = self.app.bot
                                # Удаление @ из channel_id если это username
                                chat_id = channel_id.replace('@', '') if channel_id.startswith('@') else channel_id
                                await bot.send_message(chat_id=chat_id, text=status_message, parse_mode='Markdown')
                                
                                # Обновление статуса в БД
                                if new_status != "active":
                                    await db.update_signal_status(signal['id'], new_status)
                            
                            except Exception as e:
                                print(f"Error sending signal update: {e}")
                
                await asyncio.sleep(30)  # Проверка каждые 30 секунд
            
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Error in signal monitoring loop: {e}")
                await asyncio.sleep(30)
    
    async def send_morning_post(self, channel_id: str, settings: dict):
        """Отправка утреннего поста"""
        try:
            # Получение контекста
            recent_posts = await db.get_recent_posts(channel_id, limit=5)
            context = "\n".join([p['content'] for p in recent_posts]) if recent_posts else ""
            
            # Генерация поста
            style = settings.get('style_type', 'mixed')
            templates = settings.get('selected_templates', '[]')
            custom_greeting = settings.get('custom_greeting')
            
            content = await groq_client.generate_morning_post(style, templates, context, custom_greeting)
            
            # Форматирование
            design_settings = await db.get_post_design_settings(channel_id) or {}
            formatted_content = await groq_client.format_post_content(content, design_settings)
            
            # Отправка
            bot = self.app.bot
            chat_id = channel_id.replace('@', '') if channel_id.startswith('@') else channel_id
            
            message = await bot.send_message(
                chat_id=chat_id,
                text=formatted_content,
                parse_mode='Markdown'
            )
            
            # Сохранение в историю
            await db.add_post_to_history(channel_id, 'morning', content, message.message_id)
        
        except Exception as e:
            print(f"Error sending morning post: {e}")
    
    async def send_analysis_post(self, channel_id: str, settings: dict):
        """Отправка аналитического поста с SMC разбором"""
        try:
            # Получение рыночных данных
            # Для примера берем BTC/USDT, в реальности можно перебирать топ монет
            symbol = "BTC/USDT"
            market_info = await market_data.get_market_data(symbol)
            
            if not market_info:
                return
            
            # Получение контекста
            recent_posts = await db.get_recent_posts(channel_id, limit=10)
            context = "\n".join([p['content'] for p in recent_posts]) if recent_posts else ""
            
            # SMC анализ через AI
            content = await groq_client.analyze_market_smc(symbol, market_info, context)
            
            # Форматирование
            design_settings = await db.get_post_design_settings(channel_id) or {}
            formatted_content = await groq_client.format_post_content(content, design_settings)
            
            # Отправка
            bot = self.app.bot
            chat_id = channel_id.replace('@', '') if channel_id.startswith('@') else channel_id
            
            message = await bot.send_message(
                chat_id=chat_id,
                text=formatted_content,
                parse_mode='Markdown'
            )
            
            # Сохранение в историю
            await db.add_post_to_history(channel_id, 'analysis', content, message.message_id)
            
            # Если есть сигнал - добавляем в активные
            # Парсим сигнал из контента (упрощенно)
            if "ENTRY" in content.upper() or "ВХОД" in content.upper():
                # Здесь нужна более сложная логика парсинга
                pass
        
        except Exception as e:
            print(f"Error sending analysis post: {e}")
    
    async def send_idea_post(self, channel_id: str, settings: dict):
        """Отправка поста-разбавления"""
        try:
            # Получение контекста
            recent_posts = await db.get_recent_posts(channel_id, limit=5)
            context = "\n".join([p['content'] for p in recent_posts]) if recent_posts else ""
            
            templates = settings.get('selected_templates', '[]')
            
            # Генерация поста
            content = await groq_client.generate_idea_post(templates, context)
            
            # Форматирование
            design_settings = await db.get_post_design_settings(channel_id) or {}
            formatted_content = await groq_client.format_post_content(content, design_settings)
            
            # Отправка
            bot = self.app.bot
            chat_id = channel_id.replace('@', '') if channel_id.startswith('@') else channel_id
            
            message = await bot.send_message(
                chat_id=chat_id,
                text=formatted_content,
                parse_mode='Markdown'
            )
            
            # Сохранение в историю
            await db.add_post_to_history(channel_id, 'idea', content, message.message_id)
        
        except Exception as e:
            print(f"Error sending idea post: {e}")

scheduler = None

def init_scheduler(app: Application):
    global scheduler
    scheduler = Scheduler(app)
    return scheduler

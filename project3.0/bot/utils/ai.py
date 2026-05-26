import aiohttp
from groq import AsyncGroq
from bot.config import GROQ_API_KEY, GROQ_MODEL

class GroqClient:
    def __init__(self, api_key=GROQ_API_KEY):
        self.client = AsyncGroq(api_key=api_key)
        self.model = GROQ_MODEL
    
    async def generate_text(self, prompt: str, system_prompt: str = None, temperature: float = 0.7):
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({"role": "user", "content": prompt})
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=2000
        )
        
        return response.choices[0].message.content
    
    async def analyze_market_smc(self, symbol: str, market_data: dict, context: str = ""):
        """Анализ рынка с использованием SMC (Smart Money Concepts)"""
        
        system_prompt = """Ты профессиональный трейдер, эксперт в Smart Money Concepts (SMC).
Ты анализируешь криптовалютный рынок и ищешь качественные сетапы.
Ты знаешь и понимаешь:
- Order Blocks (OB) - зоны интереса крупных игроков
- Fair Value Gaps (FVG) - дисбалансы цены
- Swing Highs/Lows - свинги
- Highs/Lows - хаи и лоу
- Liquidity - ликвидность
- Market Structure - структура рынка

Твой анализ должен быть четким, понятным, с конкретными уровнями."""

        prompt = f"""
Проанализируй {symbol} на основе данных:
{market_data}

Контекст предыдущих постов (если есть):
{context}

Дай полный SMC анализ с:
1. Текущая структура рынка
2. Ключевые уровни (Order Blocks, FVG)
3. Свинги (Highs/Lows)
4. Потенциальные сетапы для входа
5. Уровни стоп-лосса и тейк-профита
6. Вероятность срабатывания (0-100%)

Ответ должен быть в формате готового поста для Telegram канала.
"""
        
        return await self.generate_text(prompt, system_prompt, temperature=0.5)
    
    async def generate_morning_post(self, style: str, templates: list, context: str = "", custom_greeting: str = None):
        """Генерация утреннего поста"""
        
        system_prompt = """Ты ведешь Telegram канал по трейдингу.
Твоя задача - создавать engaging утренние посты.
Стили могут быть разными:
- Доброе утро с позитивным настроением
- Короткий рассказ/история
- Утренний разбор Bitcoin (что случилось за ночь)
- Мотивационный пост
- Образовательный мини-контент

Пиши живым языком, с эмодзи, но без перебора."""

        prompt = f"""
Стиль поста: {style}
Доступные шаблоны: {templates}
Предыдущий контекст: {context}
{f'Пользовательское приветствие: {custom_greeting}' if custom_greeting else ''}

Создай утренний пост для Telegram канала о трейдинге.
Пост должен быть коротким (100-300 слов), engaging и соответствовать выбранному стилю.
"""
        
        return await self.generate_text(prompt, system_prompt, temperature=0.8)
    
    async def generate_idea_post(self, templates: list, context: str = ""):
        """Генерация поста-разбавления (идеи, мысли, образовательный контент)"""
        
        system_prompt = """Ты создаешь разнообразный контент для Telegram канала о трейдинге.
Посты-разбавления могут быть:
- Образовательными (обучение терминам, стратегиям)
- Мотивационными
- Новостными
- Аналитическими размышлениями
- Историями из трейдинга
- Советами по риск-менеджменту

Пиши интересно и понятно."""

        prompt = f"""
Шаблоны: {templates}
Контекст канала: {context}

Создай интересный пост-разбавление для Telegram канала о трейдинге.
Пост должен быть полезным или интересным, не обязательно про сигналы.
Длина: 150-400 слов.
"""
        
        return await self.generate_text(prompt, system_prompt, temperature=0.8)
    
    async def format_post_content(self, content: str, design_settings: dict):
        """Форматирование контента поста согласно настройкам дизайна"""
        
        formatted = content
        
        # Bold
        if design_settings.get('bold_enabled', True):
            pass  # Уже должно быть в контенте
        
        # Quotes
        if not design_settings.get('quote_enabled', True):
            formatted = formatted.replace('> ', '')
        
        # Emoji
        if not design_settings.get('emoji_enabled', True):
            # Простая эмуляция удаления эмодзи
            import re
            emoji_pattern = re.compile("["
                u"\U0001F600-\U0001F64F"
                u"\U0001F300-\U0001F5FF"
                u"\U0001F680-\U0001F6FF"
                u"\U0001F1E0-\U0001F1FF"
                u"\U00002702-\U000027B0"
                u"\U000024C2-\U0001F251"
                "]+", flags=re.UNICODE)
            formatted = emoji_pattern.sub(r'', formatted)
        
        return formatted
    
    async def monitor_signal(self, symbol: str, entry_price: float, current_price: float,
                             stop_loss: float, take_profit: float, settings: dict):
        """Мониторинг сигнала и генерация сообщения о статусе"""
        
        status_message = ""
        new_status = "active"
        
        # Проверка стоп-лосса
        if current_price <= stop_loss:
            if settings.get('notify_on_stop', True):
                status_message = f"🔴 **STOP LOSS**\n\n{symbol}\nВход: {entry_price}\nТекущая: {current_price}\nStop Loss: {stop_loss}\n\n❌ Сработал стоп-лосс"
            new_status = "stopped"
        
        # Проверка тейк-профита
        elif current_price >= take_profit:
            if settings.get('notify_on_tp', True):
                status_message = f"🟢 **TAKE PROFIT**\n\n{symbol}\nВход: {entry_price}\nТекущая: {current_price}\nTake Profit: {take_profit}\n\n✅ Тейк-профит взят!"
            new_status = "completed"
        
        # Проверка перевода в безубыток
        elif settings.get('move_to_breakeven', True):
            breakeven_percent = settings.get('breakeven_percent', 0.5) / 100
            breakeven_level = entry_price + (entry_price * breakeven_percent)
            
            if current_price >= breakeven_level and stop_loss < entry_price:
                status_message = f"🟡 **BREAK EVEN**\n\n{symbol}\nРекомендуем перевести стоп-лосс в безубыток!\n\nВход: {entry_price}\nТекущая: {current_price}\nТекущий SL: {stop_loss}"
        
        return status_message, new_status

groq_client = GroqClient()

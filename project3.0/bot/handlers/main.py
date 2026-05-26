from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from bot.models.database import db
from bot.utils.ai import groq_client
from bot.utils.market import market_data
from bot.config import MORNING_TEMPLATES_DIR, POSTS_TEMPLATES_DIR, IDEA_TEMPLATES_DIR
import os
import json

class Handlers:
    def __init__(self):
        self.handlers = {}
    
    def register_all(self, dp):
        """Регистрация всех обработчиков"""
        
        # Основные команды
        dp.add_handler(CommandHandler("start", self.start))
        dp.add_handler(CommandHandler("help", self.help_command))
        dp.add_handler(CommandHandler("add_channel", self.add_channel))
        dp.add_handler(CommandHandler("my_channels", self.my_channels))
        
        # Настройки
        dp.add_handler(CommandHandler("settings", self.settings_menu))
        dp.add_handler(CommandHandler("morning_settings", self.morning_settings))
        dp.add_handler(CommandHandler("chart_settings", self.chart_settings))
        dp.add_handler(CommandHandler("analysis_settings", self.analysis_settings))
        dp.add_handler(CommandHandler("design_settings", self.design_settings))
        dp.add_handler(CommandHandler("schedule_settings", self.schedule_settings))
        
        # Кнопки
        dp.add_handler(CallbackQueryHandler(self.callback_handler))
        
        # Добавление канала по ID/username
        dp.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_channel_input))
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /start"""
        user = update.effective_user
        await db.add_user(user.id, user.username)
        
        welcome_text = f"""👋 Привет, {user.first_name}!

Я бот для автоматического ведения Telegram каналов о трейдинге.

🎯 **Что я умею:**
• Автоматически публиковать утренние посты
• Анализировать рынок по SMC и давать сигналы
• Публиковать образовательный контент
• Мониторить сигналы и сообщать о стопах/тейках
• Полная настройка под твой стиль

📝 **Для начала:**
1. Добавь свой канал командой /add_channel
2. Настрой стиль постов в меню настроек
3. Наслаждайся автоматическим ведением!

Нажми /help для подробной справки.
"""
        
        keyboard = [
            [InlineKeyboardButton("➕ Добавить канал", callback_data="add_channel")],
            [InlineKeyboardButton("⚙️ Настройки", callback_data="settings_main")],
            [InlineKeyboardButton("❓ Помощь", callback_data="help")]
        ]
        
        await update.message.reply_text(
            welcome_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /help"""
        help_text = """📚 **Помощь по боту**

**Основные команды:**
/start - Запустить бота
/add_channel - Добавить канал (отправь @username или ID канала)
/my_channels - Показать мои каналы
/settings - Главное меню настроек

**Настройки контента:**
/morning_settings - Настройка утренних постов
/chart_settings - Настройка вида графиков
/analysis_settings - Настройка анализа и сигналов
/design_settings - Дизайн постов (bold, emoji, quotes)
/schedule_settings - Расписание публикаций

**Mini Apps:**
🌅 Morning Posts App - Выбор и настройка утренних постов
📊 Chart Settings App - Полная настройка графиков

**Как это работает:**
1. Бот анализирует рынок 24/7 используя SMC
2. Находит качественные сетапы (OB, FVG, свинги)
3. Публикует разборы с графиками в твоём стиле
4. Мониторит сигналы и сообщает о результатах

**Важно:**
• Бот использует бесплатные API (Groq, Binance)
• Каждый канал имеет индивидуальные настройки
• Контекст сохраняется для осмысленных постов
"""
        
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def add_channel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /add_channel"""
        await update.message.reply_text(
            "📢 **Добавление канала**\n\n"
            "Отправьте мне username канала (начинается с @) или ID канала.\n\n"
            "⚠️ **Важно:** Бот должен быть администратором в канале!\n\n"
            "Пример: @mytradingchannel",
            parse_mode='Markdown'
        )
        context.user_data['waiting_for_channel'] = True
    
    async def handle_channel_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка ввода канала"""
        if not context.user_data.get('waiting_for_channel'):
            return
        
        channel_input = update.message.text.strip()
        user_id = update.effective_user.id
        
        # Проверка формата
        if not (channel_input.startswith('@') or channel_input.lstrip('-').isdigit()):
            await update.message.reply_text(
                "❌ Неверный формат. Отправьте username (@channel) или ID канала."
            )
            return
        
        # Добавление в БД
        await db.add_channel(user_id, channel_input, channel_input if channel_input.startswith('@') else None)
        
        await update.message.reply_text(
            f"✅ Канал {channel_input} добавлен!\n\n"
            "Теперь настройте стиль постов в меню настроек."
        )
        
        context.user_data['waiting_for_channel'] = False
    
    async def my_channels(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /my_channels"""
        user_id = update.effective_user.id
        channels = await db.get_user_channels(user_id)
        
        if not channels:
            await update.message.reply_text("У вас пока нет добавленных каналов.")
            return
        
        text = "📢 **Ваши каналы:**\n\n"
        for ch in channels:
            text += f"• {ch['channel_username'] or ch['channel_id']}\n"
        
        await update.message.reply_text(text, parse_mode='Markdown')
    
    async def settings_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Главное меню настроек"""
        keyboard = [
            [InlineKeyboardButton("🌅 Утренние посты", callback_data="settings_morning")],
            [InlineKeyboardButton("📊 Настройка графиков", callback_data="settings_chart")],
            [InlineKeyboardButton("📈 Анализ и сигналы", callback_data="settings_analysis")],
            [InlineKeyboardButton("💡 Посты-разбавления", callback_data="settings_idea")],
            [InlineKeyboardButton("🎨 Дизайн постов", callback_data="settings_design")],
            [InlineKeyboardButton("⏰ Расписание", callback_data="settings_schedule")],
            [InlineKeyboardButton("🔔 Мониторинг сигналов", callback_data="settings_signals")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        
        await update.message.reply_text(
            "⚙️ **Меню настроек**\n\nВыберите раздел для настройки:",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def morning_settings(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Настройки утренних постов"""
        keyboard = [
            [InlineKeyboardButton("📱 Открыть Mini App", web_app=WebAppInfo(url="https://yourbot.com/morning"))],
            [InlineKeyboardButton("⏰ Время публикации", callback_data="morning_time")],
            [InlineKeyboardButton("🔙 Назад", callback_data="settings_main")]
        ]
        
        await update.message.reply_text(
            "🌅 **Настройка утренних постов**\n\n"
            "Здесь вы можете настроить:\n"
            "• Стиль утренних постов\n"
            "• Выбор шаблонов\n"
            "• Порядок публикации\n"
            "• Время отправки\n\n"
            "Используйте Mini App для удобной настройки!",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def chart_settings(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Настройки графиков"""
        keyboard = [
            [InlineKeyboardButton("📱 Открыть Mini App", web_app=WebAppInfo(url="https://yourbot.com/chart"))],
            [InlineKeyboardButton("🔙 Назад", callback_data="settings_main")]
        ]
        
        await update.message.reply_text(
            "📊 **Настройка графиков**\n\n"
            "В Mini App вы можете настроить:\n"
            "• Цвет свечей и фитилей\n"
            "• Цвет фона и сетки\n"
            "• Order Blocks и FVG цвета\n"
            "• Прозрачность элементов\n"
            "• Zoom и масштаб\n"
            "• Отображение текста\n\n"
            "График будет выглядеть как настоящий скриншот!",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def analysis_settings(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Настройки анализа"""
        keyboard = [
            [InlineKeyboardButton("SMC Анализ", callback_data="analysis_smc")],
            [InlineKeyboardButton("Order Blocks", callback_data="analysis_ob")],
            [InlineKeyboardButton("FVG Зоны", callback_data="analysis_fvg")],
            [InlineKeyboardButton("Свинги", callback_data="analysis_swings")],
            [InlineKeyboardButton("🔙 Назад", callback_data="settings_main")]
        ]
        
        await update.message.reply_text(
            "📈 **Настройка анализа и сигналов**\n\n"
            "Настройте параметры SMC анализа:\n"
            "• Включить/выключить элементы\n"
            "• Минимальная уверенность\n"
            "• Шаблоны постов\n\n"
            "Бот будет искать качественные сетапы!",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def design_settings(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Настройки дизайна постов"""
        keyboard = [
            [InlineKeyboardButton("Bold текст", callback_data="design_bold")],
            [InlineKeyboardButton("Цитаты", callback_data="design_quote")],
            [InlineKeyboardButton("Эмодзи", callback_data="design_emoji")],
            [InlineKeyboardButton("🔙 Назад", callback_data="settings_main")]
        ]
        
        await update.message.reply_text(
            "🎨 **Настройка дизайна постов**\n\n"
            "Настройте оформление:\n"
            "• Жирный текст (bold)\n"
            "• Цитаты (quotes)\n"
            "• Стиль эмодзи\n"
            "• Размер шрифта\n"
            "• Цвет текста",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def schedule_settings(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Настройки расписания"""
        keyboard = [
            [InlineKeyboardButton("Утренние посты", callback_data="schedule_morning")],
            [InlineKeyboardButton("Анализ", callback_data="schedule_analysis")],
            [InlineKeyboardButton("Идеи", callback_data="schedule_idea")],
            [InlineKeyboardButton("Кол-во постов", callback_data="schedule_count")],
            [InlineKeyboardButton("🔙 Назад", callback_data="settings_main")]
        ]
        
        await update.message.reply_text(
            "⏰ **Настройка расписания**\n\n"
            "Установите время для:\n"
            "• Утренних постов\n"
            "• Анализа рынка\n"
            "• Постов-разбавлений\n\n"
            "Также можно настроить количество постов в день.",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def callback_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик callback query"""
        query = update.callback_query
        await query.answer()
        
        data = query.data
        
        if data == "main_menu":
            keyboard = [
                [InlineKeyboardButton("➕ Добавить канал", callback_data="add_channel")],
                [InlineKeyboardButton("⚙️ Настройки", callback_data="settings_main")],
            ]
            await query.edit_message_text(
                "🏠 **Главное меню**",
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode='Markdown'
            )
        
        elif data == "settings_main":
            await self.settings_menu_back(query)
        
        elif data.startswith("settings_"):
            await self.show_settings_section(query, data)
        
        elif data.startswith("analysis_"):
            await self.toggle_analysis_option(query, data)
        
        elif data.startswith("design_"):
            await self.toggle_design_option(query, data)
        
        elif data.startswith("schedule_"):
            await self.show_schedule_settings(query, data)
        
        elif data.startswith("morning_"):
            await self.show_morning_options(query, data)
        
        elif data == "add_channel":
            await query.edit_message_text(
                "📢 **Добавление канала**\n\n"
                "Отправьте username канала (начинается с @) или ID.\n\n"
                "⚠️ Бот должен быть администратором!",
                parse_mode='Markdown'
            )
            context.user_data['waiting_for_channel'] = True
    
    async def settings_menu_back(self, query):
        """Возврат к меню настроек"""
        keyboard = [
            [InlineKeyboardButton("🌅 Утренние посты", callback_data="settings_morning")],
            [InlineKeyboardButton("📊 Настройка графиков", callback_data="settings_chart")],
            [InlineKeyboardButton("📈 Анализ и сигналы", callback_data="settings_analysis")],
            [InlineKeyboardButton("💡 Посты-разбавления", callback_data="settings_idea")],
            [InlineKeyboardButton("🎨 Дизайн постов", callback_data="settings_design")],
            [InlineKeyboardButton("⏰ Расписание", callback_data="settings_schedule")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        
        await query.edit_message_text(
            "⚙️ **Меню настроек**",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def show_settings_section(self, query, section: str):
        """Показ раздела настроек"""
        sections = {
            "settings_morning": ("🌅 Утренние посты", "Настройки утренних постов"),
            "settings_chart": ("📊 Графики", "Настройка внешнего вида графиков"),
            "settings_analysis": ("📈 Анализ", "Настройки SMC анализа"),
            "settings_idea": ("💡 Идеи", "Настройки постов-разбавлений"),
            "settings_design": ("🎨 Дизайн", "Оформление постов"),
            "settings_schedule": ("⏰ Расписание", "Время публикаций"),
            "settings_signals": ("🔔 Сигналы", "Мониторинг позиций")
        }
        
        title, description = sections.get(section, ("Настройки", ""))
        
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="settings_main")]]
        
        await query.edit_message_text(
            f"**{title}**\n\n{description}",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def toggle_analysis_option(self, query, option: str):
        """Переключение опций анализа"""
        options = {
            "analysis_smc": "SMC Анализ",
            "analysis_ob": "Order Blocks",
            "analysis_fvg": "FVG Зоны",
            "analysis_swings": "Свинги"
        }
        
        # Здесь будет логика сохранения в БД
        option_name = options.get(option, option)
        
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="settings_analysis")]]
        
        await query.edit_message_text(
            f"✅ {option_name} настроено!",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def toggle_design_option(self, query, option: str):
        """Переключение опций дизайна"""
        options = {
            "design_bold": "Bold текст",
            "design_quote": "Цитаты",
            "design_emoji": "Эмодзи"
        }
        
        option_name = options.get(option, option)
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="settings_design")]]
        
        await query.edit_message_text(
            f"✅ {option_name} настроено!",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def show_schedule_settings(self, query, setting: str):
        """Показ настроек расписания"""
        settings_map = {
            "schedule_morning": "Утренние посты",
            "schedule_analysis": "Анализ рынка",
            "schedule_idea": "Посты-идеи",
            "schedule_count": "Количество постов"
        }
        
        setting_name = settings_map.get(setting, setting)
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="settings_schedule")]]
        
        await query.edit_message_text(
            f"⏰ **{setting_name}**\n\n"
            f"Настройте время для '{setting_name}'",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    async def show_morning_options(self, query, option: str):
        """Показ опций утренних постов"""
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="settings_morning")]]
        
        await query.edit_message_text(
            "🌅 **Опции утренних постов**\n\n"
            "Выберите стиль:\n"
            "• Доброе утро\n"
            "• Разбор BTC за ночь\n"
            "• Мотивация\n"
            "• Образовательный\n\n"
            "Или используйте Mini App для полной настройки.",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )

handlers = Handlers()

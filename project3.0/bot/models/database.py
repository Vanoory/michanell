import aiosqlite
import os
from datetime import datetime
from bot.config import DATABASE_PATH

class Database:
    def __init__(self, db_path=DATABASE_PATH):
        self.db_path = db_path
        self._connection = None
    
    async def connect(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._connection = await aiosqlite.connect(self.db_path)
        self._connection.row_factory = aiosqlite.Row
        await self._create_tables()
    
    async def close(self):
        if self._connection:
            await self._connection.close()
    
    async def _create_tables(self):
        cursor = self._connection.cursor()
        
        # Таблица пользователей
        await cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица каналов
        await cursor.execute('''
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                channel_id TEXT UNIQUE,
                channel_username TEXT,
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')
        
        # Настройки утренних постов
        await cursor.execute('''
            CREATE TABLE IF NOT EXISTS morning_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT,
                enabled BOOLEAN DEFAULT 1,
                post_time TEXT DEFAULT '08:00',
                style_type TEXT DEFAULT 'mixed',
                selected_templates TEXT DEFAULT '[]',
                template_order TEXT DEFAULT '[]',
                custom_greeting TEXT,
                FOREIGN KEY (channel_id) REFERENCES channels(channel_id)
            )
        ''')
        
        # Настройки графиков
        await cursor.execute('''
            CREATE TABLE IF NOT EXISTS chart_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT UNIQUE,
                candle_color TEXT DEFAULT '#00FF00',
                candle_wick_color TEXT DEFAULT '#FFFFFF',
                candle_border_color TEXT DEFAULT '#000000',
                background_color TEXT DEFAULT '#1A1A2E',
                order_block_color TEXT DEFAULT '#FFD700',
                fvg_color TEXT DEFAULT '#00BFFF',
                swing_color TEXT DEFAULT '#FF6B6B',
                text_element_enabled BOOLEAN DEFAULT 1,
                zoom_level REAL DEFAULT 1.0,
                transparency_order_block REAL DEFAULT 0.5,
                transparency_fvg REAL DEFAULT 0.3,
                line_color TEXT DEFAULT '#FFFFFF',
                grid_enabled BOOLEAN DEFAULT 1,
                volume_enabled BOOLEAN DEFAULT 1,
                FOREIGN KEY (channel_id) REFERENCES channels(channel_id)
            )
        ''')
        
        # Настройки постов с разборами
        await cursor.execute('''
            CREATE TABLE IF NOT EXISTS analysis_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT,
                enabled BOOLEAN DEFAULT 1,
                post_time TEXT DEFAULT '12:00',
                selected_templates TEXT DEFAULT '[]',
                smc_enabled BOOLEAN DEFAULT 1,
                show_ob BOOLEAN DEFAULT 1,
                show_fvg BOOLEAN DEFAULT 1,
                show_swings BOOLEAN DEFAULT 1,
                show_highs_lows BOOLEAN DEFAULT 1,
                min_confidence REAL DEFAULT 0.7,
                FOREIGN KEY (channel_id) REFERENCES channels(channel_id)
            )
        ''')
        
        # Настройки постов-разбавлений
        await cursor.execute('''
            CREATE TABLE IF NOT EXISTS idea_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT,
                enabled BOOLEAN DEFAULT 1,
                post_time TEXT DEFAULT '18:00',
                selected_templates TEXT DEFAULT '[]',
                frequency INTEGER DEFAULT 1,
                FOREIGN KEY (channel_id) REFERENCES channels(channel_id)
            )
        ''')
        
        # Настройки дизайна постов
        await cursor.execute('''
            CREATE TABLE IF NOT EXISTS post_design_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT UNIQUE,
                bold_enabled BOOLEAN DEFAULT 1,
                quote_enabled BOOLEAN DEFAULT 1,
                emoji_enabled BOOLEAN DEFAULT 1,
                emoji_style TEXT DEFAULT 'default',
                font_size INTEGER DEFAULT 14,
                text_color TEXT DEFAULT '#FFFFFF',
                FOREIGN KEY (channel_id) REFERENCES channels(channel_id)
            )
        ''')
        
        # История постов для контекста
        await cursor.execute('''
            CREATE TABLE IF NOT EXISTS post_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT,
                post_type TEXT,
                content TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                message_id INTEGER,
                FOREIGN KEY (channel_id) REFERENCES channels(channel_id)
            )
        ''')
        
        # Активные сигналы для мониторинга
        await cursor.execute('''
            CREATE TABLE IF NOT EXISTS active_signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT,
                symbol TEXT,
                entry_price REAL,
                stop_loss REAL,
                take_profit REAL,
                status TEXT DEFAULT 'active',
                message_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                monitored BOOLEAN DEFAULT 1,
                FOREIGN KEY (channel_id) REFERENCES channels(channel_id)
            )
        ''')
        
        # Настройки мониторинга сигналов
        await cursor.execute('''
            CREATE TABLE IF NOT EXISTS signal_monitor_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT UNIQUE,
                auto_stop_loss BOOLEAN DEFAULT 1,
                auto_take_profit BOOLEAN DEFAULT 1,
                move_to_breakeven BOOLEAN DEFAULT 1,
                breakeven_percent REAL DEFAULT 0.5,
                notify_on_stop BOOLEAN DEFAULT 1,
                notify_on_tp BOOLEAN DEFAULT 1,
                FOREIGN KEY (channel_id) REFERENCES channels(channel_id)
            )
        ''')
        
        # Настройки времени постов
        await cursor.execute('''
            CREATE TABLE IF NOT EXISTS schedule_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT UNIQUE,
                morning_time TEXT DEFAULT '08:00',
                analysis_time TEXT DEFAULT '12:00',
                idea_time TEXT DEFAULT '18:00',
                posts_per_day INTEGER DEFAULT 3,
                timezone TEXT DEFAULT 'UTC',
                FOREIGN KEY (channel_id) REFERENCES channels(channel_id)
            )
        ''')
        
        await self._connection.commit()
        await cursor.close()
    
    # Пользователи
    async def add_user(self, user_id: int, username: str = None):
        cursor = self._connection.cursor()
        await cursor.execute(
            "INSERT OR IGNORE INTO users (user_id, username) VALUES (?, ?)",
            (user_id, username)
        )
        await self._connection.commit()
        await cursor.close()
    
    # Каналы
    async def add_channel(self, user_id: int, channel_id: str, channel_username: str = None):
        cursor = self._connection.cursor()
        await cursor.execute(
            "INSERT OR IGNORE INTO channels (user_id, channel_id, channel_username) VALUES (?, ?, ?)",
            (user_id, channel_id, channel_username)
        )
        await self._connection.commit()
        await cursor.close()
    
    async def get_user_channels(self, user_id: int):
        cursor = self._connection.cursor()
        await cursor.execute(
            "SELECT * FROM channels WHERE user_id = ? AND is_active = 1",
            (user_id,)
        )
        channels = await cursor.fetchall()
        await cursor.close()
        return channels
    
    async def get_all_active_channels(self):
        cursor = self._connection.cursor()
        await cursor.execute("SELECT * FROM channels WHERE is_active = 1")
        channels = await cursor.fetchall()
        await cursor.close()
        return channels
    
    # Настройки утренних постов
    async def save_morning_settings(self, channel_id: str, settings: dict):
        cursor = self._connection.cursor()
        await cursor.execute('''
            INSERT OR REPLACE INTO morning_settings 
            (channel_id, enabled, post_time, style_type, selected_templates, template_order, custom_greeting)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            channel_id,
            settings.get('enabled', True),
            settings.get('post_time', '08:00'),
            settings.get('style_type', 'mixed'),
            settings.get('selected_templates', '[]'),
            settings.get('template_order', '[]'),
            settings.get('custom_greeting', None)
        ))
        await self._connection.commit()
        await cursor.close()
    
    async def get_morning_settings(self, channel_id: str):
        cursor = self._connection.cursor()
        await cursor.execute(
            "SELECT * FROM morning_settings WHERE channel_id = ?",
            (channel_id,)
        )
        row = await cursor.fetchone()
        await cursor.close()
        return dict(row) if row else None
    
    # Настройки графиков
    async def save_chart_settings(self, channel_id: str, settings: dict):
        cursor = self._connection.cursor()
        await cursor.execute('''
            INSERT OR REPLACE INTO chart_settings 
            (channel_id, candle_color, candle_wick_color, candle_border_color,
             background_color, order_block_color, fvg_color, swing_color,
             text_element_enabled, zoom_level, transparency_order_block,
             transparency_fvg, line_color, grid_enabled, volume_enabled)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            channel_id,
            settings.get('candle_color', '#00FF00'),
            settings.get('candle_wick_color', '#FFFFFF'),
            settings.get('candle_border_color', '#000000'),
            settings.get('background_color', '#1A1A2E'),
            settings.get('order_block_color', '#FFD700'),
            settings.get('fvg_color', '#00BFFF'),
            settings.get('swing_color', '#FF6B6B'),
            settings.get('text_element_enabled', True),
            settings.get('zoom_level', 1.0),
            settings.get('transparency_order_block', 0.5),
            settings.get('transparency_fvg', 0.3),
            settings.get('line_color', '#FFFFFF'),
            settings.get('grid_enabled', True),
            settings.get('volume_enabled', True)
        ))
        await self._connection.commit()
        await cursor.close()
    
    async def get_chart_settings(self, channel_id: str):
        cursor = self._connection.cursor()
        await cursor.execute(
            "SELECT * FROM chart_settings WHERE channel_id = ?",
            (channel_id,)
        )
        row = await cursor.fetchone()
        await cursor.close()
        return dict(row) if row else None
    
    # Настройки анализа
    async def save_analysis_settings(self, channel_id: str, settings: dict):
        cursor = self._connection.cursor()
        await cursor.execute('''
            INSERT OR REPLACE INTO analysis_settings 
            (channel_id, enabled, post_time, selected_templates, smc_enabled,
             show_ob, show_fvg, show_swings, show_highs_lows, min_confidence)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            channel_id,
            settings.get('enabled', True),
            settings.get('post_time', '12:00'),
            settings.get('selected_templates', '[]'),
            settings.get('smc_enabled', True),
            settings.get('show_ob', True),
            settings.get('show_fvg', True),
            settings.get('show_swings', True),
            settings.get('show_highs_lows', True),
            settings.get('min_confidence', 0.7)
        ))
        await self._connection.commit()
        await cursor.close()
    
    async def get_analysis_settings(self, channel_id: str):
        cursor = self._connection.cursor()
        await cursor.execute(
            "SELECT * FROM analysis_settings WHERE channel_id = ?",
            (channel_id,)
        )
        row = await cursor.fetchone()
        await cursor.close()
        return dict(row) if row else None
    
    # Настройки идей
    async def save_idea_settings(self, channel_id: str, settings: dict):
        cursor = self._connection.cursor()
        await cursor.execute('''
            INSERT OR REPLACE INTO idea_settings 
            (channel_id, enabled, post_time, selected_templates, frequency)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            channel_id,
            settings.get('enabled', True),
            settings.get('post_time', '18:00'),
            settings.get('selected_templates', '[]'),
            settings.get('frequency', 1)
        ))
        await self._connection.commit()
        await cursor.close()
    
    async def get_idea_settings(self, channel_id: str):
        cursor = self._connection.cursor()
        await cursor.execute(
            "SELECT * FROM idea_settings WHERE channel_id = ?",
            (channel_id,)
        )
        row = await cursor.fetchone()
        await cursor.close()
        return dict(row) if row else None
    
    # Дизайн постов
    async def save_post_design_settings(self, channel_id: str, settings: dict):
        cursor = self._connection.cursor()
        await cursor.execute('''
            INSERT OR REPLACE INTO post_design_settings 
            (channel_id, bold_enabled, quote_enabled, emoji_enabled, emoji_style, font_size, text_color)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            channel_id,
            settings.get('bold_enabled', True),
            settings.get('quote_enabled', True),
            settings.get('emoji_enabled', True),
            settings.get('emoji_style', 'default'),
            settings.get('font_size', 14),
            settings.get('text_color', '#FFFFFF')
        ))
        await self._connection.commit()
        await cursor.close()
    
    async def get_post_design_settings(self, channel_id: str):
        cursor = self._connection.cursor()
        await cursor.execute(
            "SELECT * FROM post_design_settings WHERE channel_id = ?",
            (channel_id,)
        )
        row = await cursor.fetchone()
        await cursor.close()
        return dict(row) if row else None
    
    # История постов
    async def add_post_to_history(self, channel_id: str, post_type: str, content: str, message_id: int = None):
        cursor = self._connection.cursor()
        await cursor.execute(
            "INSERT INTO post_history (channel_id, post_type, content, message_id) VALUES (?, ?, ?, ?)",
            (channel_id, post_type, content, message_id)
        )
        await self._connection.commit()
        await cursor.close()
    
    async def get_recent_posts(self, channel_id: str, limit: int = 10):
        cursor = self._connection.cursor()
        await cursor.execute(
            "SELECT * FROM post_history WHERE channel_id = ? ORDER BY timestamp DESC LIMIT ?",
            (channel_id, limit)
        )
        posts = await cursor.fetchall()
        await cursor.close()
        return [dict(p) for p in posts]
    
    # Активные сигналы
    async def add_active_signal(self, channel_id: str, symbol: str, entry_price: float, 
                                 stop_loss: float, take_profit: float, message_id: int = None):
        cursor = self._connection.cursor()
        await cursor.execute('''
            INSERT INTO active_signals 
            (channel_id, symbol, entry_price, stop_loss, take_profit, message_id)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (channel_id, symbol, entry_price, stop_loss, take_profit, message_id))
        await self._connection.commit()
        await cursor.close()
    
    async def get_active_signals(self, channel_id: str = None):
        cursor = self._connection.cursor()
        if channel_id:
            await cursor.execute(
                "SELECT * FROM active_signals WHERE channel_id = ? AND monitored = 1",
                (channel_id,)
            )
        else:
            await cursor.execute("SELECT * FROM active_signals WHERE monitored = 1")
        signals = await cursor.fetchall()
        await cursor.close()
        return [dict(s) for s in signals]
    
    async def update_signal_status(self, signal_id: int, status: str):
        cursor = self._connection.cursor()
        await cursor.execute(
            "UPDATE active_signals SET status = ? WHERE id = ?",
            (status, signal_id)
        )
        await self._connection.commit()
        await cursor.close()
    
    # Настройки мониторинга сигналов
    async def save_signal_monitor_settings(self, channel_id: str, settings: dict):
        cursor = self._connection.cursor()
        await cursor.execute('''
            INSERT OR REPLACE INTO signal_monitor_settings 
            (channel_id, auto_stop_loss, auto_take_profit, move_to_breakeven, 
             breakeven_percent, notify_on_stop, notify_on_tp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            channel_id,
            settings.get('auto_stop_loss', True),
            settings.get('auto_take_profit', True),
            settings.get('move_to_breakeven', True),
            settings.get('breakeven_percent', 0.5),
            settings.get('notify_on_stop', True),
            settings.get('notify_on_tp', True)
        ))
        await self._connection.commit()
        await cursor.close()
    
    async def get_signal_monitor_settings(self, channel_id: str):
        cursor = self._connection.cursor()
        await cursor.execute(
            "SELECT * FROM signal_monitor_settings WHERE channel_id = ?",
            (channel_id,)
        )
        row = await cursor.fetchone()
        await cursor.close()
        return dict(row) if row else None
    
    # Настройки расписания
    async def save_schedule_settings(self, channel_id: str, settings: dict):
        cursor = self._connection.cursor()
        await cursor.execute('''
            INSERT OR REPLACE INTO schedule_settings 
            (channel_id, morning_time, analysis_time, idea_time, posts_per_day, timezone)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            channel_id,
            settings.get('morning_time', '08:00'),
            settings.get('analysis_time', '12:00'),
            settings.get('idea_time', '18:00'),
            settings.get('posts_per_day', 3),
            settings.get('timezone', 'UTC')
        ))
        await self._connection.commit()
        await cursor.close()
    
    async def get_schedule_settings(self, channel_id: str):
        cursor = self._connection.cursor()
        await cursor.execute(
            "SELECT * FROM schedule_settings WHERE channel_id = ?",
            (channel_id,)
        )
        row = await cursor.fetchone()
        await cursor.close()
        return dict(row) if row else None

db = Database()

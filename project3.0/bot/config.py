import os

# Telegram Bot Token
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Groq API Key для AI
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# База данных
DATABASE_PATH = os.getenv("DATABASE_PATH", "bot/data/bot.db")

# Папки с шаблонами
MORNING_TEMPLATES_DIR = os.getenv("MORNING_TEMPLATES_DIR", "../morning")
POSTS_TEMPLATES_DIR = os.getenv("POSTS_TEMPLATES_DIR", "../posts")
IDEA_TEMPLATES_DIR = os.getenv("IDEA_TEMPLATES_DIR", "../idea")
GRAFIK_TEMPLATES_DIR = os.getenv("GRAFIK_TEMPLATES_DIR", "../grafik")

# Настройки по умолчанию
DEFAULT_POST_TIME_MORNING = "08:00"
DEFAULT_POST_TIME_ANALYSIS = "12:00"
DEFAULT_POST_TIME_IDEA = "18:00"

# Модели Groq
GROQ_MODEL = "llama-3.3-70b-versatile"

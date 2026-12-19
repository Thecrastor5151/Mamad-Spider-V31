import os
from dotenv import load_dotenv
load_dotenv()

def integer(name, default, low=1, high=1000000):
    return max(low, min(high, int(os.getenv(name, str(default)))))

TOKEN = os.getenv('BOT_TOKEN') or os.getenv('TELEGRAM_TOKEN', '')
GEMINI_KEY = os.getenv('GEMINI_API_KEY', '')
GROQ_KEY = os.getenv('GROQ_API_KEY', '')
GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')
GROQ_MODEL = os.getenv('GROQ_MODEL', 'openai/gpt-oss-20b')
IMAGE_MODEL = os.getenv('IMAGE_MODEL', '')
REMOVE_BG_KEY = os.getenv('REMOVE_BG_API_KEY', '')
DEFAULT_PROVIDER = os.getenv('AI_PROVIDER', 'groq').lower()
if DEFAULT_PROVIDER not in ('auto', 'gemini', 'groq'): DEFAULT_PROVIDER = 'groq'
DATABASE_URL = os.getenv('DATABASE_URL', '')
SQLITE_PATH = os.getenv('SQLITE_PATH', 'database/mamad_v3.sqlite3')
PUBLIC_URL = (os.getenv('PUBLIC_URL') or os.getenv('RENDER_EXTERNAL_URL') or '').rstrip('/')
WEBHOOK_SECRET = os.getenv('WEBHOOK_SECRET', '')
ADMIN_IDS = {int(x.strip()) for x in os.getenv('ADMIN_IDS', '').split(',') if x.strip()}
MAX_HISTORY = integer('MAX_HISTORY', 24, 2, 100)
DAILY_LIMIT = integer('DAILY_LIMIT', 50)
WORKERS = integer('WORKERS', 4, 1, 16)
MAX_MEDIA = integer('MAX_MEDIA_MB', 15, 1, 19) * 1024 * 1024

AI_CONNECT_TIMEOUT = integer('AI_CONNECT_TIMEOUT', 5, 1, 30)
AI_READ_TIMEOUT = integer('AI_READ_TIMEOUT', 20, 5, 120)
MEDIA_AI_TIMEOUT = integer('MEDIA_AI_TIMEOUT', 75, 10, 180)
GROQ_MAX_TOKENS = integer('GROQ_MAX_TOKENS', 1536, 256, 8192)
GROQ_DEEP_TOKENS = integer('GROQ_DEEP_TOKENS', 4096, 512, 16384)
AI_HISTORY_CHARS = integer('AI_HISTORY_CHARS', 16000, 2000, 60000)

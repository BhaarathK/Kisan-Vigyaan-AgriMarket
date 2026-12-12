"""Backend configuration for Kisan Vigyaan + AgriMarket."""

import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
UPLOAD_DIR = PROJECT_ROOT / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

for env_file in (".env.local", ".env", ".env.example"):
    env_path = PROJECT_ROOT / env_file
    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=False)

HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(PROJECT_ROOT / 'kisan_market.db').as_posix()}")

AUTH_SECRET_KEY = os.getenv("AUTH_SECRET_KEY", "dev-kisan-agrimarket-secret-key-change-me")
TOKEN_TTL_SECONDS = int(os.getenv("TOKEN_TTL_SECONDS", str(60 * 60 * 24 * 7)))

GROQ_API_KEY = (os.getenv("GROQ_API_KEY") or "").strip()
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
GROQ_WHISPER_MODEL = os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3-turbo")
GROQ_CHAT_MODEL = os.getenv("GROQ_CHAT_MODEL", "qwen/qwen3-32b")

DATA_GOV_IN_API_KEY = (os.getenv("DATA_GOV_IN_API_KEY") or "").strip()
AGMARKNET_RESOURCE_ID = (os.getenv("AGMARKNET_RESOURCE_ID") or "9ef84268-d588-465a-a308-a864a43d0070").strip()
ENAM_API_URL = (os.getenv("ENAM_API_URL") or "").strip()
ENAM_API_KEY = (os.getenv("ENAM_API_KEY") or "").strip()

MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "5"))
MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024

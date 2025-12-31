import os
from dotenv import load_dotenv

from pathlib import Path

# Load .env from the same directory as this file
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# Minimal-cost, strong reasoning model

OPENROUTER_MODEL = "openai/gpt-4o-mini"


OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

MAX_CHARS_PER_CHUNK = 3000


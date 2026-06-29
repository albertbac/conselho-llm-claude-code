"""Configuracao do Conselho LLM."""

import os
from dotenv import load_dotenv

load_dotenv()

# OpenRouter API key
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# Membros do conselho: lista de identificadores de modelos no OpenRouter.
COUNCIL_MODELS = [
    "openai/gpt-5.1",
    "google/gemini-3-pro-preview",
    "anthropic/claude-sonnet-4.5",
    "x-ai/grok-4",
]

# Modelo presidente: sintetiza a resposta final.
CHAIRMAN_MODEL = "google/gemini-3-pro-preview"

# Endpoint da OpenRouter API.
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

# Diretorio local de armazenamento das conversas.
DATA_DIR = "data/conversations"

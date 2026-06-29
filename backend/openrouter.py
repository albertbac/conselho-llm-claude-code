"""Cliente da OpenRouter API para chamadas aos LLMs."""

import httpx
from typing import List, Dict, Any, Optional
from .config import OPENROUTER_API_KEY, OPENROUTER_API_URL


async def query_model(
    model: str,
    messages: List[Dict[str, str]],
    timeout: float = 120.0
) -> Optional[Dict[str, Any]]:
    """
    Consulta um unico modelo via OpenRouter API.

    Args:
        model: identificador do modelo no OpenRouter, por exemplo "openai/gpt-4o".
        messages: lista de mensagens com 'role' e 'content'.
        timeout: timeout da requisicao em segundos.

    Returns:
        Dicionario com 'content' e, opcionalmente, 'reasoning_details'; retorna None se falhar.
    """
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": model,
        "messages": messages,
    }

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                OPENROUTER_API_URL,
                headers=headers,
                json=payload
            )
            response.raise_for_status()

            data = response.json()
            message = data['choices'][0]['message']

            return {
                'content': message.get('content'),
                'reasoning_details': message.get('reasoning_details')
            }

    except Exception as e:
        print(f"Erro ao consultar o modelo {model}: {e}")
        return None


async def query_models_parallel(
    models: List[str],
    messages: List[Dict[str, str]]
) -> Dict[str, Optional[Dict[str, Any]]]:
    """
    Consulta multiplos modelos em paralelo.

    Args:
        models: lista de identificadores de modelos no OpenRouter.
        messages: lista de mensagens enviada para cada modelo.

    Returns:
        Dicionario que mapeia identificador do modelo para resposta ou None.
    """
    import asyncio

    # Cria uma task para cada modelo.
    tasks = [query_model(model, messages) for model in models]

    # Aguarda todas terminarem.
    responses = await asyncio.gather(*tasks)

    # Mapeia modelos para suas respostas.
    return {model: response for model, response in zip(models, responses)}

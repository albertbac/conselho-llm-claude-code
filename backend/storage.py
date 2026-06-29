"""Storage de conversas baseado em JSON."""

import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
from .config import DATA_DIR


def ensure_data_dir():
    """Garante que o diretorio de dados exista."""
    Path(DATA_DIR).mkdir(parents=True, exist_ok=True)


def get_conversation_path(conversation_id: str) -> str:
    """Retorna o caminho do arquivo de uma conversa."""
    return os.path.join(DATA_DIR, f"{conversation_id}.json")


def create_conversation(conversation_id: str) -> Dict[str, Any]:
    """
    Cria uma nova conversa.

    Args:
        conversation_id: identificador unico da conversa.

    Returns:
        Dicionario da nova conversa.
    """
    ensure_data_dir()

    conversation = {
        "id": conversation_id,
        "created_at": datetime.utcnow().isoformat(),
        "title": "Nova conversa",
        "messages": []
    }

    # Salva em arquivo.
    path = get_conversation_path(conversation_id)
    with open(path, 'w') as f:
        json.dump(conversation, f, indent=2)

    return conversation


def get_conversation(conversation_id: str) -> Optional[Dict[str, Any]]:
    """
    Carrega uma conversa do storage.

    Args:
        conversation_id: identificador unico da conversa.

    Returns:
        Dicionario da conversa ou None se nao existir.
    """
    path = get_conversation_path(conversation_id)

    if not os.path.exists(path):
        return None

    with open(path, 'r') as f:
        return json.load(f)


def save_conversation(conversation: Dict[str, Any]):
    """
    Salva uma conversa no storage.

    Args:
        conversation: dicionario da conversa que sera salvo.
    """
    ensure_data_dir()

    path = get_conversation_path(conversation['id'])
    with open(path, 'w') as f:
        json.dump(conversation, f, indent=2)


def list_conversations() -> List[Dict[str, Any]]:
    """
    Lista todas as conversas, apenas com metadados.

    Returns:
        Lista de dicionarios de metadados.
    """
    ensure_data_dir()

    conversations = []
    for filename in os.listdir(DATA_DIR):
        if filename.endswith('.json'):
            path = os.path.join(DATA_DIR, filename)
            with open(path, 'r') as f:
                data = json.load(f)
                # Retorna apenas metadados.
                conversations.append({
                    "id": data["id"],
                    "created_at": data["created_at"],
                    "title": data.get("title", "Nova conversa"),
                    "message_count": len(data["messages"])
                })

    # Ordena por data de criacao, mais recentes primeiro.
    conversations.sort(key=lambda x: x["created_at"], reverse=True)

    return conversations


def add_user_message(conversation_id: str, content: str):
    """
    Adiciona uma mensagem do usuario a uma conversa.

    Args:
        conversation_id: identificador da conversa.
        content: conteudo da mensagem do usuario.
    """
    conversation = get_conversation(conversation_id)
    if conversation is None:
        raise ValueError(f"Conversa {conversation_id} nao encontrada")

    conversation["messages"].append({
        "role": "user",
        "content": content
    })

    save_conversation(conversation)


def add_assistant_message(
    conversation_id: str,
    stage1: List[Dict[str, Any]],
    stage2: List[Dict[str, Any]],
    stage3: Dict[str, Any]
):
    """
    Adiciona uma mensagem do assistente com os tres stages.

    Args:
        conversation_id: identificador da conversa.
        stage1: lista de respostas individuais dos modelos.
        stage2: lista de rankings dos modelos.
        stage3: resposta final sintetizada.
    """
    conversation = get_conversation(conversation_id)
    if conversation is None:
        raise ValueError(f"Conversa {conversation_id} nao encontrada")

    conversation["messages"].append({
        "role": "assistant",
        "stage1": stage1,
        "stage2": stage2,
        "stage3": stage3
    })

    save_conversation(conversation)


def update_conversation_title(conversation_id: str, title: str):
    """
    Atualiza o titulo de uma conversa.

    Args:
        conversation_id: identificador da conversa.
        title: novo titulo da conversa.
    """
    conversation = get_conversation(conversation_id)
    if conversation is None:
        raise ValueError(f"Conversa {conversation_id} nao encontrada")

    conversation["title"] = title
    save_conversation(conversation)

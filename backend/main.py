"""Backend FastAPI do Conselho LLM."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Any
import uuid
import json
import asyncio

from . import storage
from .council import run_full_council, generate_conversation_title, stage1_collect_responses, stage2_collect_rankings, stage3_synthesize_final, calculate_aggregate_rankings

app = FastAPI(title="Conselho LLM API")

# Habilita CORS para desenvolvimento local.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CreateConversationRequest(BaseModel):
    """Requisicao para criar uma nova conversa."""
    pass


class SendMessageRequest(BaseModel):
    """Requisicao para enviar uma mensagem em uma conversa."""
    content: str


class ConversationMetadata(BaseModel):
    """Metadados de conversa para a lista lateral."""
    id: str
    created_at: str
    title: str
    message_count: int


class Conversation(BaseModel):
    """Conversa completa com todas as mensagens."""
    id: str
    created_at: str
    title: str
    messages: List[Dict[str, Any]]


@app.get("/")
async def root():
    """Endpoint de health check."""
    return {"status": "ok", "service": "Conselho LLM API"}


@app.get("/api/conversations", response_model=List[ConversationMetadata])
async def list_conversations():
    """Lista todas as conversas, apenas com metadados."""
    return storage.list_conversations()


@app.post("/api/conversations", response_model=Conversation)
async def create_conversation(request: CreateConversationRequest):
    """Cria uma nova conversa."""
    conversation_id = str(uuid.uuid4())
    conversation = storage.create_conversation(conversation_id)
    return conversation


@app.get("/api/conversations/{conversation_id}", response_model=Conversation)
async def get_conversation(conversation_id: str):
    """Busca uma conversa especifica com todas as mensagens."""
    conversation = storage.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversa nao encontrada")
    return conversation


@app.post("/api/conversations/{conversation_id}/message")
async def send_message(conversation_id: str, request: SendMessageRequest):
    """
    Envia uma mensagem e executa o processo do conselho em tres stages.
    Retorna a resposta completa com todas as etapas.
    """
    # Verifica se a conversa existe.
    conversation = storage.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversa nao encontrada")

    # Verifica se esta e a primeira mensagem.
    is_first_message = len(conversation["messages"]) == 0

    # Adiciona a mensagem do usuario.
    storage.add_user_message(conversation_id, request.content)

    # Se for a primeira mensagem, gera um titulo curto.
    if is_first_message:
        title = await generate_conversation_title(request.content)
        storage.update_conversation_title(conversation_id, title)

    # Executa o processo do conselho em tres stages.
    stage1_results, stage2_results, stage3_result, metadata = await run_full_council(
        request.content
    )

    # Adiciona a mensagem do assistente com todos os stages.
    storage.add_assistant_message(
        conversation_id,
        stage1_results,
        stage2_results,
        stage3_result
    )

    # Retorna a resposta completa com metadados.
    return {
        "stage1": stage1_results,
        "stage2": stage2_results,
        "stage3": stage3_result,
        "metadata": metadata
    }


@app.post("/api/conversations/{conversation_id}/message/stream")
async def send_message_stream(conversation_id: str, request: SendMessageRequest):
    """
    Envia uma mensagem e faz streaming do processo em tres stages.
    Retorna Server-Sent Events conforme cada stage termina.
    """
    # Verifica se a conversa existe.
    conversation = storage.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversa nao encontrada")

    # Verifica se esta e a primeira mensagem.
    is_first_message = len(conversation["messages"]) == 0

    async def event_generator():
        try:
            # Adiciona a mensagem do usuario.
            storage.add_user_message(conversation_id, request.content)

            # Inicia geracao de titulo em paralelo sem bloquear o fluxo.
            title_task = None
            if is_first_message:
                title_task = asyncio.create_task(generate_conversation_title(request.content))

            # Stage 1: coleta respostas individuais.
            yield f"data: {json.dumps({'type': 'stage1_start'})}\n\n"
            stage1_results = await stage1_collect_responses(request.content)
            yield f"data: {json.dumps({'type': 'stage1_complete', 'data': stage1_results})}\n\n"

            # Stage 2: coleta rankings por pares.
            yield f"data: {json.dumps({'type': 'stage2_start'})}\n\n"
            stage2_results, label_to_model = await stage2_collect_rankings(request.content, stage1_results)
            aggregate_rankings = calculate_aggregate_rankings(stage2_results, label_to_model)
            yield f"data: {json.dumps({'type': 'stage2_complete', 'data': stage2_results, 'metadata': {'label_to_model': label_to_model, 'aggregate_rankings': aggregate_rankings}})}\n\n"

            # Stage 3: sintetiza a resposta final.
            yield f"data: {json.dumps({'type': 'stage3_start'})}\n\n"
            stage3_result = await stage3_synthesize_final(request.content, stage1_results, stage2_results)
            yield f"data: {json.dumps({'type': 'stage3_complete', 'data': stage3_result})}\n\n"

            # Aguarda o titulo se a tarefa tiver sido iniciada.
            if title_task:
                title = await title_task
                storage.update_conversation_title(conversation_id, title)
                yield f"data: {json.dumps({'type': 'title_complete', 'data': {'title': title}})}\n\n"

            # Salva a mensagem completa do assistente.
            storage.add_assistant_message(
                conversation_id,
                stage1_results,
                stage2_results,
                stage3_result
            )

            # Envia evento de conclusao.
            yield f"data: {json.dumps({'type': 'complete'})}\n\n"

        except Exception as e:
            # Envia evento de erro.
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)

#!/bin/bash

# Conselho LLM - script de inicializacao

echo "Iniciando Conselho LLM - Claude Code..."
echo ""

# Inicia o backend.
echo "Iniciando backend em http://localhost:8001..."
uv run python -m backend.main &
BACKEND_PID=$!

# Aguarda o backend iniciar.
sleep 2

# Inicia o frontend.
echo "Iniciando frontend em http://localhost:5173..."
cd frontend
npm run dev &
FRONTEND_PID=$!

echo ""
echo "✓ Conselho LLM - Claude Code esta rodando."
echo "  Backend:  http://localhost:8001"
echo "  Frontend: http://localhost:5173"
echo ""
echo "Pressione Ctrl+C para parar os dois servidores."

# Aguarda Ctrl+C.
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" SIGINT SIGTERM
wait

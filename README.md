# Conselho LLM - Claude Code

![Conselho LLM](header.jpg)

Conselho LLM - Claude Code é um app local para colocar vários modelos de linguagem trabalhando sobre a mesma pergunta. Ele coleta respostas independentes, organiza uma revisão cruzada entre os modelos e gera uma resposta final sintetizada por um modelo presidente.

A utilidade prática é comparar qualidade, reduzir dependência de um único modelo e enxergar como respostas diferentes se sustentam quando avaliadas por outros LLMs. A interface se parece com uma conversa comum, mas o fluxo interno usa o OpenRouter para coordenar o conselho, registrar as etapas e apresentar a conclusão final.

Quando você envia uma pergunta, o fluxo executa três etapas:

1. **Stage 1: primeiras opiniões.** A pergunta do usuário é enviada individualmente para todos os LLMs configurados. As respostas são coletadas e exibidas em abas, para que você possa inspecionar cada resposta separadamente.
2. **Stage 2: revisão.** Cada LLM recebe as respostas dos outros modelos. Internamente, as identidades dos modelos são anonimizadas para reduzir favoritismo. O modelo avaliador classifica as respostas por precisão e profundidade.
3. **Stage 3: resposta final.** O modelo definido como presidente recebe todas as respostas e avaliações e sintetiza uma resposta única, apresentada ao usuário.

## Alerta Sobre Vibe Coding

O projeto original foi quase totalmente criado por vibe coding como um experimento rápido de sábado, com o objetivo de explorar e comparar vários LLMs lado a lado durante o processo de [ler livros junto com LLMs](https://x.com/karpathy/status/1990577951671509438). É útil ver múltiplas respostas em paralelo e também observar como cada LLM avalia as respostas dos demais.

Esta tradução não muda essa natureza: o código é oferecido como referência local, sem promessa de suporte. Ajuste os modelos, prompts e comportamento conforme a sua necessidade.

## Instalação

### 1. Instalar dependências

O projeto usa [uv](https://docs.astral.sh/uv/) para gerenciamento do backend Python.

**Backend:**

```bash
uv sync
```

**Frontend:**

```bash
cd frontend
npm install
cd ..
```

### 2. Configurar API key

Crie um arquivo `.env` na raiz do projeto:

```bash
OPENROUTER_API_KEY=cole_sua_chave_openrouter_aqui
```

Obtenha sua chave em [openrouter.ai](https://openrouter.ai/). Garanta que a conta tenha créditos suficientes ou recarga automática configurada.

### 3. Configurar modelos

Edite `backend/config.py` para alterar a composição do conselho:

```python
COUNCIL_MODELS = [
    "openai/gpt-5.1",
    "google/gemini-3-pro-preview",
    "anthropic/claude-sonnet-4.5",
    "x-ai/grok-4",
]

CHAIRMAN_MODEL = "google/gemini-3-pro-preview"
```

## Executar o app

**Opção 1: usar o script**

```bash
./start.sh
```

**Opção 2: executar manualmente**

Terminal 1, backend:

```bash
uv run python -m backend.main
```

Terminal 2, frontend:

```bash
cd frontend
npm run dev
```

Depois abra [http://localhost:5173](http://localhost:5173) no navegador.

## Stack Técnica

- **Backend:** FastAPI, Python 3.10+, async httpx, OpenRouter API
- **Frontend:** React + Vite, react-markdown
- **Storage:** arquivos JSON em `data/conversations/`
- **Package management:** uv para Python e npm para JavaScript

## Referência e Origem

- Upstream: [karpathy/llm-council](https://github.com/karpathy/llm-council)
- Projeto original criado por Andrej Karpathy.
- Esta versão preserva a proposta central do projeto original, traduz o uso para português-BR e mantém o fluxo compatível com Claude Code.

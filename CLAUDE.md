# CLAUDE.md - Notas Técnicas do Conselho LLM

Este arquivo reúne detalhes técnicos, decisões arquiteturais e observações importantes para sessões futuras de desenvolvimento no Claude Code.

## Visão Geral do Projeto

O Conselho LLM é um sistema de deliberação em três etapas no qual múltiplos LLMs colaboram para responder à pergunta do usuário. A inovação central é a revisão por pares com respostas anonimizadas no Stage 2, reduzindo o risco de um modelo favorecer outro pelo nome.

## Arquitetura

### Estrutura do Backend (`backend/`)

**`config.py`**

- Contém `COUNCIL_MODELS`, lista de identificadores de modelos no OpenRouter.
- Contém `CHAIRMAN_MODEL`, modelo responsável por sintetizar a resposta final.
- Usa a variável de ambiente `OPENROUTER_API_KEY` carregada a partir de `.env`.
- O backend roda na **porta 8001**.

**`openrouter.py`**

- `query_model()`: consulta assíncrona para um único modelo.
- `query_models_parallel()`: consultas paralelas usando `asyncio.gather()`.
- Retorna um dicionário com `content` e, quando disponível, `reasoning_details`.
- Usa degradação controlada: se um modelo falhar, retorna `None` e continua com as respostas bem-sucedidas.

**`council.py`**

- `stage1_collect_responses()`: consulta todos os modelos do conselho em paralelo.
- `stage2_collect_rankings()`:
  - anonimiza respostas como `Response A`, `Response B`, `Response C` etc.;
  - cria o mapeamento `label_to_model` para desanonimização posterior;
  - pede aos modelos que avaliem e classifiquem as respostas em formato estrito;
  - retorna `(rankings_list, label_to_model_dict)`;
  - cada avaliação inclui o texto bruto e a lista `parsed_ranking`.
- `stage3_synthesize_final()`: o modelo presidente sintetiza as respostas e avaliações.
- `parse_ranking_from_text()`: extrai a seção `FINAL RANKING:` e aceita lista numerada ou formato simples.
- `calculate_aggregate_rankings()`: calcula a posição média de cada modelo nas avaliações por pares.

**`storage.py`**

- Armazena conversas em JSON dentro de `data/conversations/`.
- Cada conversa segue o formato `{id, created_at, title, messages[]}`.
- Mensagens do assistente seguem o formato `{role, stage1, stage2, stage3}`.
- Observação: `label_to_model` e `aggregate_rankings` são retornados pela API, mas não são persistidos nos arquivos JSON.

**`main.py`**

- App FastAPI com CORS habilitado para `localhost:5173` e `localhost:3000`.
- `POST /api/conversations/{id}/message` retorna as etapas e os metadados.
- Os metadados incluem `label_to_model` e `aggregate_rankings`.

### Estrutura do Frontend (`frontend/src/`)

**`App.jsx`**

- Orquestra a tela principal, a lista de conversas e a conversa ativa.
- Envia mensagens, consome streaming e guarda metadados em estado de UI.
- Os metadados são exibidos durante a sessão, mas não são persistidos no JSON do backend.

**`components/ChatInterface.jsx`**

- Textarea multilinha.
- Enter envia a mensagem; Shift+Enter cria nova linha.
- Mensagens do usuário usam a classe `markdown-content` para espaçamento consistente.

**`components/Stage1.jsx`**

- Exibe as respostas individuais em abas.
- Usa ReactMarkdown dentro de `markdown-content`.

**`components/Stage2.jsx`**

- Recurso crítico: exibe em abas o texto bruto das avaliações de cada modelo.
- A desanonimização acontece no cliente apenas para leitura.
- Exibe a classificação extraída abaixo de cada avaliação para validação.
- Exibe ranking agregado com posição média e número de votos.
- Explica que os nomes em negrito são apenas para legibilidade e que a avaliação original usou rótulos anônimos.

**`components/Stage3.jsx`**

- Exibe a resposta final sintetizada pelo presidente.
- Usa fundo verde claro para destacar a conclusão.

**Estilos (`*.css`)**

- Tema claro.
- Cor primária: `#4a90e2`.
- Estilo global de Markdown em `index.css`, classe `.markdown-content`.
- Padding de 12px em conteúdo Markdown para evitar aparência comprimida.

## Decisões de Projeto

### Formato do Prompt do Stage 2

O prompt do Stage 2 é estrito para permitir parsing confiável:

```text
1. Avalie cada resposta individualmente.
2. Inclua o cabeçalho "FINAL RANKING:".
3. Use lista numerada: "1. Response C", "2. Response A" etc.
4. Não adicione texto depois da seção de ranking.
```

O formato rígido permite extrair ranking de forma previsível, sem impedir que o modelo faça avaliação substantiva antes da classificação final.

### Estratégia de Desanonimização

- Os modelos recebem apenas `Response A`, `Response B` etc.
- O backend cria o mapa `{"Response A": "openai/gpt-5.1", ...}`.
- O frontend exibe os nomes dos modelos em **negrito** para facilitar a leitura.
- O usuário vê uma explicação de que a avaliação original foi feita com rótulos anônimos.
- Isso reduz viés e mantém transparência.

### Filosofia de Tratamento de Erro

- Continuar com respostas bem-sucedidas quando algum modelo falhar.
- Não derrubar a requisição inteira por falha isolada de modelo.
- Registrar erro técnico no servidor, mas não transformar falha parcial em colapso do fluxo.

### Transparência de UI

- Todas as saídas brutas ficam inspecionáveis.
- Rankings extraídos são mostrados abaixo do texto bruto.
- O usuário consegue verificar a interpretação feita pelo sistema.
- Isso ajuda a depurar edge cases e aumenta confiança no fluxo.

## Detalhes de Implementação

### Imports Relativos

Os módulos do backend usam imports relativos, por exemplo `from .config import ...`. Execute o backend a partir da raiz com `python -m backend.main`.

### Portas

- Backend: `8001`
- Frontend: `5173`

Se mudar essas portas, atualize `backend/main.py` e `frontend/src/api.js`.

### Markdown

Todo componente `ReactMarkdown` deve ficar dentro de `<div className="markdown-content">` para manter espaçamento consistente.

### Configuração de Modelos

Os modelos ficam definidos em `backend/config.py`. O presidente pode ser um modelo do conselho ou um modelo separado.

## Pontos de Atenção

1. **Erro de importação de módulo:** execute `python -m backend.main` a partir da raiz.
2. **CORS:** o frontend precisa bater com as origens permitidas em `main.py`.
3. **Falha de parsing do ranking:** se o modelo não seguir o formato, o fallback extrai ocorrências de `Response X` na ordem em que aparecem.
4. **Metadados não persistidos:** `label_to_model` e `aggregate_rankings` são efêmeros e vêm apenas na resposta da API.

## Ideias Futuras

- Configuração de conselho e presidente pela UI.
- Streaming de respostas por modelo.
- Exportação de conversas em Markdown ou PDF.
- Métricas de desempenho por modelo ao longo do tempo.
- Critérios customizados de ranking.
- Tratamento especial para modelos com `reasoning_details`.

## Fluxo de Dados

```text
Pergunta do usuário
    ↓
Stage 1: consultas paralelas -> respostas individuais
    ↓
Stage 2: anonimização -> rankings por pares -> avaliações + rankings extraídos
    ↓
Cálculo agregado -> ordenação por posição média
    ↓
Stage 3: síntese do presidente
    ↓
Retorno: {stage1, stage2, stage3, metadata}
    ↓
Frontend: abas, avaliação bruta, ranking extraído e resposta final
```

O fluxo é assíncrono e paralelo quando possível para reduzir latência.

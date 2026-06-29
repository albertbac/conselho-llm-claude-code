"""Orquestracao em tres stages do Conselho LLM."""

from typing import List, Dict, Any, Tuple
from .openrouter import query_models_parallel, query_model
from .config import COUNCIL_MODELS, CHAIRMAN_MODEL


async def stage1_collect_responses(user_query: str) -> List[Dict[str, Any]]:
    """
    Stage 1: coleta respostas individuais de todos os modelos do conselho.

    Args:
        user_query: pergunta do usuario.

    Returns:
        Lista de dicionarios com as chaves 'model' e 'response'.
    """
    messages = [{"role": "user", "content": user_query}]

    # Consulta todos os modelos em paralelo.
    responses = await query_models_parallel(COUNCIL_MODELS, messages)

    # Formata os resultados.
    stage1_results = []
    for model, response in responses.items():
        if response is not None:  # Inclui apenas respostas bem-sucedidas.
            stage1_results.append({
                "model": model,
                "response": response.get('content', '')
            })

    return stage1_results


async def stage2_collect_rankings(
    user_query: str,
    stage1_results: List[Dict[str, Any]]
) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
    """
    Stage 2: cada modelo classifica as respostas anonimizadas.

    Args:
        user_query: pergunta original do usuario.
        stage1_results: resultados do Stage 1.

    Returns:
        Tupla com lista de rankings e mapeamento label_to_model.
    """
    # Cria rotulos anonimos para as respostas: Response A, Response B etc.
    labels = [chr(65 + i) for i in range(len(stage1_results))]  # A, B, C, ...

    # Cria o mapeamento de rotulo para nome do modelo.
    label_to_model = {
        f"Response {label}": result['model']
        for label, result in zip(labels, stage1_results)
    }

    # Monta o prompt de ranking.
    responses_text = "\n\n".join([
        f"Response {label}:\n{result['response']}"
        for label, result in zip(labels, stage1_results)
    ])

    ranking_prompt = f"""Voce esta avaliando respostas diferentes para a seguinte pergunta:

Pergunta: {user_query}

Aqui estao as respostas de diferentes modelos, anonimizadas:

{responses_text}

Sua tarefa:
1. Primeiro, avalie cada resposta individualmente. Para cada resposta, explique o que ela faz bem e o que faz mal.
2. Depois, no fim da sua resposta, forneca um ranking final.

IMPORTANTE: o ranking final DEVE seguir EXATAMENTE este formato:
- Comece com a linha "FINAL RANKING:" em maiusculas, com dois-pontos.
- Liste as respostas da melhor para a pior em lista numerada.
- Cada linha deve conter numero, ponto, espaco e SOMENTE o rotulo da resposta, por exemplo "1. Response A".
- Nao adicione nenhum outro texto ou explicacao na secao de ranking.

Exemplo do formato correto para a resposta INTEIRA:

Response A traz bons detalhes sobre X, mas deixa Y de fora...
Response B e precisa, mas tem pouca profundidade sobre Z...
Response C oferece a resposta mais completa...

FINAL RANKING:
1. Response C
2. Response A
3. Response B

Agora forneca sua avaliacao e ranking:"""

    messages = [{"role": "user", "content": ranking_prompt}]

    # Coleta rankings de todos os modelos do conselho em paralelo.
    responses = await query_models_parallel(COUNCIL_MODELS, messages)

    # Formata os resultados.
    stage2_results = []
    for model, response in responses.items():
        if response is not None:
            full_text = response.get('content', '')
            parsed = parse_ranking_from_text(full_text)
            stage2_results.append({
                "model": model,
                "ranking": full_text,
                "parsed_ranking": parsed
            })

    return stage2_results, label_to_model


async def stage3_synthesize_final(
    user_query: str,
    stage1_results: List[Dict[str, Any]],
    stage2_results: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Stage 3: o presidente sintetiza a resposta final.

    Args:
        user_query: pergunta original do usuario.
        stage1_results: respostas individuais do Stage 1.
        stage2_results: rankings do Stage 2.

    Returns:
        Dicionario com as chaves 'model' e 'response'.
    """
    # Monta contexto completo para o modelo presidente.
    stage1_text = "\n\n".join([
        f"Modelo: {result['model']}\nResposta: {result['response']}"
        for result in stage1_results
    ])

    stage2_text = "\n\n".join([
        f"Modelo: {result['model']}\nRanking: {result['ranking']}"
        for result in stage2_results
    ])

    chairman_prompt = f"""Voce e o presidente de um Conselho LLM. Multiplos modelos de IA responderam a pergunta do usuario e depois classificaram as respostas uns dos outros.

Pergunta original: {user_query}

STAGE 1 - Respostas individuais:
{stage1_text}

STAGE 2 - Rankings por pares:
{stage2_text}

Sua tarefa como presidente e sintetizar todas essas informacoes em uma resposta unica, completa e precisa para a pergunta original do usuario. Considere:
- As respostas individuais e seus insights.
- Os rankings por pares e o que revelam sobre a qualidade das respostas.
- Padroes de concordancia ou divergencia.

Forneca uma resposta final clara e bem fundamentada, representando a melhor sintese coletiva do conselho:"""

    messages = [{"role": "user", "content": chairman_prompt}]

    # Consulta o modelo presidente.
    response = await query_model(CHAIRMAN_MODEL, messages)

    if response is None:
        # Fallback se o presidente falhar.
        return {
            "model": CHAIRMAN_MODEL,
            "response": "Erro: nao foi possivel gerar a sintese final."
        }

    return {
        "model": CHAIRMAN_MODEL,
        "response": response.get('content', '')
    }


def parse_ranking_from_text(ranking_text: str) -> List[str]:
    """
    Faz parse da secao FINAL RANKING na resposta do modelo.

    Args:
        ranking_text: texto completo da resposta do modelo.

    Returns:
        Lista de rotulos de resposta na ordem ranqueada.
    """
    import re

    # Procura a secao "FINAL RANKING:".
    if "FINAL RANKING:" in ranking_text:
        # Extrai tudo depois de "FINAL RANKING:".
        parts = ranking_text.split("FINAL RANKING:")
        if len(parts) >= 2:
            ranking_section = parts[1]
            # Tenta extrair lista numerada, por exemplo "1. Response A".
            # O padrao procura numero, ponto, espaco opcional e "Response X".
            numbered_matches = re.findall(r'\d+\.\s*Response [A-Z]', ranking_section)
            if numbered_matches:
                # Extrai apenas a parte "Response X".
                return [re.search(r'Response [A-Z]', m).group() for m in numbered_matches]

            # Fallback: extrai todos os padroes "Response X" em ordem.
            matches = re.findall(r'Response [A-Z]', ranking_section)
            return matches

    # Fallback: tenta encontrar padroes "Response X" em ordem.
    matches = re.findall(r'Response [A-Z]', ranking_text)
    return matches


def calculate_aggregate_rankings(
    stage2_results: List[Dict[str, Any]],
    label_to_model: Dict[str, str]
) -> List[Dict[str, Any]]:
    """
    Calcula ranking agregado entre todos os modelos.

    Args:
        stage2_results: rankings produzidos por cada modelo.
        label_to_model: mapeamento de rotulos anonimos para nomes dos modelos.

    Returns:
        Lista com modelo e posicao media, ordenada do melhor para o pior.
    """
    from collections import defaultdict

    # Guarda as posicoes atribuidas a cada modelo.
    model_positions = defaultdict(list)

    for ranking in stage2_results:
        ranking_text = ranking['ranking']

        # Faz parse do ranking no formato estruturado.
        parsed_ranking = parse_ranking_from_text(ranking_text)

        for position, label in enumerate(parsed_ranking, start=1):
            if label in label_to_model:
                model_name = label_to_model[label]
                model_positions[model_name].append(position)

    # Calcula a posicao media de cada modelo.
    aggregate = []
    for model, positions in model_positions.items():
        if positions:
            avg_rank = sum(positions) / len(positions)
            aggregate.append({
                "model": model,
                "average_rank": round(avg_rank, 2),
                "rankings_count": len(positions)
            })

    # Ordena por posicao media; menor e melhor.
    aggregate.sort(key=lambda x: x['average_rank'])

    return aggregate


async def generate_conversation_title(user_query: str) -> str:
    """
    Gera um titulo curto para a conversa com base na primeira mensagem.

    Args:
        user_query: primeira mensagem do usuario.

    Returns:
        Titulo curto com 3 a 5 palavras.
    """
    title_prompt = f"""Gere um titulo muito curto, com no maximo 3 a 5 palavras, que resuma a pergunta abaixo.
O titulo deve ser conciso e descritivo. Nao use aspas nem pontuacao.

Pergunta: {user_query}

Titulo:"""

    messages = [{"role": "user", "content": title_prompt}]

    # Usa gemini-2.5-flash para gerar titulo de forma rapida e barata.
    response = await query_model("google/gemini-2.5-flash", messages, timeout=30.0)

    if response is None:
        # Fallback para titulo generico.
        return "Nova conversa"

    title = response.get('content', 'Nova conversa').strip()

    # Limpa o titulo, removendo aspas e limitando tamanho.
    title = title.strip('"\'')

    # Trunca se ficar longo demais.
    if len(title) > 50:
        title = title[:47] + "..."

    return title


async def run_full_council(user_query: str) -> Tuple[List, List, Dict, Dict]:
    """
    Executa o processo completo do conselho em tres stages.

    Args:
        user_query: pergunta do usuario.

    Returns:
        Tupla com stage1_results, stage2_results, stage3_result e metadata.
    """
    # Stage 1: coleta respostas individuais.
    stage1_results = await stage1_collect_responses(user_query)

    # Se nenhum modelo responder, retorna erro controlado.
    if not stage1_results:
        return [], [], {
            "model": "error",
            "response": "Todos os modelos falharam ao responder. Tente novamente."
        }, {}

    # Stage 2: coleta rankings.
    stage2_results, label_to_model = await stage2_collect_rankings(user_query, stage1_results)

    # Calcula ranking agregado.
    aggregate_rankings = calculate_aggregate_rankings(stage2_results, label_to_model)

    # Stage 3: sintetiza a resposta final.
    stage3_result = await stage3_synthesize_final(
        user_query,
        stage1_results,
        stage2_results
    )

    # Prepara metadados.
    metadata = {
        "label_to_model": label_to_model,
        "aggregate_rankings": aggregate_rankings
    }

    return stage1_results, stage2_results, stage3_result, metadata

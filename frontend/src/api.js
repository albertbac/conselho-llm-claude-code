/**
 * Cliente da API do backend do Conselho LLM.
 */

const API_BASE = 'http://localhost:8001';

export const api = {
  /**
   * Lista todas as conversas.
   */
  async listConversations() {
    const response = await fetch(`${API_BASE}/api/conversations`);
    if (!response.ok) {
      throw new Error('Falha ao listar conversas');
    }
    return response.json();
  },

  /**
   * Cria uma nova conversa.
   */
  async createConversation() {
    const response = await fetch(`${API_BASE}/api/conversations`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({}),
    });
    if (!response.ok) {
      throw new Error('Falha ao criar conversa');
    }
    return response.json();
  },

  /**
   * Busca uma conversa especifica.
   */
  async getConversation(conversationId) {
    const response = await fetch(
      `${API_BASE}/api/conversations/${conversationId}`
    );
    if (!response.ok) {
      throw new Error('Falha ao buscar conversa');
    }
    return response.json();
  },

  /**
   * Envia uma mensagem em uma conversa.
   */
  async sendMessage(conversationId, content) {
    const response = await fetch(
      `${API_BASE}/api/conversations/${conversationId}/message`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ content }),
      }
    );
    if (!response.ok) {
      throw new Error('Falha ao enviar mensagem');
    }
    return response.json();
  },

  /**
   * Envia uma mensagem e recebe atualizacoes por streaming.
   * @param {string} conversationId - ID da conversa
   * @param {string} content - conteudo da mensagem
   * @param {function} onEvent - callback de cada evento: (eventType, data) => void
   * @returns {Promise<void>}
   */
  async sendMessageStream(conversationId, content, onEvent) {
    const response = await fetch(
      `${API_BASE}/api/conversations/${conversationId}/message/stream`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ content }),
      }
    );

    if (!response.ok) {
      throw new Error('Falha ao enviar mensagem');
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      const lines = chunk.split('\n');

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);
          try {
            const event = JSON.parse(data);
            onEvent(event.type, event);
          } catch (e) {
            console.error('Falha ao fazer parse de evento SSE:', e);
          }
        }
      }
    }
  },
};

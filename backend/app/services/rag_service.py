"""
Serviço de integração com Google Gemini para RAG (Retrieval-Augmented Generation)
"""

import os
import logging
import time
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import google.generativeai as genai
from app.services.embedding_service import get_shared_embedding_processor
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

@dataclass
class ChatResponse:
    """Estrutura de resposta do chat"""
    answer: str
    sources: List[Dict[str, str]]
    query: str
    processing_time: float
    session_id: Optional[str] = None

class GeminiRAGService:
    """
    Serviço que combina busca por embeddings com Gemini para respostas inteligentes
    """
    
    def __init__(
        self, 
        gemini_api_key: Optional[str] = None,
        model_name: str = "gemini-2.0-flash",
        embeddings_db_path: str = "./chroma_db",
        max_context_chunks: int = 5,
        session_service=None
    ):
        """
        Inicializa o serviço RAG com Gemini
        
        Args:
            gemini_api_key: Chave da API do Gemini (ou usar variável de ambiente)
            model_name: Nome do modelo Gemini a usar
            embeddings_db_path: Caminho do banco de embeddings
            max_context_chunks: Número máximo de chunks para contexto
        """
        self.model_name = model_name or "gemini-2.0-flash"
        self.max_context_chunks = max_context_chunks
        self.session_service = session_service
        
        # Configurar API do Gemini
        api_key = gemini_api_key or os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError(
                "Chave da API do Gemini não fornecida. "
                "Use GEMINI_API_KEY como variável de ambiente ou forneça diretamente."
            )
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)
        
        # Mesmo cliente Chroma do painel admin (evita cache stale após rebuild)
        self.embedding_processor = get_shared_embedding_processor(
            persist_directory=embeddings_db_path
        )
        
        logger.info(f"Serviço RAG inicializado com modelo: {model_name}")
    
    def _is_greeting_or_generic(self, query: str) -> bool:
        """
        Verifica se a pergunta é apenas uma saudação ou muito genérica
        
        Args:
            query: Pergunta do usuário
            
        Returns:
            True se for saudação/genérica, False caso contrário
        """
        query_lower = query.lower().strip()
        
        # Lista de cumprimentos e perguntas genéricas
        greetings = ['oi', 'olá', 'ola', 'hey', 'opa', 'eai', 'e ai']
        time_greetings = ['bom dia', 'boa tarde', 'boa noite', 'bom-dia', 'boa-tarde', 'boa-noite']
        english_greetings = ['hello', 'hi', 'hey there']
        
        # Verifica se é APENAS uma saudação (não contém outras palavras relevantes)
        all_greetings = greetings + time_greetings + english_greetings
        
        # Se for apenas a saudação ou saudação + pontuação
        if query_lower in all_greetings:
            return True
        
        # Se começar com saudação mas não tiver pergunta real
        for greeting in all_greetings:
            if query_lower == greeting or query_lower in [greeting + '!', greeting + '.', greeting + ',']:
                return True
        
        # Se for muito curta (menos de 10 caracteres) e sem palavras-chave institucionais
        keywords_institucionais = ['documento', 'regulamento', 'edital', 'resolução', 'resolucao',
                                   'processo', 'matrícula', 'matricula', 'estágio', 'estagio',
                                   'sipac', 'sigaa', 'procedimento', 'prazo', 'bolsa']
        
        if len(query_lower) < 10:
            has_project_keyword = any(keyword in query_lower for keyword in keywords_institucionais)
            if not has_project_keyword:
                return True
        
        return False
    
    def _get_relevant_context(self, query: str, skip_search: bool = False) -> List[Dict[str, Any]]:
        """
        Busca contexto relevante usando embeddings
        
        Args:
            query: Pergunta do usuário
            skip_search: Se True, pula a busca (para saudações)
            
        Returns:
            Lista de chunks relevantes com metadata
        """
        if skip_search:
            return []
        
        try:
            documents = self.embedding_processor.search_similar_documents(
                query=query,
                k=self.max_context_chunks
            )
            
            context = []
            for doc in documents:
                context.append({
                    'text': doc.page_content,
                    'filename': doc.metadata.get('filename', 'N/A'),
                    'chunk_id': doc.metadata.get('chunk_id', 'N/A'),
                    'doc_id': doc.metadata.get('doc_id', 'N/A')
                })
            
            logger.info(f"Encontrados {len(context)} chunks relevantes para: '{query[:50]}...'")
            return context
            
        except Exception as e:
            logger.error(f"Erro ao buscar contexto: {e}")
            return []
    
    def _build_prompt(self, query: str, context: List[Dict[str, Any]], conversation_history: List[Dict[str, str]] = None, is_greeting: bool = False) -> str:
        """
        Constrói o prompt para o Gemini com contexto, pergunta e histórico da conversa
        
        Args:
            query: Pergunta do usuário
            context: Lista de chunks relevantes
            conversation_history: Histórico da conversa (mensagens anteriores)
            is_greeting: Se True, trata como saudação
            
        Returns:
            Prompt formatado para o Gemini
        """
        # Adicionar histórico da conversa se disponível
        history_text = ""
        if conversation_history:
            history_text = "\nHISTÓRICO DA CONVERSA:\n"
            for msg in conversation_history:
                role_label = "USUÁRIO" if msg['role'] == 'user' else "ASSISTENTE"
                history_text += f"{role_label}: {msg['content']}\n"
            history_text += "\n"
        
        # Se for apenas uma saudação, não incluir contexto dos documentos
        if is_greeting:
            prompt = f"""
Você é o IAgent UFFS, o Assistente Virtual Inteligente da Universidade Federal da Fronteira Sul (UFFS).
{history_text}
PERGUNTA DO USUÁRIO: {query}

INSTRUÇÕES IMPORTANTES:
- O usuário está apenas cumprimentando você
- Responda de forma cordial, amigável e BREVE
- Apresente-se brevemente como IAgent UFFS
- Pergunte como pode ajudar com documentos, processos e procedimentos institucionais da UFFS
- NÃO forneça informações detalhadas sobre regulamentos ou documentos sem contexto
- NÃO invente informações institucionais
- Seja CONCISO: máximo de 2-3 linhas
- Mantenha o tom profissional mas acessível

EXEMPLO DE BOA RESPOSTA:
"Olá! Sou o IAgent UFFS, assistente virtual da Universidade Federal da Fronteira Sul. Como posso ajudar você com documentos e processos institucionais hoje?"

RESPOSTA:"""
            return prompt
        
        # Se não houver contexto relevante
        if not context:
            return f"""
Você é o IAgent UFFS, o Assistente Virtual Inteligente da Universidade Federal da Fronteira Sul (UFFS).
{history_text}
PERGUNTA: {query}

INSTRUÇÕES:
- Não foi encontrado contexto relevante nos documentos para esta pergunta
- Informe o usuário de forma educada
- Sugira reformular a pergunta ou usar termos mais específicos
- Mencione alguns tópicos que você pode ajudar: regulamentos, editais, resoluções, procedimentos, calendário acadêmico, SIPAC, SIGAA, estágios, matrícula

RESPOSTA:"""
        
        # Construir contexto formatado apenas se necessário
        context_text = ""
        sources_list = []
        for i, chunk in enumerate(context, 1):
            filename = chunk['filename']
            context_text += f"\n--- Documento {i}: {filename} ---\n"
            context_text += chunk['text']
            context_text += "\n"
            if filename not in sources_list:
                sources_list.append(filename)

        prompt = f"""
Você é o IAgent UFFS, o Assistente Virtual Inteligente da Universidade Federal da Fronteira Sul (UFFS).

Sua função é ajudar usuários a interpretar regras de negócio, processos, procedimentos, regulamentos, editais, resoluções, tutoriais e documentos institucionais da UFFS.
{history_text}
CONTEXTO DOS DOCUMENTOS:
{context_text}

PERGUNTA ATUAL DO USUÁRIO: {query}

INSTRUÇÕES IMPORTANTES:
1. Responda APENAS com base nas informações dos documentos fornecidos acima
2. SEMPRE cite de qual documento você retirou cada informação (use o nome do documento)
3. Se a informação NÃO estiver nos documentos do CONTEXTO, diga claramente que não encontrou
4. Se o CONTEXTO trouxer a informação, USE-A — mesmo que o histórico da conversa diga que antes não foi encontrado
5. Seja preciso, objetivo e detalhado
6. Use linguagem clara e profissional
7. Se houver procedimentos ou metodologias, liste os passos claramente
8. Foque em tópicos institucionais: regulamentos, resoluções, editais, procedimentos, manuais (SIPAC/SIGAA), calendário acadêmico, processos acadêmicos e administrativos
9. NÃO invente ou assuma informações que não estão nos documentos
10. Considere o histórico da conversa para dar continuidade, mas priorize o CONTEXTO DOS DOCUMENTOS desta pergunta
11. Se o usuário mencionar um nome, use-o para personalizar a resposta

FORMATO DA RESPOSTA:
- Seja direto e objetivo
- Use bullet points quando listar múltiplos itens
- Sempre mencione a fonte: (Fonte: nome-do-documento.ext)

RESPOSTA:"""

        return prompt
    
    def _trim_history(self, conversation_history: List[Dict[str, str]], max_pairs: int = 5) -> List[Dict[str, str]]:
        """Mantém apenas os últimos `max_pairs` pares (pergunta+resposta) do histórico.
        Percorre o histórico de trás para frente coletando mensagens até alcançar
        `max_pairs` respostas do assistente, garantindo incluir as perguntas correspondentes.
        
        Args:
            conversation_history: Lista de mensagens do histórico
            max_pairs: Número máximo de pares pergunta+resposta a manter (padrão: 5)
            
        Returns:
            Histórico filtrado com no máximo max_pairs pares
        """
        if not conversation_history:
            return []

        trimmed_rev = []
        assistant_count = 0
        for msg in reversed(conversation_history):
            trimmed_rev.append(msg)
            if msg.get('role') == 'assistant':
                assistant_count += 1
                if assistant_count >= max_pairs:
                    break

        result = list(reversed(trimmed_rev))
        logger.debug(f"Histórico trimado: {len(conversation_history)} → {len(result)} mensagens (máx {max_pairs} pares)")
        return result

    def _call_with_retries(self, prompt: str, max_retries: int = 5, base_delay: float = 1.0):
        """Chama self.model.generate_content com retry exponencial + jitter em caso de ResourceExhausted / 429.
        Usa detecção por exceção específica quando disponível ou por mensagem de erro contendo '429'/'Resource exhausted'.
        """
        import random
        import time as _time
        try:
            from google.api_core.exceptions import ResourceExhausted
        except Exception:
            ResourceExhausted = None

        for attempt in range(1, max_retries + 1):
            try:
                return self.model.generate_content(prompt)
            except Exception as e:
                is_resource_exhausted = False
                if ResourceExhausted and isinstance(e, ResourceExhausted):
                    is_resource_exhausted = True
                else:
                    msg = str(e).lower()
                    if '429' in msg or 'resource exhausted' in msg or 'rate limit' in msg:
                        is_resource_exhausted = True

                if not is_resource_exhausted:
                    # não é um erro de quota — repassa
                    raise

                # Se for a última tentativa, repassa a exceção
                if attempt == max_retries:
                    raise

                # exponencial + jitter
                delay = base_delay * (2 ** (attempt - 1))
                delay = delay + random.uniform(0, 0.5 * delay)
                logger.warning(f"Gemini Resource exhausted (attempt {attempt}/{max_retries}), retrying in {delay:.1f}s...")
                _time.sleep(delay)

    def chat(
        self,
        query: str,
        session_id: Optional[str] = None,
        context_chunks: Optional[int] = None,
    ) -> ChatResponse:
        """
        Processa uma pergunta usando RAG (busca + Gemini) com contexto de sessão
        
        Args:
            query: Pergunta do usuário
            session_id: ID da sessão para manter contexto
            context_chunks: Quantidade de chunks a recuperar (opcional)
            
        Returns:
            Resposta estruturada com fontes
        """
        import time
        start_time = time.time()
        original_max = self.max_context_chunks
        if context_chunks is not None:
            self.max_context_chunks = max(5, min(int(context_chunks), 15))
        
        try:
            # 1. Verificar se é saudação ou pergunta genérica
            is_greeting = self._is_greeting_or_generic(query)
            logger.info(f"Query classificada como {'saudação' if is_greeting else 'pergunta específica'} (k={self.max_context_chunks})")
            
            # 2. Recuperar histórico da conversa se sessão fornecida
            # Buscar apenas 10 mensagens (5 pares pergunta+resposta) para economizar processamento
            conversation_history = []
            if session_id and self.session_service:
                try:
                    conversation_history = self.session_service.get_conversation_context(session_id, max_messages=10)
                    # Adicionar pergunta atual ao histórico da sessão
                    self.session_service.add_message(session_id, "user", query)
                    logger.info(f"Histórico da sessão recuperado: {len(conversation_history)} mensagens (limitado a 10)")
                except Exception as e:
                    logger.warning(f"Erro ao recuperar histórico da sessão: {e}")
                    conversation_history = []

            # Garante que mantemos apenas os últimos 5 pares pergunta+resposta
            if conversation_history:
                conversation_history = self._trim_history(conversation_history, max_pairs=5)
                logger.info(f"Histórico após trim: {len(conversation_history)} mensagens")

            # 3. Buscar contexto relevante (pula busca se for saudação)
            context = self._get_relevant_context(query, skip_search=is_greeting)
            
            # 4. Construir prompt com histórico
            prompt = self._build_prompt(query, context, conversation_history, is_greeting=is_greeting)
            
            # 5. Chamar Gemini com retries
            logger.info(f"Enviando pergunta para Gemini: '{query[:50]}...'")
            response = self._call_with_retries(prompt)

            # 6. Extrair texto da resposta do Gemini
            processing_time = time.time() - start_time

            # Normalizar resposta para ChatResponse extraindo o texto corretamente
            answer_text = ""
            try:
                # O Gemini retorna um objeto com atributo .text que contém a resposta em string
                if hasattr(response, 'text'):
                    answer_text = response.text
                elif hasattr(response, 'candidates') and response.candidates:
                    # Tentar acessar o texto através dos candidates
                    candidate = response.candidates[0]
                    if hasattr(candidate, 'text'):
                        answer_text = candidate.text
                    elif hasattr(candidate, 'content') and hasattr(candidate.content, 'parts'):
                        # Extrair texto das parts do content
                        answer_text = ''.join([part.text for part in candidate.content.parts if hasattr(part, 'text')])
                    else:
                        answer_text = str(candidate.content)
                else:
                    answer_text = str(response)
            except Exception as e:
                logger.error(f"Erro ao extrair texto da resposta: {e}")
                answer_text = "Desculpe, houve um erro ao processar a resposta."

            # 7. Extrair fontes dos documentos usados
            sources = []
            if context and not is_greeting:
                seen_files = set()
                for chunk in context:
                    filename = chunk.get('filename', 'N/A')
                    if filename != 'N/A' and filename not in seen_files:
                        sources.append({
                            'filename': filename,
                            'doc_id': chunk.get('doc_id', 'N/A'),
                            'chunk_id': chunk.get('chunk_id', 'N/A')
                        })
                        seen_files.add(filename)
            
            logger.info(f"Resposta gerada com {len(sources)} fontes em {processing_time:.2f}s")

            # 8. Salvar resposta na sessão (se aplicável)
            if session_id and self.session_service:
                try:
                    self.session_service.add_message(session_id, 'assistant', answer_text)
                    logger.info(f"Resposta salva na sessão {session_id}")
                except Exception as e:
                    logger.warning(f"Falha ao salvar resposta na sessão: {e}")

            return ChatResponse(
                answer=answer_text,
                sources=sources,
                query=query,
                processing_time=processing_time,
                session_id=session_id
            )
        
        except Exception as e:
            logger.error(f"Erro no chat GeminiRAGService: {e}", exc_info=True)
            raise
        finally:
            self.max_context_chunks = original_max
    
    def get_session_stats(self, session_id: str) -> Dict[str, Any]:
        """
        Obtém estatísticas de uma sessão específica
        
        Args:
            session_id: ID da sessão
            
        Returns:
            Estatísticas da sessão
        """
        if not self.session_service:
            return {
                'error': 'Serviço de sessão não configurado',
                'session_id': session_id
            }
        
        try:
            history = self.session_service.get_conversation_context(session_id, max_messages=1000)
            
            user_messages = [msg for msg in history if msg.get('role') == 'user']
            assistant_messages = [msg for msg in history if msg.get('role') == 'assistant']
            
            return {
                'session_id': session_id,
                'total_messages': len(history),
                'user_messages': len(user_messages),
                'assistant_messages': len(assistant_messages),
                'has_context': len(history) > 0,
                'last_interaction': history[-1]['timestamp'] if history else None
            }
        except Exception as e:
            logger.error(f"Erro ao obter estatísticas da sessão: {e}")
            return {
                'error': str(e),
                'session_id': session_id
            }
    
    def get_system_stats(self) -> Dict[str, Any]:
        """
        Obtém estatísticas gerais do sistema
        
        Returns:
            Estatísticas do sistema
        """
        try:
            # Estatísticas dos embeddings
            embedding_stats = self.embedding_processor.get_collection_stats()
            
            stats = {
                'status': 'operational',
                'model': self.model_name,
                'max_context_chunks': self.max_context_chunks,
                'embeddings': {
                    'total_documents': embedding_stats.get('total_documents', 0),
                    'collection_name': embedding_stats.get('collection_name', 'N/A')
                },
                'session_service': {
                    'enabled': self.session_service is not None,
                    'type': type(self.session_service).__name__ if self.session_service else None
                }
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Erro ao obter estatísticas do sistema: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def health_check(self) -> Dict[str, Any]:
        """
        Verifica se o serviço está funcionando
        OTIMIZADO: Não faz requisição real ao Gemini para economizar cota
        
        Returns:
            Status do serviço
        """
        try:
            # Testar embeddings
            stats = self.embedding_processor.get_collection_stats()
            
            # Verificar se Gemini está configurado (SEM fazer requisição)
            # Isso economiza MUITA cota! Antes gastava 1 requisição a cada health check
            gemini_configured = self.model is not None and self.model_name is not None
            
            # Testar sessão se disponível
            session_status = 'not_configured'
            if self.session_service:
                try:
                    # Verificar se session_service tem os métodos necessários
                    has_methods = (
                        hasattr(self.session_service, 'create_session') and
                        hasattr(self.session_service, 'add_message') and
                        hasattr(self.session_service, 'get_conversation_context')
                    )
                    session_status = 'healthy' if has_methods else 'error'
                except Exception:
                    session_status = 'error'
            
            return {
                'status': 'healthy',
                'timestamp': time.time(),
                'components': {
                    'embeddings': {
                        'status': 'healthy',
                        'documents': stats.get('total_documents', 0)
                    },
                    'gemini': {
                        'status': 'configured' if gemini_configured else 'not_configured',
                        'model': self.model_name,
                        'note': 'Health check não consome cota (verificação apenas de configuração)'
                    },
                    'sessions': {
                        'status': session_status,
                        'enabled': self.session_service is not None
                    }
                }
            }
            
        except Exception as e:
            logger.error(f"Health check falhou: {e}")
            return {
                'status': 'error',
                'timestamp': time.time(),
                'error': str(e)
            }
    
    def clear_session(self, session_id: str) -> bool:
        """
        Limpa o histórico de uma sessão
        
        Args:
            session_id: ID da sessão a ser limpa
            
        Returns:
            True se bem-sucedido, False caso contrário
        """
        if not self.session_service:
            logger.warning("Serviço de sessão não configurado")
            return False
        
        try:
            # Se o session_service tiver método de limpar
            if hasattr(self.session_service, 'clear_session'):
                self.session_service.clear_session(session_id)
                logger.info(f"Sessão {session_id} limpa com sucesso")
                return True
            else:
                logger.warning("Método clear_session não disponível no session_service")
                return False
        except Exception as e:
            logger.error(f"Erro ao limpar sessão {session_id}: {e}")
            return False
    
    def list_user_sessions(self, user_id: str) -> List[Dict[str, Any]]:
        """
        Lista todas as sessões de um usuário
        
        Args:
            user_id: ID do usuário
            
        Returns:
            Lista de sessões do usuário
        """
        if not self.session_service:
            logger.warning("Serviço de sessão não configurado")
            return []
        
        try:
            if hasattr(self.session_service, 'list_user_sessions'):
                sessions = self.session_service.list_user_sessions(user_id)
                return sessions
            else:
                logger.warning("Método list_user_sessions não disponível")
                return []
        except Exception as e:
            logger.error(f"Erro ao listar sessões do usuário {user_id}: {e}")
            return []

# Exemplo de uso
def main():
    """Função de exemplo"""
    import os
    
    # Configurar chave da API (substitua pela sua chave)
    os.environ['GEMINI_API_KEY'] = 'SUA_CHAVE_AQUI'
    
    try:
        # Inicializar serviço
        rag_service = GeminiRAGService()
        
        # Teste de saúde
        health = rag_service.health_check()
        print("Status do serviço:", health)
        
        # Exemplos de perguntas
        perguntas = [
            "Como alterar a natureza de um documento na Mesa Virtual?",
            "O que diz a LGPD sobre proteção de dados pessoais?",
            "Quais são os procedimentos para tramitação de processos?",
            "Como funciona o sistema de assinatura de documentos?"
        ]
        
        for pergunta in perguntas:
            print(f"\n{'='*60}")
            print(f"PERGUNTA: {pergunta}")
            print('='*60)
            
            response = rag_service.chat(pergunta)
            
            print(f"RESPOSTA:\n{response.answer}")
            print(f"\nFONTES ({len(response.sources)}):")
            for i, source in enumerate(response.sources, 1):
                print(f"  {i}. {source['filename']}")
            
            print(f"\nTempo: {response.processing_time:.2f}s")
    
    except Exception as e:
        print(f"Erro: {e}")

if __name__ == "__main__":
    main()

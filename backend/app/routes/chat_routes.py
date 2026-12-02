"""
Rotas de Chat
"""

from flask import Blueprint, request, jsonify
from werkzeug.exceptions import BadRequest
from datetime import datetime
from app.controllers.chat_controller import chat_controller
from app.middleware.auth_middleware import optional_auth
from app.utils.logger import setup_logger
from app.utils.helpers import success_response, error_response

logger = setup_logger(__name__)

chat_bp = Blueprint('chat', __name__, url_prefix='/api')

def _collect_error_text(exc: Exception) -> str:
    """Concatena mensagens da cadeia de exceções para detectar erros da Gemini."""
    parts = []
    current = exc
    seen = set()
    while current and id(current) not in seen:
        seen.add(id(current))
        parts.append(str(current))
        current = current.__cause__ or getattr(current, '__context__', None)
    return ' '.join(parts).lower()

def _map_chat_exception(exc: Exception):
    error_msg = _collect_error_text(exc)
    if (
        '429' in error_msg
        or 'quota' in error_msg
        or 'resource exhausted' in error_msg
        or 'rate limit' in error_msg
        or 'exceeded your current quota' in error_msg
        or 'free_tier' in error_msg
    ):
        return error_response(
            "Cota da API Gemini esgotada. Aguarde alguns minutos ou configure uma chave válida no arquivo .env",
            error_code='GEMINI_QUOTA_EXCEEDED'
        ), 503
    if (
        'api key' in error_msg
        or 'api_key' in error_msg
        or ('invalid' in error_msg and 'key' in error_msg)
        or 'permission denied' in error_msg
    ):
        return error_response(
            "Chave da API Gemini inválida. Verifique GEMINI_API_KEY no arquivo .env",
            error_code='GEMINI_INVALID_KEY'
        ), 503
    if 'rag service não disponível' in error_msg or 'gemini_api_key' in error_msg:
        return error_response(
            "Serviço de IA indisponível. Configure GEMINI_API_KEY no arquivo .env",
            error_code='GEMINI_NOT_CONFIGURED'
        ), 503
    if 'no longer available' in error_msg or 'not found' in error_msg and 'model' in error_msg:
        return error_response(
            "Modelo Gemini descontinuado. Atualize GEMINI_MODEL no docker-compose.yml (ex.: gemini-2.5-flash)",
            error_code='GEMINI_MODEL_UNAVAILABLE'
        ), 503
    return error_response("Erro ao processar mensagem"), 500

@chat_bp.route('/chat', methods=['POST'])
@optional_auth
def chat():
    """
    Endpoint de chat com RAG
    
    POST /api/chat
    Headers (opcional): Authorization: Bearer <token>
    Body: {
        "message": "sua pergunta",
        "session_id": "uuid (opcional)",
        "save_session": true/false (opcional)
    }
    """
    try:
        data = request.json
        message = data.get('message')
        session_id = data.get('session_id')
        save_session = data.get('save_session', request.is_authenticated)
        context_chunks = data.get('context_chunks')

        if not message:
            return jsonify(error_response("Message é obrigatório")), 400

        if context_chunks is not None:
            try:
                context_chunks = int(context_chunks)
            except (TypeError, ValueError):
                return jsonify(error_response("context_chunks deve ser um número")), 400
            if context_chunks < 5 or context_chunks > 15:
                return jsonify(error_response("context_chunks deve estar entre 5 e 15")), 400
        
        # Obter user_id se autenticado
        user_id = None
        if save_session and request.is_authenticated:
            user_id = request.user_info.get('user_id')
        
        # Processar mensagem
        response = chat_controller.send_message(
            message=message,
            session_id=session_id,
            user_id=user_id,
            save_session=save_session,
            context_chunks=context_chunks,
        )
        
        return jsonify(response), 200
        
    except ValueError as e:
        logger.warning(f"Erro de validação no chat: {e}")
        return jsonify(error_response(str(e))), 400
    except BadRequest as e:
        logger.warning(f"Requisição inválida no chat: {e}")
        return jsonify(error_response("Corpo da requisição JSON inválido")), 400
    except Exception as e:
        logger.error(f"Erro no chat: {e}", exc_info=True)
        body, status = _map_chat_exception(e)
        return jsonify(body), status

@chat_bp.route('/health', methods=['GET'])
def health():
    """
    Health check dos serviços
    
    GET /api/health
    """
    try:
        status = chat_controller.get_health_status()
        
        # Determinar código HTTP baseado no status
        if status.get("overall") == "healthy":
            code = 200
        elif status.get("overall") == "partial":
            code = 206  # Partial Content
        else:
            code = 503  # Service Unavailable
        
        return jsonify(status), code
        
    except Exception as e:
        logger.error(f"Erro no health check: {e}", exc_info=True)
        return jsonify(error_response("Erro ao verificar status")), 500

@chat_bp.route('/search', methods=['POST'])
@optional_auth
def search_documents():
    """
    Busca documentos similares usando embeddings
    
    POST /api/search
    Headers: Authorization: Bearer <token> (opcional)
    Body: {
        "query": "texto da busca",
        "top_k": 10
    }
    
    Returns:
        200: Resultados da busca
        400: Parâmetros inválidos
        500: Erro ao buscar
    """
    try:
        data = request.get_json()
        
        if not data or 'query' not in data:
            return jsonify({'error': 'Query é obrigatório'}), 400
        
        query = data.get('query', '')
        top_k = min(int(data.get('top_k', 5)), 20)
        
        if not query.strip():
            return jsonify({'error': 'Query não pode estar vazio'}), 400
        
        start_time = datetime.now()
        
        from app.config import config
        from app.services.embedding_service import get_shared_embedding_processor

        embedding_processor = get_shared_embedding_processor(
            persist_directory=config.EMBEDDINGS_PATH
        )

        results = []
        try:
            scored = embedding_processor.vectorstore.similarity_search_with_score(
                query, k=top_k
            )
        except Exception as search_exc:
            logger.warning(f"Busca com score falhou, tentando reload: {search_exc}")
            embedding_processor.reload_vectorstore()
            scored = embedding_processor.vectorstore.similarity_search_with_score(
                query, k=top_k
            )

        # Cliente stale após rebuild: coleção cheia mas 0 hits
        if not scored:
            try:
                count = embedding_processor.vectorstore._collection.count()
            except Exception:
                count = 0
            if count > 0:
                embedding_processor.reload_vectorstore()
                scored = embedding_processor.vectorstore.similarity_search_with_score(
                    query, k=top_k
                )

        for doc, score in scored:
            # Decifra page_content se o chunk foi persistido com AES-GCM
            try:
                doc = embedding_processor.materialize_document(doc)
            except Exception as dec_exc:
                logger.error(f"Falha ao decifrar resultado de busca: {dec_exc}")
                continue

            filename = (
                doc.metadata.get('filename')
                or doc.metadata.get('source')
                or doc.metadata.get('file_name')
                or 'unknown'
            )

            entry = {
                'doc_id': doc.metadata.get('doc_id', ''),
                'chunk_id': doc.metadata.get('chunk_id', ''),
                'filename': filename,
                'text': doc.page_content,
                'metadata': doc.metadata,
            }
            try:
                entry['similarity'] = float(max(0.0, min(1.0, 1 - float(score))))
            except (TypeError, ValueError):
                pass
            results.append(entry)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        logger.info(f"Search completed: '{query}' - {len(results)} results in {processing_time:.3f}s")
        
        return jsonify({
            'query': query,
            'results': results,
            'total_results': len(results),
            'processing_time_seconds': processing_time,
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Error searching documents: {e}")
        return jsonify({'error': str(e)}), 500

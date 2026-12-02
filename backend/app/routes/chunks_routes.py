"""
Rotas administrativas de gerenciamento de chunks e documentos.
"""

from datetime import datetime

from flask import Blueprint, jsonify, request

from app.controllers.chunks_controller import ChunksController
from app.middleware.auth_middleware import require_admin
from app.utils.logger import setup_logger

logger = setup_logger("chunks_routes")

chunks_bp = Blueprint("chunks", __name__)
controller = ChunksController()


@chunks_bp.route("/api/admin/chunks/stats", methods=["GET"])
@require_admin
def chunks_stats():
    try:
        return jsonify(controller.get_dashboard_stats()), 200
    except Exception as exc:
        logger.error(f"Erro stats chunks: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/chunks/documents", methods=["GET"])
@require_admin
def list_documents():
    try:
        search = request.args.get("search", "")
        doc_type = request.args.get("type", "")
        page = int(request.args.get("page", 1))
        limit = min(int(request.args.get("limit", 20)), 100)
        data = controller.list_documents(search=search, doc_type=doc_type, page=page, limit=limit)
        return jsonify({**data, "timestamp": datetime.now().isoformat()}), 200
    except Exception as exc:
        logger.error(f"Erro list documents: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/chunks/documents/<doc_id>", methods=["GET"])
@require_admin
def get_document(doc_id):
    try:
        doc = controller.get_document(doc_id)
        if not doc:
            return jsonify({"error": "Documento não encontrado"}), 404
        return jsonify(doc), 200
    except Exception as exc:
        logger.error(f"Erro get document: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/chunks/documents/<doc_id>", methods=["DELETE"])
@require_admin
def delete_document(doc_id):
    try:
        delete_source = request.args.get("delete_source", "true").lower() != "false"
        result = controller.delete_document(doc_id, delete_source=delete_source)
        if not result.get("deleted"):
            return jsonify({"error": "Documento não encontrado"}), 404
        return jsonify({
            "message": "Arquivo e todos os chunks removidos",
            **result,
        }), 200
    except Exception as exc:
        logger.error(f"Erro delete document: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/chunks/documents/<doc_id>/chunks", methods=["GET"])
@require_admin
def list_chunks(doc_id):
    try:
        search = request.args.get("search", "")
        page = int(request.args.get("page", 1))
        limit = min(int(request.args.get("limit", 20)), 100)
        data = controller.list_chunks(doc_id, search=search, page=page, limit=limit)
        return jsonify(data), 200
    except Exception as exc:
        logger.error(f"Erro list chunks: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/chunks/documents/<doc_id>/chunks/<chunk_id>", methods=["GET"])
@require_admin
def get_chunk(doc_id, chunk_id):
    try:
        chunk = controller.get_chunk(doc_id, chunk_id)
        if not chunk:
            return jsonify({"error": "Chunk não encontrado"}), 404
        return jsonify(chunk), 200
    except Exception as exc:
        logger.error(f"Erro get chunk: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/chunks/documents/<doc_id>/chunks/<chunk_id>", methods=["DELETE"])
@require_admin
def delete_chunk(doc_id, chunk_id):
    try:
        result = controller.delete_chunk(doc_id, chunk_id)
        if not result.get("deleted"):
            return jsonify({"error": "Chunk não encontrado"}), 404
        return jsonify({"message": "Chunk removido", **result}), 200
    except Exception as exc:
        logger.error(f"Erro delete chunk: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/chunks/upload", methods=["POST"])
@require_admin
def upload_document():
    try:
        if "file" not in request.files:
            return jsonify({"error": "Nenhum arquivo enviado"}), 400
        file = request.files["file"]
        if not file.filename:
            return jsonify({"error": "Nome de arquivo inválido"}), 400
        subfolder = request.form.get("subfolder", "")
        content = file.read()
        result = controller.upload(file.filename, content, subfolder)
        return jsonify({"message": "Upload realizado", **result}), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        logger.error(f"Erro upload: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/chunks/process", methods=["POST"])
@require_admin
def process_documents_route():
    try:
        data = request.get_json(silent=True) or {}
        relative_path = data.get("path")
        if relative_path:
            result = controller.process_file(relative_path)
        else:
            result = controller.process_all()
        return jsonify({"message": "Processamento concluído", "result": result}), 200
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except Exception as exc:
        logger.error(f"Erro process: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/chunks/documents/<doc_id>/reindex", methods=["POST"])
@require_admin
def reindex_document(doc_id):
    try:
        result = controller.reindex_document(doc_id)
        return jsonify({"message": "Documento reindexado", **result}), 200
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except Exception as exc:
        logger.error(f"Erro reindex: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/chunks/embeddings/rebuild", methods=["POST"])
@require_admin
def rebuild_embeddings():
    try:
        result = controller.rebuild_embeddings()
        return jsonify({"message": "Embeddings reconstruídos", "result": result}), 200
    except Exception as exc:
        logger.error(f"Erro rebuild: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/chunks/documents/<doc_id>/validate", methods=["GET"])
@require_admin
def validate_document(doc_id):
    try:
        result = controller.validate_document(doc_id)
        return jsonify(result), 200
    except FileNotFoundError:
        return jsonify({"error": "Documento não encontrado"}), 404
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


# ─── Embeddings management ───────────────────────────────────────────


@chunks_bp.route("/api/admin/embeddings/stats", methods=["GET"])
@require_admin
def embeddings_stats():
    try:
        return jsonify(controller.get_embeddings_dashboard()), 200
    except Exception as exc:
        logger.error(f"Erro embeddings stats: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/embeddings/sync", methods=["GET"])
@require_admin
def embeddings_sync():
    try:
        search = request.args.get("search", "")
        status = request.args.get("status", "")
        page = int(request.args.get("page", 1))
        limit = min(int(request.args.get("limit", 20)), 100)
        data = controller.get_sync_status(
            search=search, status=status, page=page, limit=limit
        )
        return jsonify({**data, "timestamp": datetime.now().isoformat()}), 200
    except Exception as exc:
        logger.error(f"Erro embeddings sync: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/embeddings/index-pending", methods=["POST"])
@require_admin
def embeddings_index_pending():
    try:
        result = controller.index_pending()
        return jsonify({
            "message": "Indexação de pendentes concluída",
            **result,
        }), 200
    except Exception as exc:
        logger.error(f"Erro index pending: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/embeddings/rebuild", methods=["POST"])
@require_admin
def embeddings_rebuild():
    try:
        result = controller.rebuild_embeddings()
        return jsonify({"message": "Embeddings reconstruídos", "result": result}), 200
    except Exception as exc:
        logger.error(f"Erro rebuild embeddings: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/embeddings/documents/<doc_id>/reindex", methods=["POST"])
@require_admin
def embeddings_reindex_document(doc_id):
    try:
        result = controller.reindex_document(doc_id)
        return jsonify({"message": "Documento reindexado", **result}), 200
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except Exception as exc:
        logger.error(f"Erro reindex embeddings: {exc}")
        return jsonify({"error": str(exc)}), 500


@chunks_bp.route("/api/admin/embeddings/search", methods=["POST"])
@require_admin
def embeddings_search():
    try:
        data = request.get_json(silent=True) or {}
        query = (data.get("query") or "").strip()
        if not query:
            return jsonify({"error": "Informe a query"}), 400
        k = min(int(data.get("k", 5)), 20)
        return jsonify(controller.test_search(query, k=k)), 200
    except Exception as exc:
        logger.error(f"Erro search embeddings: {exc}")
        return jsonify({"error": str(exc)}), 500

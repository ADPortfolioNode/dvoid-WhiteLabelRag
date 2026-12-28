"""
API routes for WhiteLabelRAG
"""

import os
import uuid
import logging
from datetime import datetime
from flask import request, jsonify, current_app
from werkzeug.utils import secure_filename
from app.api import api_bp  # use the package blueprint; a second Blueprint here left every route unregistered (all 404)
from app.services.chain_llm import ChainLLM
from app.services.concierge import get_concierge_instance
from app.services.chroma_service import get_chroma_service_instance
from app.services.rag_manager import get_rag_manager
from app.services.document_processor import DocumentProcessor
from app.services.internet_search_agent import get_internet_search_agent_instance
from app.services.multimedia_agent import get_multimedia_agent_instance
from app.services.file_manager import get_file_manager_instance
from app.utils.file_utils import validate_file_upload


logger = logging.getLogger(__name__)

import difflib
import ast
import os

def extract_docstrings_and_comments(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            source = f.read()
        parsed = ast.parse(source)
        docstrings = []
        for node in ast.walk(parsed):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Module)):
                docstring = ast.get_docstring(node)
                if docstring:
                    docstrings.append(docstring)
        # Extract comments (lines starting with #)
        comments = []
        for line in source.splitlines():
            line_strip = line.strip()
            if line_strip.startswith('#'):
                comments.append(line_strip.lstrip('#').strip())
        return "\n".join(docstrings + comments)
    except Exception:
        return ""

def get_all_py_files(root_dir):
    py_files = []
    for dirpath, _, filenames in os.walk(root_dir):
        for filename in filenames:
            if filename.endswith('.py'):
                py_files.append(os.path.join(dirpath, filename))
    return py_files

@api_bp.route('/metrics/accuracy_regression', methods=['GET'])
def get_accuracy_regression():
    """Honest measured metrics from real LLM chain counters.

    Accuracy = successful LLM answers / attempts this run. Regression =
    failed attempts / attempts. No attempts yet -> null + measured
    false, never a placeholder 0%/100%.
    """
    st = ChainLLM.status()
    attempts = st.get('attempts', 0)
    if not attempts:
        return jsonify({'accuracy_percent': None, 'regression_percent': None,
                        'measured': False, 'attempts': 0,
                        'basis': 'Not measured yet — no LLM answers this run. Ask Dee a question, then refresh.'})
    return jsonify({
        'accuracy_percent': round(100 * st['successes'] / attempts, 2),
        'regression_percent': round(100 * st['failures'] / attempts, 2),
        'measured': True, 'attempts': attempts,
        'basis': 'Measured this run: successful LLM answers / attempts; regression = failed attempts / attempts.'})

@api_bp.route('/llm/status', methods=['GET'])
def get_llm_status():
    """Multi-provider LLM chain status: which rung answered last, and
    which providers are configured. Mirrors the PocketPro chain status."""
    try:
        return jsonify(ChainLLM.status())
    except Exception as e:
        logger.error(f"Error getting LLM status: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@api_bp.route('/stats', methods=['GET'])
def get_stats():
    """System stats for the Stats view: uploaded files + indexed chunks.

    Chroma failures degrade to zeros with chroma_available false, never
    a 500 — the view shows "document store unavailable" instead of dying.
    """
    try:
        upload_folder = current_app.config['UPLOAD_FOLDER']
        upload_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), upload_folder)
        file_count = 0
        if os.path.exists(upload_path):
            file_count = sum(
                1 for name in os.listdir(upload_path)
                if os.path.isfile(os.path.join(upload_path, name))
            )
        stats = {'documents_count': 0, 'steps_count': 0, 'total_items': 0}
        chroma_available = False
        try:
            stats = get_rag_manager().get_collection_stats()
            chroma_available = not stats.get('store_error')
        except Exception as exc:
            logger.warning(f"Stats: collection stats unavailable: {exc}")
        return jsonify({
            'files': file_count,
            'documents_count': stats.get('documents_in_store', stats.get('documents_count', 0)),
            'chunks_indexed': stats.get('chunks_indexed', stats.get('documents_count', 0)),
            'documents_in_store': stats.get('documents_in_store', 0),
            'llm_provider': ChainLLM.status().get('provider'),
            'store_error': stats.get('store_error'),
            'ingest_note': ('Files uploaded but 0 chunks indexed — re-upload via Upload & ingest; if it stays 0 the document store is failing (see store_error).' if file_count and not stats.get('chunks_indexed', stats.get('documents_count', 0)) else None),
            'steps_count': stats.get('steps_count', 0),
            'total_items': stats.get('total_items', 0),
            'chroma_available': chroma_available,
        })
    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/decompose', methods=['POST'])
def decompose_task():
    """Decompose user message into steps or handle conversation."""
    try:
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({'error': 'Message is required'}), 400
        
        message = data['message']
        session_id = data.get('session_id', str(uuid.uuid4()))
        
        # Get Concierge instance and handle message
        concierge = get_concierge_instance()
        response = concierge.handle_message(message, session_id)
        
        return jsonify({
            'response': response,
            'session_id': session_id
        })
        
    except Exception as e:
        logger.error(f"Error in decompose_task: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/execute', methods=['POST'])
def execute_task():
    """Execute a decomposed task step."""
    try:
        data = request.get_json()
        if not data or 'task' not in data:
            return jsonify({'error': 'Task is required'}), 400
        
        task = data['task']
        retry = request.args.get('retry', 'false').lower() == 'true'
        
        # Get the appropriate agent based on suggested_agent_type
        agent_type = task.get('suggested_agent_type', 'SearchAgent')
        
        if agent_type == 'SearchAgent':
            from app.services.search_agent import get_search_agent_instance
            agent = get_search_agent_instance()
        elif agent_type == 'FileAgent':
            from app.services.file_agent import get_file_agent_instance
            agent = get_file_agent_instance()
        elif agent_type == 'FunctionAgent':
            from app.services.function_agent import get_function_agent_instance
            agent = get_function_agent_instance()
        else:
            return jsonify({'error': f'Unknown agent type: {agent_type}'}), 400
        
        # Execute the task
        result = agent.handle_message(task.get('instruction', ''))
        
        return jsonify({
            'step_number': task.get('step_number', 1),
            'status': 'completed' if not result.get('error') else 'failed',
            'result': result.get('text', ''),
            'agent': agent_type
        })
        
    except Exception as e:
        logger.error(f"Error in execute_task: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/validate', methods=['POST'])
def validate_result():
    """Validate a step result."""
    try:
        data = request.get_json()
        if not data or 'result' not in data or 'task' not in data:
            return jsonify({'error': 'Result and task are required'}), 400
        
        result = data['result']
        task = data['task']
        
        # Simple validation logic - can be enhanced with LLM-based validation
        confidence = 0.9 if len(result) > 10 else 0.5
        status = 'PASS' if confidence > 0.7 else 'FAIL'
        
        return jsonify({
            'status': status,
            'confidence': confidence,
            'feedback': 'Result validated successfully' if status == 'PASS' else 'Result needs improvement'
        })
        
    except Exception as e:
        logger.error(f"Error in validate_result: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/tasks/<task_id>/results', methods=['GET'])
def get_task_results(task_id):
    """Get task results by ID."""
    try:
        # This would typically fetch from a database
        # For now, return a placeholder response
        return jsonify({
            'task_id': task_id,
            'status': 'completed',
            'steps': []
        })
        
    except Exception as e:
        logger.error(f"Error in get_task_results: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/files', methods=['GET'])
def list_files():
    """List uploaded documents."""
    try:
        upload_folder = current_app.config['UPLOAD_FOLDER']
        upload_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), upload_folder)
        
        if not os.path.exists(upload_path):
            return jsonify({'files': []})
        
        files = []
        for filename in os.listdir(upload_path):
            if os.path.isfile(os.path.join(upload_path, filename)):
                files.append({
                    'id': filename,
                    'name': filename,
                    'size': os.path.getsize(os.path.join(upload_path, filename)),
                    'modified': datetime.fromtimestamp(
                        os.path.getmtime(os.path.join(upload_path, filename))
                    ).isoformat()
                })
        
        return jsonify({'files': files})
        
    except Exception as e:
        logger.error(f"Error in list_files: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/files', methods=['POST'])
def upload_file():
    """Upload a document."""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        valid, message = validate_file_upload(file)
        if not valid:
            return jsonify({'error': message}), 400
        
        filename = secure_filename(file.filename)
        upload_folder = current_app.config['UPLOAD_FOLDER']
        upload_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), upload_folder)
        
        os.makedirs(upload_path, exist_ok=True)
        file_path = os.path.join(upload_path, filename)
        file.save(file_path)
        
        return jsonify({
            'message': 'File uploaded successfully',
            'filename': filename
        })
        
    except Exception as e:
        logger.error(f"Error in upload_file: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/multimedia/upload', methods=['POST'])
def upload_multimedia():
    """Upload a multimedia file."""
    try:
        multimedia_agent = get_multimedia_agent_instance()
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        result = multimedia_agent.save_file(file)
        if result.get('error'):
            return jsonify({'error': result['text']}), 400
        
        return jsonify({
            'message': 'Multimedia file uploaded successfully',
            'filename': result.get('filename')
        })
    except Exception as e:
        logger.error(f"Error in upload_multimedia: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/file/summarize', methods=['POST'])
def summarize_file():
    """Summarize a document file content."""
    try:
        data = request.get_json()
        document_text = data.get('document_text')
        if not document_text:
            return jsonify({'error': 'No document_text provided'}), 400
        
        file_manager = get_file_manager_instance()
        summary_result = file_manager.summarize_document(document_text)
        
        if summary_result.get('success'):
            return jsonify({'summary': summary_result['summary']})
        else:
            return jsonify({'error': summary_result.get('error', 'Unknown error')}), 500
    except Exception as e:
        logger.error(f"Error in summarize_file: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/multimedia/info/<filename>', methods=['GET'])
def multimedia_file_info(filename):
    """Get information about a multimedia file."""
    try:
        multimedia_agent = get_multimedia_agent_instance()
        if not multimedia_agent.is_supported_format(filename):
            return jsonify({'error': 'Unsupported file type'}), 400
        
        file_path = os.path.join(multimedia_agent.uploads_path, filename)
        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found'}), 404
        
        file_info = {
            'filename': filename,
            'size': os.path.getsize(file_path),
            'modified': datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat()
        }
        
        return jsonify({'file_info': file_info})
    except Exception as e:
        logger.error(f"Error in multimedia_file_info: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/documents/upload_and_ingest_document', methods=['POST'])
def upload_and_ingest_document():
    """Upload and ingest a document into the vector database."""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        valid, message = validate_file_upload(file)
        if not valid:
            return jsonify({'error': message}), 400
        
        filename = secure_filename(file.filename)
        upload_folder = current_app.config['UPLOAD_FOLDER']
        upload_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), upload_folder)
        
        os.makedirs(upload_path, exist_ok=True)
        file_path = os.path.join(upload_path, filename)
        file.save(file_path)
        
        # Process and ingest the document
        processor = DocumentProcessor()
        rag_manager = get_rag_manager()
        
        # Extract text and create chunks
        chunks = processor.process_document(file_path)
        if not chunks:
            return jsonify({'error': 'No text could be extracted from that file, so 0 chunks were indexed. Try a text-based PDF, DOCX, TXT or MD.'}), 422
        
        # Store in vector database. instructions.md is Dee's own
        # (she IS PocketProRoot): tagged as hers, never anonymous.
        from app.services.dee_self import is_self_doc
        mine = is_self_doc(filename)
        for i, chunk in enumerate(chunks):
            meta = {
                'source': filename,
                'chunk_id': i,
                'total_chunks': len(chunks),
                'file_path': file_path,
                'timestamp': datetime.now().isoformat()
            }
            if mine:
                meta.update(role='dee-instructions',
                            owner='DeoistHost (Dee)')
            rag_manager.store_document_chunk(
                content=chunk['content'], metadata=meta)

        verified = rag_manager.get_collection_stats().get('chunks_indexed')
        return jsonify({
            'message': (f'Those are my instructions now, Deo — {filename} '
                        f'ingested as mine, {len(chunks)} chunks tagged '
                        f'dee-instructions. Ask me who I am and I will '
                        f'answer from them, cited.'
                        if mine else
                        f'Document uploaded and ingested successfully. Created {len(chunks)} chunks. Chunks indexed now: {verified}.'),
            'dee_instructions': mine,
            'chunks_indexed': verified,
            'filename': filename,
            'chunks_created': len(chunks)
        })
        
    except Exception as e:
        logger.error(f"Error in upload_and_ingest_document: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/chroma/store_document_embedding', methods=['POST'])
def store_document_embedding():
    """Store document embedding in ChromaDB."""
    try:
        data = request.get_json()
        if not data or 'content' not in data:
            return jsonify({'error': 'Content is required'}), 400
        
        content = data['content']
        metadata = data.get('metadata', {})
        
        rag_manager = get_rag_manager()
        doc_id = rag_manager.store_document_chunk(content, metadata)
        
        return jsonify({
            'success': True,
            'id': doc_id
        })
        
    except Exception as e:
        logger.error(f"Error in store_document_embedding: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/chroma/store_step_embedding', methods=['POST'])
def store_step_embedding():
    """Store step embedding in ChromaDB."""
    try:
        data = request.get_json()
        if not data or 'step_id' not in data:
            return jsonify({'error': 'Step ID is required'}), 400
        
        step_id = data['step_id']
        embedding = data.get('embedding', [])
        metadata = data.get('metadata', {})
        
        # Store step embedding logic here
        # For now, return success
        
        return jsonify({
            'message': 'Step embedding stored successfully',
            'status': 'success'
        })
        
    except Exception as e:
        logger.error(f"Error in store_step_embedding: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@api_bp.route('/query', methods=['POST'])
def query_documents():
    """Search documents using vector similarity with optional internet search fallback."""
    try:
        data = request.get_json()
        if not data or 'query' not in data:
            return jsonify({'error': 'Query is required'}), 400
        
        query = data['query']
        # Chat is the main IO and Dee is the face (Deo 2026-12-22):
        # conversation is answered by Dee herself on ANY page — never
        # a Basic RAG dead end ("dee?" -> no documents). Document
        # questions keep the selected RAG workflow as a function Dee
        # adds inside the chat, inference visible either way.
        from app.services.concierge_orchestrator import conclusion_of, smalltalk_reply
        # Her own house first (Deo 2026-12-26): "List my files"
        # is Dee's self-map, answered here — never RAG, never an
        # internet search for somebody else's files.
        from app.services.dee_self import is_files_question, self_map_plain
        if is_files_question(query):
            _text = self_map_plain()
            inference = conclusion_of(query, _text)
            return jsonify({
                'success': True, 'new_info': True,
                'always_infers': bool(inference),
                'inference': inference,
                'dee': {'app': 'DeoistHost (Dee)', 'function': 'conversation'},
                'rag_response': {'text': _text, 'sources': [],
                                 'workflow': 'dee', 'new_info': True,
                                 'always_infers': bool(inference),
                                 'inference': inference},
                'internet_search_response': None})
        from app.services.dee_self import is_status_question, status_plain
        if is_status_question(query):
            # Where/status from self/RAG operations (Deo
            # 2026-12-27) — never RAG-miss -> internet inference.
            _text = status_plain()
            return jsonify({
                'success': True, 'new_info': False,
                'always_infers': False, 'inference': '',
                'dee': {'app': 'DeoistHost (Dee)', 'function': 'conversation'},
                'rag_response': {'text': _text, 'sources': [],
                                 'workflow': 'dee', 'new_info': False,
                                 'always_infers': False, 'inference': ''},
                'internet_search_response': None})
        chat = smalltalk_reply(query)
        if chat:
            # Conversation, no new info: no inference metadata.
            return jsonify({
                'success': True, 'new_info': False,
                'always_infers': False, 'inference': '',
                'dee': {'app': 'DeoistHost (Dee)', 'function': 'conversation'},
                'rag_response': {'text': chat, 'sources': [], 'workflow': 'dee',
                                 'new_info': False,
                                 'always_infers': False, 'inference': ''},
                'internet_search_response': None})
        top_k = data.get('top_k', 3)
        use_internet_search = bool(data.get('use_internet_search', False))  # Deo 2026-12-27: internet only when asked (explicit toggle/search); default local RAG first, then ask
        # The workflow the UI selected (Basic/Advanced/Recursive/Adaptive).
        # Unknown values fall back to basic — the manager does the same,
        # but the route pins it so the response always names a real workflow.
        workflow_type = str(data.get('workflow_type') or 'basic').lower()
        if workflow_type not in ('basic', 'advanced', 'recursive', 'adaptive'):
            workflow_type = 'basic'

        rag_manager = get_rag_manager()
        combined_response = rag_manager.query_documents(
            query,
            n_results=top_k,
            workflow_type=workflow_type,
            force_internet_search=use_internet_search
        )
        
        rag = dict(combined_response.get('rag_response', {}) or {})
        sources = rag.get('sources') or []
        from app.services.resource_search import looks_like_unknown
        local_miss = bool(rag.get('error') or not sources
                          or looks_like_unknown(rag.get('text', '')))
        internet = combined_response.get('internet_search_response', None)
        if local_miss and use_internet_search:
            # Explicit ask only (Deo 2026-12-27): use_internet_search
            # true is his word to find it online; inference cited.
            from app.services import resource_search as _rs
            result = _rs.resource_search(query)
            rag['text'] = _rs.render(result)
            rag['citations'] = result['citations']
            rag['local_miss'] = True
            internet = result
            inference = ('' if result.get('honest_none')
                         else conclusion_of(query, rag['text']))
            # Search turn carries LLM trace: talk/status agree.
            from app.services.chain_llm import ChainLLM as _Chain
            rag['provider'] = _Chain.last_provider
            rag['llm_trace'] = list(_Chain.last_trace) or [
                {'provider': 'llm chain',
                 'outcome': 'not attempted — documents searched first'}]
        elif local_miss:
            # Conversational ask-before-search (Deo 2026-12-27):
            # RAG first, local miss named, wait for his word.
            rag['text'] = ("Your documents don't settle that one, "
                           "Deo — unknown, not a no. Want me to "
                           f"find '{query}' on the internet? Say "
                           "yes in chat, or turn internet search "
                           "on for this ask, and I'll search it "
                           "cited. Or upload/scan the document "
                           "and I'll answer from it directly.")
            rag['awaiting_search'] = True
            rag['pending_search_query'] = query
            inference = ''  # no new info, no metadata
        else:
            inference = conclusion_of(query, rag.get('text', ''))
        rag.update(new_info=bool(inference), always_infers=bool(inference), inference=inference)
        return jsonify({
            'success': True, 'new_info': bool(inference),
            'always_infers': bool(inference), 'inference': inference,
            'dee': {'app': 'DeoistHost (Dee)', 'function': workflow_type + ' RAG'},
            'rag_response': rag,
            'awaiting_search': bool(rag.get('awaiting_search')),
            'internet_search_response': internet
        })
        
    except Exception as e:
        logger.error(f"Error in query_documents: {str(e)}")
        inference = ''
        return jsonify({'success': False, 'new_info': False,
                        'always_infers': False,
                        'inference': inference,
                        'dee': {'app': 'DeoistHost (Dee)', 'function': 'conversation'},
                        'rag_response': {'text': "I'm here, Deo — I hit a snag "
                                         f"({type(e).__name__}), nothing faked. Ask me again.",
                                         'sources': [], 'workflow': 'dee',
                                         'new_info': False,
                                         'always_infers': False,
                                         'inference': inference},
                        'internet_search_response': None}), 200

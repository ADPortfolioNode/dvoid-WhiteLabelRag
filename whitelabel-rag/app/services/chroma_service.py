"""
ChromaDB service for vector storage and retrieval
"""

import os
import logging
import chromadb
from chromadb.utils import embedding_functions
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


def _store_mismatch_error(e: Exception) -> RuntimeError:
    """Name the one store failure the user can actually act on: the
    existing store's vectors were embedded by a different model than the
    app now uses, so every read/write against it fails on dimension."""
    return RuntimeError(
        "Document store embedding mismatch: this store was created with "
        "a different embedding model, so its vectors cannot be read. "
        "Move the store folder aside (CHROMA_DB_PATH, default "
        "./chromadb_data) and restart the app, then re-upload your "
        f"documents. Original error: {e}"
    )


def _is_dimension_mismatch(e: Exception) -> bool:
    return "expecting embedding with dimension" in str(e)

class ChromaService:
    """Service for managing ChromaDB operations.

    NOTE: there is deliberately no class-level singleton here.
    get_chroma_service_instance() (below) caches only fully-initialized
    instances. Previously __new__ cached the instance and __init__ set
    `initialized = True` BEFORE setup ran, so a failed first init left a
    half-built instance behind: later calls returned it without retrying
    setup, and the document database stayed unavailable for the rest of
    the process even after the transient cause cleared. Now a failed
    construction raises before anything is cached, so the next call
    retries setup from scratch.
    """

    def __init__(self):
        self._setup_chroma()
    
    def _setup_chroma(self):
        """Setup ChromaDB client and collections."""
        try:
            # Get configuration
            chroma_path = os.environ.get('CHROMA_DB_PATH', './chromadb_data')
            
            # Ensure directory exists
            os.makedirs(chroma_path, exist_ok=True)
            
            # Initialize ChromaDB client (PersistentClient is the chromadb 1.x
            # API; the old duckdb+parquet Settings construction was removed
            # and raises on chromadb >= 1.0)
            self.client = chromadb.PersistentClient(path=chroma_path)
            logger.info(f"ChromaDB Client initialized at {chroma_path}")
            
            # Setup embedding function
            self._setup_embedding_function()
            
            # Get or create collections
            self.documents_collection = self.client.get_or_create_collection(
                name="documents",
                embedding_function=self.embedding_function,
                metadata={"description": "Document chunks for RAG"}
            )
            
            self.steps_collection = self.client.get_or_create_collection(
                name="steps",
                embedding_function=self.embedding_function,
                metadata={"description": "Task step embeddings"}
            )
            
            logger.info("ChromaDB initialized successfully")
            
        except Exception as e:
            logger.error(f"Error setting up ChromaDB: {str(e)}")
            raise
    
    def _setup_embedding_function(self):
        """Setup the embedding function for the vector store.

        Deliberately the local default (ONNX MiniLM) in all cases:

        - chromadb 1.x's GoogleGenerativeAiEmbeddingFunction cannot be
          constructed against the deprecated google-generativeai SDK — its
          genai.configure(client_options={"headers": ...}) raises
          "ClientOptions does not accept an option 'headers'" — and the
          model it was pointed at (models/embedding-001) is retired.
          The old code caught that throw and silently fell back, so the
          store's real embedding model was never the documented one.
        - The embedding function is part of a store's identity: vectors
          embedded by one model cannot be read by another (dimension
          mismatch). Letting the choice depend on whether a key happens
          to be set, or on library versions, strands existing stores.
          One local EF keeps every store created under chromadb 1.x
          readable — they already use this EF via the old fallback —
          and keeps ingest/query working offline. The Gemini key still
          powers answers through the LLM chain; it is no longer
          entangled with the store.
        """
        self.embedding_function = embedding_functions.DefaultEmbeddingFunction()
        logger.info("✅ Local default embedding function configured (deterministic for the store)")
    
    def store_document(self, content: str, metadata: Dict[str, Any]) -> str:
        """Store a document chunk in the vector database."""
        try:
            # Generate unique ID
            doc_id = f"doc_{len(self.documents_collection.get()['ids'])}"
            
            # Store in collection
            self.documents_collection.add(
                documents=[content],
                metadatas=[metadata],
                ids=[doc_id]
            )
            
            logger.info(f"Stored document chunk with ID: {doc_id}")
            return doc_id
            
        except Exception as e:
            logger.error(f"Error storing document: {str(e)}")
            if _is_dimension_mismatch(e):
                raise _store_mismatch_error(e) from e
            raise
    
    def store_step_embedding(self, step_id: str, content: str, metadata: Dict[str, Any]) -> str:
        """Store a step embedding in the vector database."""
        try:
            self.steps_collection.add(
                documents=[content],
                metadatas=[metadata],
                ids=[step_id]
            )
            
            logger.info(f"Stored step embedding with ID: {step_id}")
            return step_id
            
        except Exception as e:
            logger.error(f"Error storing step embedding: {str(e)}")
            raise
    
    def query_documents(self, query: str, n_results: int = 3, 
                       where: Optional[Dict] = None) -> Dict[str, Any]:
        """Query documents using vector similarity search."""
        try:
            results = self.documents_collection.query(
                query_texts=[query],
                n_results=n_results,
                where=where
            )
            
            logger.info(f"Query returned {len(results['documents'][0])} results")
            return results
            
        except Exception as e:
            logger.error(f"Error querying documents: {str(e)}")
            if _is_dimension_mismatch(e):
                raise _store_mismatch_error(e) from e
            return {'documents': [[]], 'metadatas': [[]], 'distances': [[]]}
    
    def query_steps(self, query: str, n_results: int = 3) -> Dict[str, Any]:
        """Query step embeddings using vector similarity search."""
        try:
            results = self.steps_collection.query(
                query_texts=[query],
                n_results=n_results
            )
            
            return results
            
        except Exception as e:
            logger.error(f"Error querying steps: {str(e)}")
            if _is_dimension_mismatch(e):
                raise _store_mismatch_error(e) from e
            return {'documents': [[]], 'metadatas': [[]], 'distances': [[]]}
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the collections."""
        try:
            doc_count = self.documents_collection.count()
            step_count = self.steps_collection.count()
            
            sources = set()
            if doc_count:
                for m in (self.documents_collection.get(include=['metadatas']).get('metadatas') or []):
                    if m and m.get('source'): sources.add(m['source'])
            return {
                'documents_count': doc_count,
                'chunks_indexed': doc_count,
                'documents_in_store': len(sources),
                'steps_count': step_count,
                'total_items': doc_count + step_count,
                'store_error': None,
            }
            
        except Exception as e:
            logger.error(f"Error getting collection stats: {str(e)}")
            return {'documents_count': 0, 'chunks_indexed': 0, 'documents_in_store': 0, 'steps_count': 0, 'total_items': 0, 'store_error': str(e)}
    
    def delete_document(self, doc_id: str) -> bool:
        """Delete a document from the collection."""
        try:
            self.documents_collection.delete(ids=[doc_id])
            logger.info(f"Deleted document with ID: {doc_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting document: {str(e)}")
            return False
    
    def reset_collections(self):
        """Reset all collections (use with caution)."""
        try:
            self.client.delete_collection("documents")
            self.client.delete_collection("steps")
            
            # Recreate collections
            self.documents_collection = self.client.get_or_create_collection(
                name="documents",
                embedding_function=self.embedding_function
            )
            
            self.steps_collection = self.client.get_or_create_collection(
                name="steps",
                embedding_function=self.embedding_function
            )
            
            logger.info("Collections reset successfully")
            
        except Exception as e:
            logger.error(f"Error resetting collections: {str(e)}")
            raise

# Singleton instance
_chroma_service_instance = None

def get_chroma_service_instance() -> ChromaService:
    """Get the singleton ChromaService instance."""
    global _chroma_service_instance
    if _chroma_service_instance is None:
        _chroma_service_instance = ChromaService()
    return _chroma_service_instance
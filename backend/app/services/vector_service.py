import os
import uuid
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from backend.app.core.config import settings
from backend.app.core.logging import logger

# Lazy load imports to ensure fast backend startup
_sentence_transformer_model = None
_qdrant_client = None

def get_embedding_model():
    global _sentence_transformer_model
    if _sentence_transformer_model is None:
        if settings.EMBEDDING_PROVIDER == "gemini":
            try:
                from langchain_google_genai import GoogleGenerativeAIEmbeddings
                logger.info("Initializing Google Gemini Embeddings (models/gemini-embedding-001)...")
                _sentence_transformer_model = GoogleGenerativeAIEmbeddings(
                    model="models/gemini-embedding-001",
                    google_api_key=settings.GEMINI_API_KEY
                )
                logger.info("Google Gemini Embeddings initialized successfully.")
            except Exception as e:
                logger.error(f"Failed to load Google Gemini Embeddings: {str(e)}. Using mock embeddings.")
                _sentence_transformer_model = "mock"
        elif settings.EMBEDDING_PROVIDER == "local":
            try:
                from sentence_transformers import SentenceTransformer
                logger.info(f"Loading local embedding model: {settings.EMBEDDING_MODEL_NAME}...")
                _sentence_transformer_model = SentenceTransformer(settings.EMBEDDING_MODEL_NAME)
                logger.info("Local embedding model loaded successfully.")
            except Exception as e:
                logger.error(f"Failed to load sentence-transformers: {str(e)}. Using mock embeddings.")
                _sentence_transformer_model = "mock"
        else:
            _sentence_transformer_model = "mock"
    return _sentence_transformer_model

class VectorService:
    def __init__(self):
        self.db_type = settings.VECTOR_DB_TYPE
        self.collection_name = "enterprise_knowledge"
        self._init_db()

    def _init_db(self):
        global _qdrant_client
        if self.db_type == "qdrant":
            try:
                from qdrant_client import QdrantClient
                from qdrant_client.models import Distance, VectorParams
                
                is_http = settings.QDRANT_URL.startswith("http") if settings.QDRANT_URL else False
                _qdrant_client = QdrantClient(
                    url=settings.QDRANT_URL if is_http else None,
                    location=settings.QDRANT_URL if settings.QDRANT_URL == ":memory:" else None,
                    path=settings.QDRANT_URL if (settings.QDRANT_URL and not is_http and settings.QDRANT_URL != ":memory:") else None,
                    api_key=settings.QDRANT_API_KEY if settings.QDRANT_API_KEY else None
                )
                
                # Check if collection exists, if not create it
                collections = _qdrant_client.get_collections().collections
                exists = any(c.name == self.collection_name for c in collections)
                
                dim = len(self._embed_text("test"))
                
                if exists:
                    # Get existing collection info to verify size
                    coll_info = _qdrant_client.get_collection(self.collection_name)
                    existing_dim = coll_info.config.params.vectors.size
                    if existing_dim != dim:
                        logger.info(f"Dimension mismatch (existing: {existing_dim}, new: {dim}). Recreating Qdrant collection...")
                        _qdrant_client.delete_collection(self.collection_name)
                        exists = False
                
                if not exists:
                    _qdrant_client.create_collection(
                        collection_name=self.collection_name,
                        vectors_config=VectorParams(size=dim, distance=Distance.COSINE)
                    )
                    logger.info(f"Created Qdrant collection: {self.collection_name} (dimensions: {dim})")
            except Exception as e:
                logger.error(f"Failed to initialize Qdrant: {str(e)}. Falling back to FAISS/Local memory.")
                self.db_type = "faiss"
                self._faiss_index = {}
        
        if self.db_type == "faiss":
            logger.info("Initializing in-memory vector storage (FAISS-equivalent local backup)...")
            self._faiss_index = {} # Maps doc_id -> list of chunks with vectors

    def _embed_text(self, text: str) -> List[float]:
        """Generate embedding vector for a string."""
        model = get_embedding_model()
        if model == "mock":
            # Generate a stable mock vector based on string hash
            h = hash(text)
            np.random.seed(abs(h) % (2**32))
            return np.random.rand(3072).tolist() # matching gemini-embedding-001 dim
        else:
            if hasattr(model, "embed_query"):
                return model.embed_query(text)
            return model.encode(text).tolist()

    def _embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of strings."""
        if not texts:
            return []
        model = get_embedding_model()
        if model == "mock":
            return [self._embed_text(t) for t in texts]
        else:
            if hasattr(model, "embed_documents"):
                return model.embed_documents(texts)
            return model.encode(texts).tolist()

    def add_documents(self, document_id: str, document_name: str, chunks: List[Dict[str, Any]]) -> None:
        """
        Embed and insert document chunks.
        chunks: List of {"text": str, "page": int}
        """
        if not chunks:
            return
        
        texts = [chunk["text"] for chunk in chunks]
        embeddings = self._embed_batch(texts)
        
        if self.db_type == "qdrant":
            global _qdrant_client
            from qdrant_client.models import PointStruct
            
            points = []
            for i, (chunk, vector) in enumerate(zip(chunks, embeddings)):
                points.append(
                    PointStruct(
                        id=str(uuid.uuid4()),
                        vector=vector,
                        payload={
                            "document_id": document_id,
                            "document_name": document_name,
                            "page_number": chunk["page"],
                            "text_chunk": chunk["text"]
                        }
                    )
                )
            
            _qdrant_client.upsert(
                collection_name=self.collection_name,
                points=points
            )
            logger.info(f"Upserted {len(points)} chunks into Qdrant for document {document_name} ({document_id})")
        else:
            # Local memory/FAISS fallback
            if document_id not in self._faiss_index:
                self._faiss_index[document_id] = []
            
            for chunk, vector in zip(chunks, embeddings):
                self._faiss_index[document_id].append({
                    "vector": vector,
                    "document_id": document_id,
                    "document_name": document_name,
                    "page_number": chunk["page"],
                    "text_chunk": chunk["text"]
                })
            logger.info(f"Added {len(chunks)} chunks to local storage backup for document {document_name}")

    def delete_document(self, document_id: str) -> None:
        """Delete all vectors related to a document ID."""
        if self.db_type == "qdrant":
            global _qdrant_client
            from qdrant_client.models import Filter, FieldCondition, MatchValue
            
            _qdrant_client.delete(
                collection_name=self.collection_name,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=document_id)
                        )
                    ]
                )
            )
            logger.info(f"Deleted vectors in Qdrant for document ID: {document_id}")
        else:
            if document_id in self._faiss_index:
                del self._faiss_index[document_id]
                logger.info(f"Deleted local storage vectors for document ID: {document_id}")

    def search(self, query: str, limit: int = 5, category_filter: Optional[str] = None, document_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        Search for matches given a query string.
        Returns a list of dicts: [{"document_id": str, "document_name": str, "page_number": int, "text_chunk": str, "score": float}]
        """
        query_vector = self._embed_text(query)
        results = []
        
        if self.db_type == "qdrant":
            global _qdrant_client
            from qdrant_client.models import Filter, FieldCondition, MatchValue
            
            must_filters = []
            if document_ids:
                # Add filter to search only specific documents
                # Since Qdrant match doesn't support list directly, we use MatchValue or MatchAny
                from qdrant_client.models import MatchAny
                must_filters.append(
                    FieldCondition(
                        key="document_id",
                        match=MatchAny(any=document_ids)
                    )
                )
            
            qdrant_filter = Filter(must=must_filters) if must_filters else None
            
            query_results = _qdrant_client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                query_filter=qdrant_filter,
                limit=limit
            )
            
            for hit in query_results.points:
                results.append({
                    "document_id": hit.payload.get("document_id"),
                    "document_name": hit.payload.get("document_name"),
                    "page_number": hit.payload.get("page_number"),
                    "text_chunk": hit.payload.get("text_chunk"),
                    "score": hit.score
                })
        else:
            # Local memory/FAISS fallback search
            all_points = []
            for doc_id, points in self._faiss_index.items():
                if document_ids and doc_id not in document_ids:
                    continue
                all_points.extend(points)
            
            if not all_points:
                return []
            
            # Compute cosine similarity
            q_vec = np.array(query_vector)
            q_norm = np.linalg.norm(q_vec)
            
            scored_points = []
            for pt in all_points:
                pt_vec = np.array(pt["vector"])
                pt_norm = np.linalg.norm(pt_vec)
                if q_norm == 0 or pt_norm == 0:
                    similarity = 0.0
                else:
                    similarity = float(np.dot(q_vec, pt_vec) / (q_norm * pt_norm))
                
                scored_points.append({
                    "document_id": pt["document_id"],
                    "document_name": pt["document_name"],
                    "page_number": pt["page_number"],
                    "text_chunk": pt["text_chunk"],
                    "score": similarity
                })
            
            # Sort by score descending
            scored_points.sort(key=lambda x: x["score"], reverse=True)
            results = scored_points[:limit]
            
        return results

# Singleton instance
vector_service = VectorService()

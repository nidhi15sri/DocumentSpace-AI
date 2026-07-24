import hashlib
from typing import List, Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session
from backend.app.models.document import Document
from backend.app.services.vector_service import vector_service
from backend.app.core.logging import logger

class DuplicateDetector:
    @staticmethod
    def calculate_checksum(file_bytes: bytes) -> str:
        """Calculates the SHA-256 checksum of file bytes."""
        sha256 = hashlib.sha256()
        sha256.update(file_bytes)
        return sha256.hexdigest()

    @staticmethod
    def check_exact_duplicate(db: Session, checksum: str) -> Optional[Document]:
        """Checks if a file with the exact same checksum already exists in the database."""
        return db.query(Document).filter(
            Document.checksum == checksum,
            Document.is_deleted == False
        ).first()

    @staticmethod
    def check_near_duplicates(
        first_chunk_text: str,
        current_doc_id: Optional[str] = None,
        threshold: float = 0.95
    ) -> List[Dict[str, Any]]:
        """
        Uses semantic search to find existing chunks with very high similarity (> 0.95).
        Returns list of matching documents with their matching details.
        """
        if not first_chunk_text or len(first_chunk_text.strip()) < 50:
            return []
        
        try:
            # Query top 5 matches in the vector store
            matches = vector_service.search(query=first_chunk_text, limit=5)
            
            seen_docs = {}
            for match in matches:
                doc_id = match["document_id"]
                score = match["score"]
                
                # Skip the document itself if we are re-indexing/updating versions
                if current_doc_id and doc_id == current_doc_id:
                    continue
                
                if score >= threshold:
                    if doc_id not in seen_docs or score > seen_docs[doc_id]["score"]:
                        seen_docs[doc_id] = {
                            "document_id": doc_id,
                            "document_name": match["document_name"],
                            "similarity_score": round(score, 3),
                            "matching_snippet": match["text_chunk"][:150] + "..."
                        }
            
            return list(seen_docs.values())
        except Exception as e:
            logger.error(f"Error checking near duplicates: {str(e)}")
            return []

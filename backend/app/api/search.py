from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.schemas.search import SearchQuery, SearchResponse, SearchResult
from backend.app.services.auth_service import get_current_user
from backend.app.services.vector_service import vector_service
from backend.app.models.user import User
from backend.app.models.audit import SearchAnalytics, AuditLog

router = APIRouter(prefix="/search", tags=["Search"])

@router.post("", response_model=SearchResponse)
def semantic_search(
    query_in: SearchQuery,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Performs semantic vector similarity search against the document index.
    Restricts search to active (non-soft-deleted) items and records analytics queries.
    """
    if not query_in.query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Search query cannot be empty."
        )

    try:
        # 1. Fetch matching chunks from vector database
        matches = vector_service.search(
            query=query_in.query,
            limit=query_in.limit or 5
        )
        
        # 2. Filter results if category filter is set
        results = []
        for hit in matches:
            # Look up document to ensure it's not soft deleted
            from backend.app.models.document import Document
            doc = db.query(Document).filter(
                Document.id == hit["document_id"],
                Document.is_deleted == False
            ).first()
            
            if not doc:
                continue
                
            if query_in.category and doc.category.lower() != query_in.category.lower():
                continue
                
            results.append(
                SearchResult(
                    document_id=hit["document_id"],
                    document_name=hit["document_name"],
                    page_number=hit["page_number"],
                    text_chunk=hit["text_chunk"],
                    score=round(hit["score"], 3)
                )
            )

        # 3. Save Search Query to Analytics database
        analytics = SearchAnalytics(
            query=query_in.query,
            user_id=current_user.id,
            results_count=len(results)
        )
        db.add(analytics)
        
        # 4. Save Audit Log
        audit = AuditLog(
            user_id=current_user.id,
            action="SEARCH",
            details=f"Performed semantic search for query: '{query_in.query}' (results found: {len(results)})",
            ip_address=None
        )
        db.add(audit)
        db.commit()

        return SearchResponse(
            query=query_in.query,
            results=results
        )

    except Exception as e:
        db.rollback()
        from backend.app.core.logging import logger
        logger.error(f"Error performing semantic search: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Semantic search process failed: {str(e)}"
        )

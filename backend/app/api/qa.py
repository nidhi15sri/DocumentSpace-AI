from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.schemas.qa import QARequest, QAResponse
from backend.app.services.auth_service import get_current_user
from backend.app.services.rag_service import RAGService
from backend.app.models.user import User
from backend.app.models.audit import AuditLog

router = APIRouter(prefix="/qa", tags=["Question Answering"])

@router.post("", response_model=QAResponse)
def ask_question(
    request: QARequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Executes the Retrieval-Augmented Generation (RAG) QA flow.
    Feeds semantic snippets to the LLM to get a cited, score-evaluated response.
    """
    if not request.query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question query cannot be empty."
        )

    try:
        # Perform QA answering using RAG service
        response = RAGService.answer_question(
            query=request.query,
            history=request.history,
            provider=request.provider,
            model_name=request.model_name
        )
        
        # Log audit action
        audit = AuditLog(
            user_id=current_user.id,
            action="RAG_QA",
            details=f"Asked question: '{request.query[:100]}...' (Confidence: {response.confidence_score})",
            ip_address=None
        )
        db.add(audit)
        db.commit()

        return response
    except Exception as e:
        db.rollback()
        from backend.app.core.logging import logger
        logger.error(f"Error in RAG QA route execution: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to resolve RAG QA response: {str(e)}"
        )

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Dict, Any, List
from backend.app.core.database import get_db
from backend.app.schemas.dashboard import DashboardStatsResponse, DuplicateGroup, UploadTimelineEntry, SearchFrequencyEntry, ActivityLogEntry
from backend.app.services.auth_service import get_current_user
from backend.app.models.user import User
from backend.app.models.document import Document
from backend.app.models.audit import AuditLog, SearchAnalytics

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

@router.get("/stats", response_model=DashboardStatsResponse)
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Aggregates statistical measurements across document collections,
    audit records, duplicate groups, and search frequencies.
    """
    # 1. Total Documents
    total_docs = db.query(Document).filter(Document.is_deleted == False).count()

    # 2. Category Distribution
    categories_data = db.query(
        Document.category, func.count(Document.id)
    ).filter(Document.is_deleted == False).group_by(Document.category).all()
    
    category_distribution = {cat: count for cat, count in categories_data}
    if not category_distribution:
        category_distribution = {"Unknown": 0}

    # 3. Storage Usage
    storage_sum = db.query(func.sum(Document.size_bytes)).filter(Document.is_deleted == False).scalar() or 0

    # 4. Duplicate files detection
    # Group by checksum to find groups with count > 1
    dup_checksums = db.query(Document.checksum).filter(
        Document.is_deleted == False
    ).group_by(Document.checksum).having(func.count(Document.checksum) > 1).all()
    
    duplicate_groups = []
    total_duplicates_count = 0
    
    for (chk,) in dup_checksums:
        dup_files = db.query(Document).filter(
            Document.checksum == chk,
            Document.is_deleted == False
        ).all()
        
        files_payload = []
        for doc in dup_files:
            files_payload.append({
                "id": doc.id,
                "name": doc.name,
                "size_bytes": doc.size_bytes,
                "category": doc.category,
                "created_at": doc.created_at.isoformat()
            })
            total_duplicates_count += 1
            
        duplicate_groups.append(
            DuplicateGroup(
                checksum=chk,
                files=files_payload
            )
        )

    # 5. Upload History Timeline (last 7 days count)
    # Generate dates for last 7 days
    today = datetime.utcnow().date()
    timeline = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        day_str = day.strftime("%Y-%m-%d")
        
        # Query count for this day
        count = db.query(Document).filter(
            Document.is_deleted == False,
            func.date(Document.created_at) == day
        ).count()
        
        timeline.append(
            UploadTimelineEntry(
                date=day_str,
                count=count
            )
        )

    # 6. Most Searched Topics
    searches = db.query(
        SearchAnalytics.query, func.count(SearchAnalytics.id).label("freq")
    ).group_by(SearchAnalytics.query).order_by(func.count(SearchAnalytics.id).desc()).limit(10).all()
    
    most_searched = [
        SearchFrequencyEntry(query=q, count=cnt) for q, cnt in searches
    ]

    # 7. Recent Activity Audit Logs (last 15 items)
    activities = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(15).all()
    recent_activity = []
    
    for act in activities:
        # Resolve email
        email_str = "System"
        if act.user_id:
            user_ref = db.query(User).filter(User.id == act.user_id).first()
            if user_ref:
                email_str = user_ref.email
                
        recent_activity.append(
            ActivityLogEntry(
                id=act.id,
                email=email_str,
                action=act.action,
                details=act.details,
                created_at=act.created_at
            )
        )

    return DashboardStatsResponse(
        total_documents=total_docs,
        category_distribution=category_distribution,
        storage_usage_bytes=storage_sum,
        total_duplicates_count=total_duplicates_count,
        duplicate_groups=duplicate_groups,
        upload_history=timeline,
        most_searched_topics=most_searched,
        recent_activity=recent_activity
    )

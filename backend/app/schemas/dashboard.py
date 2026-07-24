from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime

class DuplicateGroup(BaseModel):
    checksum: str
    files: List[Dict[str, Any]] # e.g. [{"id": "...", "name": "...", "size_bytes": 100}]

class UploadTimelineEntry(BaseModel):
    date: str
    count: int

class SearchFrequencyEntry(BaseModel):
    query: str
    count: int

class ActivityLogEntry(BaseModel):
    id: str
    email: Optional[str] = None
    action: str
    details: Optional[str] = None
    created_at: datetime

class DashboardStatsResponse(BaseModel):
    total_documents: int
    category_distribution: Dict[str, int]
    storage_usage_bytes: int
    total_duplicates_count: int
    duplicate_groups: List[DuplicateGroup]
    upload_history: List[UploadTimelineEntry]
    most_searched_topics: List[SearchFrequencyEntry]
    recent_activity: List[ActivityLogEntry]

from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List
from backend.app.models.document import CategoryStatus

class DocumentVersionResponse(BaseModel):
    id: str
    document_id: str
    version: int
    file_path: str
    change_summary: Optional[str] = None
    created_by: str
    created_at: datetime

    class Config:
        from_attributes = True

class DocumentResponse(BaseModel):
    id: str
    name: str
    file_path: str
    mime_type: str
    size_bytes: int
    category: str
    category_status: CategoryStatus
    checksum: str
    version: int
    is_deleted: bool
    created_by: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class DocumentDetailResponse(DocumentResponse):
    versions: List[DocumentVersionResponse] = []

class CategoryUpdate(BaseModel):
    category: str
    category_status: Optional[CategoryStatus] = CategoryStatus.APPROVED

class CompareVersionsResponse(BaseModel):
    doc_id: str
    v1: int
    v2: int
    v1_name: str
    v2_name: str
    diff_summary: str
    text_diff: str

from pydantic import BaseModel
from typing import Optional, List

class SearchQuery(BaseModel):
    query: str
    limit: Optional[int] = 5
    category: Optional[str] = None

class SearchResult(BaseModel):
    document_id: str
    document_name: str
    page_number: int
    text_chunk: str
    score: float

class SearchResponse(BaseModel):
    query: str
    results: List[SearchResult]

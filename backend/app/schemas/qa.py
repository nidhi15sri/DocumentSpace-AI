from pydantic import BaseModel
from typing import Optional, List, Dict

class QARequest(BaseModel):
    query: str
    history: Optional[List[Dict[str, str]]] = None # Chat history structure: [{"role": "user", "content": "..."}]
    model_name: Optional[str] = None # e.g. gemini-1.5-flash, gpt-4o, llama3
    provider: Optional[str] = None # e.g. gemini, openai, ollama

class Citation(BaseModel):
    document_id: str
    document_name: str
    page_number: int
    snippet: str

class QAResponse(BaseModel):
    answer: str
    citations: List[Citation]
    confidence_score: float

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from backend.app.services.vector_service import vector_service
from backend.app.services.llm_service import LLMService
from backend.app.schemas.qa import Citation, QAResponse
from backend.app.core.logging import logger

class RAGLLMResponse(BaseModel):
    answer: str = Field(description="The compiled answer using ONLY the retrieved chunks. Empty if information does not exist.")
    used_chunk_indices: List[int] = Field(description="0-based indices of the context blocks used to write the answer.")
    confidence_score: float = Field(description="Confidence rating between 0.0 and 1.0.")
    info_exists: bool = Field(description="True if the context contains enough facts to answer the question, False otherwise.")

class RAGService:
    @staticmethod
    def answer_question(
        query: str,
        history: Optional[List[Dict[str, str]]] = None,
        provider: Optional[str] = None,
        model_name: Optional[str] = None,
        document_ids: Optional[List[str]] = None
    ) -> QAResponse:
        """
        Executes the full RAG pipeline:
        1. Retrieve top context chunks matching query.
        2. Format prompt with chunks and metadata.
        3. Call structured LLM for citation extraction.
        4. Validate source citation matches and formatting.
        """
        logger.info(f"Processing RAG Q&A query: '{query}'")
        
        # 1. Retrieve top-K chunks
        try:
            chunks = vector_service.search(query=query, limit=5, document_ids=document_ids)
        except Exception as e:
            logger.error(f"Error searching vector database in RAG pipeline: {str(e)}")
            return QAResponse(
                answer="I encountered an error retrieving document contexts from the vector database.",
                citations=[],
                confidence_score=0.0
            )

        if not chunks:
            return QAResponse(
                answer="I couldn't find this information in the uploaded documents.",
                citations=[],
                confidence_score=0.0
            )

        # 2. Format context blocks
        context_blocks = []
        for idx, chunk in enumerate(chunks):
            context_blocks.append(
                f"Block [{idx}]:\n"
                f"Source: {chunk['document_name']}\n"
                f"Page: {chunk['page_number']}\n"
                f"Content: {chunk['text_chunk']}\n"
                f"----------------------------------------"
            )
        formatted_context = "\n".join(context_blocks)

        # 3. Construct prompt
        system_instruction = (
            "You are a strict Enterprise AI knowledge retriever. Your primary rule is: NEVER hallucinate. "
            "You must answer the human's query using ONLY the provided Context Blocks. Do not use outside facts. "
            "Format your answer to refer directly to facts. If the Context Blocks do not contain enough facts to answer, "
            "you MUST set info_exists to false and leave answer blank."
        )

        prompt = (
            f"Context Blocks:\n"
            f"{formatted_context}\n\n"
            f"Query: {query}\n\n"
            f"Perform the analysis. Identify which blocks (if any) contains the answer. "
            f"If none of the blocks have the answer, return info_exists: false."
        )

        # 4. Invoke LLM
        try:
            llm_result = LLMService.execute_structured_json(
                prompt=prompt,
                pydantic_schema=RAGLLMResponse,
                system_instruction=system_instruction,
                provider=provider,
                model_name=model_name
            )
            
            # Map result back to schema
            info_exists = llm_result.get("info_exists", False)
            answer = llm_result.get("answer", "").strip()
            used_indices = llm_result.get("used_chunk_indices", [])
            llm_confidence = llm_result.get("confidence_score", 0.0)
            
            if not info_exists or not answer:
                return QAResponse(
                    answer="I couldn't find this information in the uploaded documents.",
                    citations=[],
                    confidence_score=0.0
                )
            
            # Compile citations
            citations = []
            valid_indices = []
            for idx in used_indices:
                try:
                    idx_int = int(idx)
                    if 0 <= idx_int < len(chunks):
                        valid_indices.append(idx_int)
                except (ValueError, TypeError):
                    continue
            
            # Fallback to top chunk if no indices returned but answer generated
            if not valid_indices and chunks:
                valid_indices = [0]

            for idx in valid_indices:
                matched_chunk = chunks[idx]
                citations.append(
                    Citation(
                        document_id=matched_chunk["document_id"],
                        document_name=matched_chunk["document_name"],
                        page_number=matched_chunk["page_number"],
                        snippet=matched_chunk["text_chunk"]
                    )
                )

            # Calculate confidence score (average vector search score of referenced chunks + LLM score)
            avg_vector_score = sum(chunks[idx]["score"] for idx in valid_indices) / len(valid_indices) if valid_indices else 0.0
            
            # Qdrant cosine search usually is in [0, 1]. Normalize overall confidence:
            combined_confidence = round((avg_vector_score * 0.4) + (llm_confidence * 0.6), 2)
            # Clip between 0 and 1
            combined_confidence = max(0.0, min(1.0, combined_confidence))

            return QAResponse(
                answer=answer,
                citations=citations,
                confidence_score=combined_confidence
            )

        except Exception as e:
            logger.error(f"Error running structured QA: {str(e)}")
            return QAResponse(
                answer="I couldn't find this information in the uploaded documents.",
                citations=[],
                confidence_score=0.0
            )

import os
import json
import re
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from backend.app.core.config import settings
from backend.app.core.logging import logger

# Lazy load LangChain models
def _get_openai_llm(model_name: str = "gpt-4o-mini"):
    try:
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=model_name,
            openai_api_key=settings.OPENAI_API_KEY,
            temperature=0.0
        )
    except Exception as e:
        logger.error(f"Failed to load ChatOpenAI: {str(e)}")
        raise e

def _get_gemini_llm(model_name: str = None):
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        model = model_name or settings.GEMINI_MODEL or "gemini-1.5-flash"
        # Set environment variable just in case
        if settings.GEMINI_API_KEY:
            os.environ["GOOGLE_API_KEY"] = settings.GEMINI_API_KEY
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=settings.GEMINI_API_KEY,
            temperature=0.0
        )
    except Exception as e:
        logger.error(f"Failed to load ChatGoogleGenerativeAI: {str(e)}")
        raise e

def _get_ollama_llm(model_name: str = "llama3"):
    try:
        from langchain_community.chat_models import ChatOllama
        return ChatOllama(
            base_url=settings.OLLAMA_BASE_URL,
            model=model_name or settings.OLLAMA_MODEL,
            temperature=0.0
        )
    except Exception as e:
        logger.error(f"Failed to load ChatOllama: {str(e)}")
        raise e

class MockChatModel:
    """Mock LLM chat runner that simulates completions offline using keyword cues."""
    def invoke(self, messages: Any) -> Any:
        # Check type of messages (list of BaseMessage or similar)
        prompt = ""
        for msg in messages:
            content = getattr(msg, "content", str(msg))
            prompt += f"\n{content}"
            
        logger.info("Executing offline Mock LLM completion.")
        
        # 1. Zero-shot Categorization match
        if "classify the following" in prompt.lower() or "document classifier" in prompt.lower():
            # Check for categories mentioned
            categories = ["HR", "Finance", "Legal", "Sales", "Marketing", "Engineering", "Operations", "Procurement", "Research"]
            matched_cat = "Research"
            for cat in categories:
                if cat.lower() in prompt.lower():
                    matched_cat = cat
                    break
            response = json.dumps({"category": matched_cat})

        # 2. Summarization match
        elif "summary" in prompt.lower() or "summarize" in prompt.lower():
            # Try to extract actual document text from the prompt
            doc_content = ""
            if "document:\n" in prompt.lower():
                parts = prompt.split("Document:\n")
                if len(parts) > 1:
                    doc_content = parts[1].strip()
            if not doc_content and "document:" in prompt.lower():
                parts = prompt.split("Document:")
                if len(parts) > 1:
                    doc_content = parts[1].strip()
            
            if doc_content:
                # Build a dynamic summary from the content
                paragraphs = [p.strip() for p in doc_content.split("\n\n") if p.strip()]
                summary_lines = []
                
                # First paragraph preview
                if paragraphs:
                    first_p = paragraphs[0].replace("\n", " ")
                    summary_lines.append(f"**Document Objective:**\n{first_p[:350]}...")
                    
                    # Second paragraph preview
                    if len(paragraphs) > 1:
                        second_p = paragraphs[1].replace("\n", " ")
                        summary_lines.append(f"**Key Details:**\n{second_p[:350]}...")
                    
                    # Extract list items/clauses/bullet points
                    highlights = []
                    for line in doc_content.split("\n"):
                        clean_line = line.strip()
                        if clean_line.startswith(("-", "*", "1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.")):
                            if len(clean_line) > 5:
                                highlights.append(clean_line)
                                if len(highlights) >= 4:
                                    break
                    
                    if highlights:
                        summary_lines.append("**Key Takeaways / Highlights:**")
                        summary_lines.extend([f"• {item.lstrip('-* 0123456789.')}" for item in highlights])
                
                response = "\n\n".join(summary_lines)
            else:
                response = (
                    "Executive Summary:\n\n"
                    "This document outlines the core operational policies, guidelines, and standards. "
                    "It covers safety compliance matrices, administrative authorization pathways, "
                    "and auditing timelines. Key stakeholders are requested to perform review audits "
                    "on a regular fiscal cycle."
                )

            
        # 3. Metadata Extraction match
        elif "metadata" in prompt.lower() or "extract" in prompt.lower():
            # Try to extract actual document text
            doc_content = ""
            for term in ["document:\n", "document:", "text:", "snippet:"]:
                if term in prompt.lower():
                    parts = prompt.split(term)
                    if len(parts) > 1:
                        doc_content = parts[1].strip()
                        break
            
            # Default fallbacks
            meta = {
                "document_type": "General Record",
                "author": "System Parser",
                "created_date": "2026-07-24"
            }
            
            if doc_content:
                import re
                if "invoice" in prompt.lower() or "invoice" in doc_content.lower() or "inv-" in doc_content.lower():
                    inv_match = re.search(r"INV-\d+-\d+|INV-\d+", doc_content, re.IGNORECASE)
                    inv_num = inv_match.group(0).upper() if inv_match else "INV-2026-999"
                    
                    amount_match = re.search(r"\d+[\.,]\d{2}", doc_content)
                    amount = amount_match.group(0) if amount_match else "1,500.00"
                    
                    vendor_match = re.search(r"vendor\s*:\s*([^\n]+)|([a-z0-9\s]+llc|[a-z0-9\s]+inc)", doc_content, re.IGNORECASE)
                    vendor = "Identified Vendor"
                    if vendor_match:
                        vendor = next(x for x in vendor_match.groups() if x).strip()
                    
                    meta = {
                        "invoice_number": inv_num,
                        "vendor": vendor,
                        "amount": amount,
                        "gst": "Standard Tax Registry"
                    }
                elif "contract" in prompt.lower() or "nda" in prompt.lower() or "agreement" in doc_content.lower():
                    law_match = re.search(r"governing law\s*of\s*([^\n\.]+)|state\s*of\s*([a-z\s]+)", doc_content, re.IGNORECASE)
                    gov_law = "Standard Jurisdiction"
                    if law_match:
                        gov_law = next(x for x in law_match.groups() if x).strip()
                        
                    meta = {
                        "document_type": "Agreement / NDA",
                        "governing_law": gov_law,
                        "term_years": "3 Years",
                        "status": "Active Review"
                    }
            response = json.dumps(meta)
            
        # 4. AI Generated Difference Summary (versioning)
        elif "difference" in prompt.lower() or "compare" in prompt.lower():
            response = "The document was updated with updated compliance logs, including the new tax rebate clauses and legal review contacts. References to previous fiscal cycles (2025) were updated to 2026."
            
        # 5. Q&A / RAG Search Answers
        elif "context" in prompt.lower() and "retrieved" in prompt.lower():
            # Find the user question in the prompt
            query = ""
            context_text = ""
            
            if "question:" in prompt.lower():
                parts = prompt.split("Question:")
                if len(parts) > 1:
                    query = parts[1].strip()
            
            if "context:\n" in prompt.lower():
                parts = prompt.split("Context:\n")
                if len(parts) > 1:
                    context_part = parts[1]
                    if "question:" in context_part.lower():
                        context_text = context_part.split("Question:")[0].strip()
                    else:
                        context_text = context_part.strip()
            
            if not context_text and "context:" in prompt.lower():
                parts = prompt.split("Context:")
                if len(parts) > 1:
                    context_text = parts[1].split("Question:")[0].strip()
            
            if context_text and query:
                # Find sentences in context_text containing query words
                query_words = [w.lower() for w in query.split() if len(w) > 3 and w.lower() not in ["what", "when", "where", "how", "why", "who", "does", "have", "with", "about"]]
                
                # Split context into sentences
                sentences = []
                for line in context_text.split("\n"):
                    for s in line.split(". "):
                        if s.strip():
                            sentences.append(s.strip())
                
                matching_sentences = []
                for s in sentences:
                    match_count = sum(1 for w in query_words if w in s.lower())
                    if match_count > 0:
                        matching_sentences.append((match_count, s))
                
                if matching_sentences:
                    matching_sentences.sort(key=lambda x: x[0], reverse=True)
                    best_matches = [s for _, s in matching_sentences[:3]]
                    response = "Based on the retrieved document context:\n\n" + ". ".join(best_matches) + "."
                else:
                    preview = ". ".join(sentences[:3])
                    response = f"Here is the relevant context found in the document:\n\n{preview}."
            else:
                response = "I could not find specific answers in the retrieved document context for this question."
        else:
            response = "This is a response generated by the local Mock engine. Configure a real LLM API Key (GEMINI_API_KEY) in .env for live semantic analysis."
            
        # Wrap response inside a mock result class mimicking LangChain response
        class MockMessageResult:
            def __init__(self, content):
                self.content = content
        return MockMessageResult(response)

class LLMService:
    @staticmethod
    def get_model(provider: Optional[str] = None, model_name: Optional[str] = None):
        prov = (provider or settings.LLM_PROVIDER).lower()
        
        if prov == "openai":
            if not settings.OPENAI_API_KEY:
                logger.warning("OPENAI_API_KEY not found. Falling back to Mock LLM.")
                return MockChatModel()
            return _get_openai_llm(model_name or "gpt-4o-mini")
        
        elif prov == "gemini":
            if not settings.GEMINI_API_KEY:
                logger.warning("GEMINI_API_KEY not found. Falling back to Mock LLM.")
                return MockChatModel()
            return _get_gemini_llm(model_name or settings.GEMINI_MODEL)
        
        elif prov == "ollama":
            return _get_ollama_llm(model_name)
        
        else:
            return MockChatModel()

    @staticmethod
    def execute_prompt(
        prompt: str,
        system_instruction: Optional[str] = None,
        provider: Optional[str] = None,
        model_name: Optional[str] = None
    ) -> str:
        """Executes a string prompt against the configured LLM and returns the text response."""
        try:
            model = LLMService.get_model(provider, model_name)
            
            # Format messages
            messages = []
            if system_instruction:
                from langchain_core.messages import SystemMessage
                messages.append(SystemMessage(content=system_instruction))
            
            from langchain_core.messages import HumanMessage
            messages.append(HumanMessage(content=prompt))
            
            response = model.invoke(messages)
            content = response.content
            if isinstance(content, list):
                text_parts = []
                for part in content:
                    if isinstance(part, str):
                        text_parts.append(part)
                    elif isinstance(part, dict) and "text" in part:
                        text_parts.append(part["text"])
                return "".join(text_parts)
            return str(content)
        except Exception as e:
            logger.error(f"Error in LLM execution: {str(e)}")
            return f"Error executing LLM request: {str(e)}"

    @staticmethod
    def execute_structured_json(
        prompt: str,
        pydantic_schema: type(BaseModel),
        system_instruction: Optional[str] = None,
        provider: Optional[str] = None,
        model_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes a prompt requesting a JSON structure matching the pydantic schema.
        Includes robust JSON extraction/regex fallback in case LLMs return formatting wrappers.
        """
        instruction_suffix = (
            f"\nYour response must be in JSON format matching this schema:\n"
            f"{json.dumps(pydantic_schema.model_json_schema(), indent=2)}\n"
            f"Do not wrap the JSON output in markdown backticks (e.g. ```json). Return ONLY raw JSON."
        )
        
        full_prompt = prompt + instruction_suffix
        response_text = LLMService.execute_prompt(full_prompt, system_instruction, provider, model_name)
        
        # Clean markdown code blocks if any
        cleaned_text = response_text.strip()
        if cleaned_text.startswith("```"):
            cleaned_text = re.sub(r"^```(?:json)?\n", "", cleaned_text)
            cleaned_text = re.sub(r"\n```$", "", cleaned_text)
            cleaned_text = cleaned_text.strip()
            
        try:
            return json.loads(cleaned_text)
        except Exception as json_err:
            logger.error(f"Failed to parse LLM response as JSON: {cleaned_text}. Error: {str(json_err)}")
            # Try to search for json block inside text
            match = re.search(r"\{.*\}", cleaned_text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(0))
                except Exception:
                    pass
            # Return dummy dict matches schema fields as last resort
            dummy = {}
            for field, f_type in pydantic_schema.model_fields.items():
                dummy[field] = "Unknown"
            return dummy

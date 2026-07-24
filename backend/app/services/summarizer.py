from typing import Optional
from backend.app.services.llm_service import LLMService
from backend.app.core.logging import logger

class Summarizer:
    @staticmethod
    def generate_summary(
        document_text: str,
        summary_type: str = "general",
        focus_query: Optional[str] = None
    ) -> str:
        """
        Generates document summaries based on type: general, detailed, section, or focused.
        For focused summaries, filters on keywords or natural language parameters.
        """
        if not document_text or not document_text.strip():
            return "No text content found to summarize."
        
        # Trim text to prevent token overflow in standard setups (take first 8000 words ~10-12 pages)
        words = document_text.split()
        trimmed_text = " ".join(words[:8000])
        if len(words) > 8000:
            trimmed_text += "\n\n[Text truncated due to document length]..."
            
        system_instruction = "You are a professional corporate document summarizer."

        if summary_type == "detailed":
            prompt = (
                f"Please write a comprehensive, detailed summary of the following document. "
                f"Highlight all major objectives, key figures, methodologies, and conclusions. "
                f"Structure your response with clear headings and bullet points.\n\n"
                f"Document:\n{trimmed_text}"
            )
        elif summary_type == "section":
            prompt = (
                f"Please read the following document and write a section-by-section summary. "
                f"Identify the main logical parts of the text and outline the primary facts, decisions, "
                f"or policies in each section.\n\n"
                f"Document:\n{trimmed_text}"
            )
        elif summary_type == "focused" and focus_query:
            prompt = (
                f"Please read the following document and write a focused summary addressing ONLY the "
                f"topics/questions described in the Focus Parameter. Ignore unrelated text.\n\n"
                f"Focus Parameter: \"{focus_query}\"\n\n"
                f"Document:\n{trimmed_text}"
            )
        else:
            # "general" summary
            prompt = (
                f"Please write a concise general executive summary (2-3 paragraphs) of the following document. "
                f"Summarize the core purpose and key takeaways.\n\n"
                f"Document:\n{trimmed_text}"
            )

        try:
            logger.info(f"Generating summary type '{summary_type}' (focused: {focus_query is not None})")
            summary = LLMService.execute_prompt(prompt, system_instruction)
            return summary.strip()
        except Exception as e:
            logger.error(f"Error generating summary: {str(e)}")
            return f"Failed to generate summary: {str(e)}"

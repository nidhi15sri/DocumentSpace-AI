import difflib
from typing import Dict, Any, Optional
from backend.app.services.llm_service import LLMService
from backend.app.core.logging import logger

class VersionDiff:
    @staticmethod
    def generate_text_diff(text1: str, text2: str) -> str:
        """
        Generates a standard line-by-line diff using Python's difflib.
        """
        lines1 = text1.splitlines()
        lines2 = text2.splitlines()
        
        # Limit comparison size to avoid massive diff generation times
        diff = difflib.unified_diff(
            lines1[:1000], 
            lines2[:1000], 
            fromfile='Version A', 
            tofile='Version B', 
            lineterm=''
        )
        return "\n".join(diff)

    @staticmethod
    def generate_ai_diff_summary(text1: str, text2: str) -> str:
        """
        Queries the LLM to write a high-level summary of additions, deletions,
        and modifications between the two versions.
        """
        if not text1 or not text2:
            return "Cannot compare empty document contents."

        # Grab a preview of each version
        words1 = text1.split()
        words2 = text2.split()
        preview1 = " ".join(words1[:3000])
        preview2 = " ".join(words2[:3000])
        
        system_instruction = "You are a professional document review auditor."
        
        prompt = (
            f"You are given two versions of a document. Compare them and summarize "
            f"the key differences, additions, deletions, or policy modifications between them. "
            f"Write a concise bulleted summary outlining what has changed.\n\n"
            f"--- VERSION A PREVIEW ---\n"
            f"{preview1}\n\n"
            f"--- VERSION B PREVIEW ---\n"
            f"{preview2}\n\n"
            f"Provide the analysis."
        )

        try:
            logger.info("Generating AI difference summary for document versions...")
            summary = LLMService.execute_prompt(prompt, system_instruction)
            return summary.strip()
        except Exception as e:
            logger.error(f"Error generating AI version diff summary: {str(e)}")
            return f"Failed to generate difference summary: {str(e)}"

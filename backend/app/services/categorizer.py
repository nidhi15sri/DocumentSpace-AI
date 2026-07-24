from typing import List, Optional
from pydantic import BaseModel, Field
from backend.app.services.llm_service import LLMService
from backend.app.core.logging import logger

class CategorizationResponse(BaseModel):
    category: str = Field(description="The matching category name from the allowed list. Default to 'Unknown' if no match fits.")

class Categorizer:
    DEFAULT_CATEGORIES = [
        "HR", "Finance", "Legal", "Sales", "Marketing",
        "Engineering", "Operations", "Procurement", "Research"
    ]

    @staticmethod
    def classify_document(text_sample: str, custom_categories: Optional[List[str]] = None) -> str:
        """
        Runs zero-shot document classification using the LLM.
        Matches text content to predefined or custom list of categories.
        """
        if not text_sample or not text_sample.strip():
            return "Unknown"
        
        if not custom_categories:
            from backend.app.core.database import SessionLocal
            from backend.app.models.document import Department
            db = SessionLocal()
            try:
                depts = db.query(Department).all()
                categories_list = [d.name for d in depts] if depts else Categorizer.DEFAULT_CATEGORIES
            except Exception:
                categories_list = Categorizer.DEFAULT_CATEGORIES
            finally:
                db.close()
        else:
            categories_list = custom_categories
            
        categories_str = ", ".join(categories_list)
        
        prompt = (
            f"You are a document classifier. Classify the following document snippet into exactly one of "
            f"these categories: [{categories_str}, Unknown].\n"
            f"Select 'Unknown' if the text does not fit any category.\n\n"
            f"Document Snippet:\n{text_sample[:1200]}\n"
        )
        
        system_instruction = "You classify enterprise documents based on their contents into corporate department domains."

        try:
            result = LLMService.execute_structured_json(
                prompt=prompt,
                pydantic_schema=CategorizationResponse,
                system_instruction=system_instruction
            )
            
            category = result.get("category", "Unknown").strip()
            # Match case-insensitively to ensure it's in our allowed list
            matched_category = "Unknown"
            for cat in categories_list:
                if cat.lower() == category.lower():
                    matched_category = cat
                    break
            
            logger.info(f"Classified document snippet as: {matched_category}")
            return matched_category
        except Exception as e:
            logger.error(f"Error classifying document: {str(e)}")
            return "Unknown"

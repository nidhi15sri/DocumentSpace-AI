import io
import os
import zipfile
import pandas as pd
from typing import List, Dict, Any, Tuple
from pypdf import PdfReader
from docx import Document as DocxDocument
from pptx import Presentation
from backend.app.core.logging import logger

class DocProcessor:
    @staticmethod
    def extract_text_from_pdf(file_bytes: bytes) -> List[Tuple[int, str]]:
        """Extract text from PDF page by page. Returns list of (page_num, text)."""
        pages = []
        try:
            pdf_file = io.BytesIO(file_bytes)
            reader = PdfReader(pdf_file)
            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                cleaned_text = DocProcessor.clean_text(text)
                if cleaned_text.strip():
                    pages.append((i + 1, cleaned_text))
            logger.info(f"Successfully extracted {len(pages)} pages from PDF")
        except Exception as e:
            logger.error(f"Error extracting PDF: {str(e)}")
            raise ValueError(f"Failed to process PDF file: {str(e)}")
        return pages

    @staticmethod
    def extract_text_from_docx(file_bytes: bytes) -> List[Tuple[int, str]]:
        """Extract text from Word Document. We assign page 1 since docx has fluid layout."""
        try:
            docx_file = io.BytesIO(file_bytes)
            doc = DocxDocument(docx_file)
            text_parts = [p.text for p in doc.paragraphs if p.text.strip()]
            full_text = "\n\n".join(text_parts)
            cleaned_text = DocProcessor.clean_text(full_text)
            logger.info("Successfully extracted text from DOCX")
            return [(1, cleaned_text)] if cleaned_text.strip() else []
        except Exception as e:
            logger.error(f"Error extracting DOCX: {str(e)}")
            raise ValueError(f"Failed to process DOCX file: {str(e)}")

    @staticmethod
    def extract_text_from_pptx(file_bytes: bytes) -> List[Tuple[int, str]]:
        """Extract text from PowerPoint slides. Returns list of (slide_num, text)."""
        slides = []
        try:
            pptx_file = io.BytesIO(file_bytes)
            prs = Presentation(pptx_file)
            for i, slide in enumerate(prs.slides):
                slide_text = []
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_text.append(shape.text)
                text = "\n".join(slide_text)
                cleaned_text = DocProcessor.clean_text(text)
                if cleaned_text.strip():
                    slides.append((i + 1, cleaned_text))
            logger.info(f"Successfully extracted {len(slides)} slides from PPTX")
        except Exception as e:
            logger.error(f"Error extracting PPTX: {str(e)}")
            raise ValueError(f"Failed to process PPTX file: {str(e)}")
        return slides

    @staticmethod
    def extract_text_from_csv(file_bytes: bytes) -> List[Tuple[int, str]]:
        """Extract text from CSV file. Formats each row as text. Returns (1, formatted_text)."""
        try:
            csv_file = io.BytesIO(file_bytes)
            df = pd.read_csv(csv_file)
            # Format row data nicely for semantic search
            rows_str = []
            for index, row in df.iterrows():
                row_items = [f"{col}: {val}" for col, val in row.items() if pd.notna(val)]
                rows_str.append(f"Row {index+1}: " + " | ".join(row_items))
            full_text = "\n".join(rows_str)
            cleaned_text = DocProcessor.clean_text(full_text)
            logger.info("Successfully extracted text from CSV")
            return [(1, cleaned_text)] if cleaned_text.strip() else []
        except Exception as e:
            logger.error(f"Error extracting CSV: {str(e)}")
            raise ValueError(f"Failed to process CSV file: {str(e)}")

    @staticmethod
    def extract_text_from_txt(file_bytes: bytes) -> List[Tuple[int, str]]:
        """Extract text from TXT file."""
        try:
            text = file_bytes.decode("utf-8", errors="ignore")
            cleaned_text = DocProcessor.clean_text(text)
            logger.info("Successfully extracted text from TXT")
            return [(1, cleaned_text)] if cleaned_text.strip() else []
        except Exception as e:
            logger.error(f"Error extracting TXT: {str(e)}")
            raise ValueError(f"Failed to process TXT file: {str(e)}")

    @staticmethod
    def clean_text(text: str) -> str:
        """Standardizes whitespaces and cleans invalid characters."""
        if not text:
            return ""
        # Replace multiple spaces/newlines with single ones
        lines = [line.strip() for line in text.split("\n")]
        cleaned = "\n".join([line for line in lines if line])
        return cleaned

    @staticmethod
    def chunk_document(pages: List[Tuple[int, str]], chunk_size: int = 1000, chunk_overlap: int = 200) -> List[Dict[str, Any]]:
        """
        Chunks text for each page, preserving page numbers in metadata.
        Returns a list of dicts: [{"text": str, "page": int}]
        """
        chunks = []
        for page_num, text in pages:
            if not text:
                continue
            
            # Simple recursive split logic by paragraph and words
            words = text.split(" ")
            current_chunk = []
            current_len = 0
            
            for word in words:
                current_chunk.append(word)
                current_len += len(word) + 1
                
                if current_len >= chunk_size:
                    chunk_text = " ".join(current_chunk)
                    chunks.append({
                        "text": chunk_text,
                        "page": page_num
                    })
                    
                    # Apply overlap: keep the last N words
                    overlap_words = current_chunk[-max(1, int(chunk_overlap/10)):]
                    current_chunk = list(overlap_words)
                    current_len = sum(len(w) + 1 for w in current_chunk)
            
            # Add remaining words
            if current_chunk:
                chunk_text = " ".join(current_chunk)
                chunks.append({
                    "text": chunk_text,
                    "page": page_num
                })
                
        return chunks

    @staticmethod
    def extract_from_zip(file_bytes: bytes) -> List[Dict[str, Any]]:
        """
        Extract and process files from ZIP file.
        Returns a list of dicts: [{"filename": str, "content_type": str, "pages": List[Tuple[int, str]]}]
        """
        processed_files = []
        try:
            zip_file = io.BytesIO(file_bytes)
            with zipfile.ZipFile(zip_file) as archive:
                for file_name in archive.namelist():
                    # Skip directories and special files
                    if file_name.endswith("/") or file_name.startswith("__MACOSX") or file_name.startswith("."):
                        continue
                    
                    file_data = archive.read(file_name)
                    ext = os.path.splitext(file_name)[1].lower()
                    
                    try:
                        pages = []
                        content_type = ""
                        if ext == ".pdf":
                            pages = DocProcessor.extract_text_from_pdf(file_data)
                            content_type = "application/pdf"
                        elif ext in [".docx", ".doc"]:
                            pages = DocProcessor.extract_text_from_docx(file_data)
                            content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                        elif ext in [".pptx", ".ppt"]:
                            pages = DocProcessor.extract_text_from_pptx(file_data)
                            content_type = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
                        elif ext == ".csv":
                            pages = DocProcessor.extract_text_from_csv(file_data)
                            content_type = "text/csv"
                        elif ext in [".txt", ".md"]:
                            pages = DocProcessor.extract_text_from_txt(file_data)
                            content_type = "text/plain"
                        else:
                            logger.info(f"Skipping unsupported file extension {ext} inside ZIP: {file_name}")
                            continue
                        
                        if pages:
                            processed_files.append({
                                "filename": file_name,
                                "content_type": content_type,
                                "pages": pages
                            })
                    except Exception as e:
                        logger.error(f"Error processing {file_name} inside ZIP: {str(e)}")
                        continue
            logger.info(f"Successfully processed {len(processed_files)} files from ZIP")
        except Exception as e:
            logger.error(f"Error extracting ZIP archive: {str(e)}")
            raise ValueError(f"Failed to extract ZIP file: {str(e)}")
        
        return processed_files

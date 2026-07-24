import os
import shutil
import uuid
from typing import List, Optional, Tuple
from pathlib import Path
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status, Query
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.models.user import User, UserRole
from backend.app.models.document import Document, DocumentVersion, CategoryStatus, Department
from backend.app.models.audit import AuditLog
from backend.app.schemas.document import DocumentResponse, DocumentDetailResponse, CategoryUpdate, CompareVersionsResponse
from backend.app.services.auth_service import get_current_user, RoleChecker
from backend.app.services.doc_processor import DocProcessor
from backend.app.services.vector_service import vector_service
from backend.app.services.duplicate_detector import DuplicateDetector
from backend.app.services.categorizer import Categorizer
from backend.app.services.summarizer import Summarizer
from backend.app.services.version_diff import VersionDiff

router = APIRouter(prefix="/documents", tags=["Documents"])

def save_uploaded_file(filename: str, file_bytes: bytes, subfolder: str) -> Tuple[str, Path]:
    """Helper to save file to local disk and return relative path and absolute path."""
    unique_name = f"{uuid.uuid4()}_{filename}"
    folder_path = settings.BASE_DIR / "storage" / subfolder
    folder_path.mkdir(parents=True, exist_ok=True)
    abs_path = folder_path / unique_name
    
    with abs_path.open("wb") as buffer:
        buffer.write(file_bytes)
        
    rel_path = f"storage/{subfolder}/{unique_name}"
    return rel_path, abs_path

def process_and_index_file(
    db: Session,
    user: User,
    filename: str,
    file_bytes: bytes,
    rel_path: str,
    mime_type: str,
    size_bytes: int
) -> Document:
    """
    Core business logic helper:
    Extracts text -> chunking -> zero-shot categorizing -> check duplicates
    -> DB insertion -> Vector DB upsert.
    Supports uploading as a new document or a new version if name matches.
    """
    # 1. Calculate SHA-256 Checksum
    checksum = DuplicateDetector.calculate_checksum(file_bytes)
    
    # Check if exact duplicate exists
    existing_dup = DuplicateDetector.check_exact_duplicate(db, checksum)
    if existing_dup:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An identical document already exists in the system: '{existing_dup.name}'"
        )
    
    # 2. Extract Text Page by Page
    ext = os.path.splitext(filename)[1].lower()
    pages = []
    if ext == ".pdf":
        pages = DocProcessor.extract_text_from_pdf(file_bytes)
    elif ext in [".docx", ".doc"]:
        pages = DocProcessor.extract_text_from_docx(file_bytes)
    elif ext in [".pptx", ".ppt"]:
        pages = DocProcessor.extract_text_from_pptx(file_bytes)
    elif ext == ".csv":
        pages = DocProcessor.extract_text_from_csv(file_bytes)
    elif ext in [".txt", ".md"]:
        pages = DocProcessor.extract_text_from_txt(file_bytes)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {ext}"
        )
        
    if not pages:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The uploaded file contains no extractable text."
        )

    # Compile full text
    full_text = "\n\n".join(text for _, text in pages)
    
    # 3. Categorization (zero-shot LLM based on first 1000 characters)
    predicted_category = Categorizer.classify_document(full_text[:1200])
    
    # 4. Check if document with exact filename exists for this user (to create new version)
    existing_doc = db.query(Document).filter(
        Document.name == filename,
        Document.created_by == user.id,
        Document.is_deleted == False
    ).first()
    
    if existing_doc:
        # Create a new version
        new_version_num = existing_doc.version + 1
        
        # Read old version file for comparison
        old_version_text = ""
        try:
            old_abs_path = settings.BASE_DIR / existing_doc.file_path
            if old_abs_path.exists():
                with old_abs_path.open("rb") as f:
                    old_bytes = f.read()
                    # extract
                    old_ext = os.path.splitext(existing_doc.name)[1].lower()
                    old_pages = []
                    if old_ext == ".pdf":
                        old_pages = DocProcessor.extract_text_from_pdf(old_bytes)
                    elif old_ext in [".docx", ".doc"]:
                        old_pages = DocProcessor.extract_text_from_docx(old_bytes)
                    elif old_ext in [".pptx", ".ppt"]:
                        old_pages = DocProcessor.extract_text_from_pptx(old_bytes)
                    elif old_ext == ".csv":
                        old_pages = DocProcessor.extract_text_from_csv(old_bytes)
                    else:
                        old_pages = DocProcessor.extract_text_from_txt(old_bytes)
                    old_version_text = "\n\n".join(t for _, t in old_pages)
        except Exception as err:
            logger.error(f"Failed to read old version text: {str(err)}")
            
        # Generate difference summary between old version and new version
        diff_summary = VersionDiff.generate_ai_diff_summary(old_version_text, full_text)
        
        # Create version entry
        doc_version = DocumentVersion(
            document_id=existing_doc.id,
            version=new_version_num,
            file_path=rel_path,
            change_summary=diff_summary,
            created_by=user.id
        )
        db.add(doc_version)
        
        # Update main document pointer
        existing_doc.version = new_version_num
        existing_doc.file_path = rel_path
        existing_doc.checksum = checksum
        existing_doc.size_bytes = size_bytes
        existing_doc.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(existing_doc)
        
        # Re-index chunks: delete old vectors and add new ones
        vector_service.delete_document(existing_doc.id)
        chunks = DocProcessor.chunk_document(pages)
        vector_service.add_documents(existing_doc.id, existing_doc.name, chunks)
        
        # Audit Log version upgrade
        audit = AuditLog(
            user_id=user.id,
            action="UPLOAD_VERSION",
            details=f"Uploaded version {new_version_num} for document '{filename}'",
            ip_address=None
        )
        db.add(audit)
        db.commit()
        
        return existing_doc
    else:
        # Create a new document
        doc = Document(
            name=filename,
            file_path=rel_path,
            mime_type=mime_type,
            size_bytes=size_bytes,
            category=predicted_category,
            category_status=CategoryStatus.PENDING,
            checksum=checksum,
            version=1,
            created_by=user.id
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        
        # Add version 1 to document_versions
        doc_version = DocumentVersion(
            document_id=doc.id,
            version=1,
            file_path=rel_path,
            change_summary="Initial upload",
            created_by=user.id
        )
        db.add(doc_version)
        db.commit()
        
        # 5. Chunk and Index in Vector DB
        chunks = DocProcessor.chunk_document(pages)
        vector_service.add_documents(doc.id, doc.name, chunks)
        
        # Audit Log upload action
        audit = AuditLog(
            user_id=user.id,
            action="UPLOAD",
            details=f"Uploaded document '{filename}' (ID: {doc.id}) classified as '{predicted_category}'",
            ip_address=None
        )
        db.add(audit)
        db.commit()
        
        return doc

@router.post("/upload", response_model=List[DocumentResponse])
async def upload_documents(
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Uploads document files (PDF, DOCX, ZIP, CSV, PPTX, TXT).
    If a ZIP is uploaded, extracts it and processes all contents asynchronously/sequentially.
    Creates new versions if name and user match, otherwise creates new document.
    """
    uploaded_docs = []
    
    for file in files:
        filename = file.filename
        ext = os.path.splitext(filename)[1].lower()
        
        if ext == ".zip":
            # Extract ZIP
            file_bytes = await file.read()
            try:
                zip_contents = DocProcessor.extract_from_zip(file_bytes)
                for item in zip_contents:
                    # Mock upload files since they were extracted in memory
                    extracted_name = item["filename"]
                    extracted_bytes = b"".join(p[1].encode('utf-8') for p in item["pages"]) # rough proxy or parse inside
                    
                    # For ZIP items, write them to disk
                    sub_name = f"{uuid.uuid4()}_{extracted_name}"
                    folder_path = settings.BASE_DIR / "storage" / "uploads"
                    folder_path.mkdir(parents=True, exist_ok=True)
                    abs_path = folder_path / sub_name
                    
                    # We need the original raw bytes of the file. So we extract from ZIP directly
                    # Let's read from the zip again using standard zipfile
                    import zipfile
                    import io
                    with zipfile.ZipFile(io.BytesIO(file_bytes)) as z:
                        raw_bytes = z.read(extracted_name)
                    
                    with abs_path.open("wb") as f:
                        f.write(raw_bytes)
                        
                    rel_path = f"storage/uploads/{sub_name}"
                    
                    doc = process_and_index_file(
                        db=db,
                        user=current_user,
                        filename=extracted_name,
                        file_bytes=raw_bytes,
                        rel_path=rel_path,
                        mime_type=item["content_type"],
                        size_bytes=len(raw_bytes)
                    )
                    uploaded_docs.append(doc)
            except Exception as e:
                logger.error(f"Failed to process ZIP file {filename}: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Failed to unpack ZIP archive: {str(e)}"
                )
        else:
            # Standard single file
            file_bytes = await file.read()
            rel_path, abs_path = save_uploaded_file(filename, file_bytes, "uploads")
            doc = process_and_index_file(
                db=db,
                user=current_user,
                filename=filename,
                file_bytes=file_bytes,
                rel_path=rel_path,
                mime_type=file.content_type,
                size_bytes=file.size
            )
            uploaded_docs.append(doc)
            
    return uploaded_docs

@router.get("", response_model=List[DocumentResponse])
def get_documents(
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve all non-deleted documents. Optional filter by category."""
    query = db.query(Document).filter(Document.is_deleted == False)
    if category:
        query = query.filter(Document.category == category)
    
    # If the user is an Employee, they can only view their own documents or general categories.
    # For a simple local enterprise workspace, let all roles view documents but log it.
    return query.all()

@router.get("/deleted", response_model=List[DocumentResponse])
def get_deleted_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker([UserRole.ADMIN]))
):
    """Retrieve all soft-deleted documents (Admin/Manager only)."""
    return db.query(Document).filter(Document.is_deleted == True).all()

class DepartmentCreate(BaseModel):
    name: str

@router.get("/departments", response_model=List[str])
def get_departments(db: Session = Depends(get_db)):
    """Retrieve all allowed departments list (open to logged in users)."""
    depts = db.query(Department).all()
    return [d.name for d in depts]

@router.post("/departments", response_model=str)
def create_department(
    dept_in: DepartmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker([UserRole.ADMIN]))
):
    """Creates a new department (Admin only)."""
    name_clean = dept_in.name.strip()
    if not name_clean:
        raise HTTPException(status_code=400, detail="Department name cannot be empty.")
    
    # Check duplicate
    exists = db.query(Department).filter(Department.name == name_clean).first()
    if exists:
        raise HTTPException(status_code=400, detail="Department already exists.")
        
    dept = Department(name=name_clean)
    db.add(dept)
    db.commit()
    return dept.name

@router.delete("/departments/{name}", response_model=str)
def delete_department(
    name: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker([UserRole.ADMIN]))
):
    """Deletes a department by name (Admin only)."""
    dept = db.query(Department).filter(Department.name == name).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
        
    db.delete(dept)
    db.commit()
    return name

@router.get("/{doc_id}", response_model=DocumentDetailResponse)
def get_document_details(
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve document metadata and all historic versions."""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return doc

@router.put("/{doc_id}/category", response_model=DocumentResponse)
def update_document_category(
    doc_id: str,
    category_in: CategoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(RoleChecker([UserRole.ADMIN]))
):
    """Updates/Approves document categorization (Admin/Manager only)."""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        
    old_cat = doc.category
    doc.category = category_in.category
    if category_in.category_status:
        doc.category_status = category_in.category_status
    
    # Audit log category update
    audit = AuditLog(
        user_id=current_user.id,
        action="UPDATE_CATEGORY",
        details=f"Updated document '{doc.name}' category from '{old_cat}' to '{category_in.category}'",
        ip_address=None
    )
    db.add(audit)
    db.commit()
    db.refresh(doc)
    
    return doc

@router.post("/{doc_id}/restore", response_model=DocumentResponse)
def restore_document(
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Restores a soft-deleted document."""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    if not doc.is_deleted:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Document is not deleted")
        
    doc.is_deleted = False
    
    # Re-index elements into Vector DB by re-extracting text
    try:
        abs_path = settings.BASE_DIR / doc.file_path
        if abs_path.exists():
            with abs_path.open("rb") as f:
                file_bytes = f.read()
                ext = os.path.splitext(doc.name)[1].lower()
                pages = []
                if ext == ".pdf":
                    pages = DocProcessor.extract_text_from_pdf(file_bytes)
                elif ext in [".docx", ".doc"]:
                    pages = DocProcessor.extract_text_from_docx(file_bytes)
                elif ext in [".pptx", ".ppt"]:
                    pages = DocProcessor.extract_text_from_pptx(file_bytes)
                elif ext == ".csv":
                    pages = DocProcessor.extract_text_from_csv(file_bytes)
                else:
                    pages = DocProcessor.extract_text_from_txt(file_bytes)
                
                chunks = DocProcessor.chunk_document(pages)
                vector_service.add_documents(doc.id, doc.name, chunks)
    except Exception as e:
        logger.error(f"Failed to re-index restored document {doc.name}: {str(e)}")
        
    # Audit log restore
    audit = AuditLog(
        user_id=current_user.id,
        action="RESTORE",
        details=f"Restored document '{doc.name}'",
        ip_address=None
    )
    db.add(audit)
    db.commit()
    db.refresh(doc)
    return doc

@router.delete("/{doc_id}")
def delete_document(
    doc_id: str,
    permanent: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Deletes a document.
    - Soft delete: hides document from standard search/retrieve, removes vectors from Qdrant.
    - Permanent delete: purges metadata database row and physically deletes all saved version files (Admin/Manager only).
    """
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        
    if permanent:
        # Check permissions
        if current_user.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to permanently purge documents."
            )
            
        # Physical deletion of all files in all versions
        for version in doc.versions:
            file_abs = settings.BASE_DIR / version.file_path
            if file_abs.exists():
                try:
                    os.remove(file_abs)
                except Exception as e:
                    logger.error(f"Failed to delete file {file_abs}: {str(e)}")
        
        # Remove from vector db
        vector_service.delete_document(doc.id)
        
        # Audit Log
        audit = AuditLog(
            user_id=current_user.id,
            action="PURGE",
            details=f"Permanently purged document '{doc.name}' and all historical versions",
            ip_address=None
        )
        db.add(audit)
        
        # Delete from DB
        db.delete(doc)
        db.commit()
        return {"detail": "Document permanently purged successfully."}
        
    else:
        # Soft delete
        doc.is_deleted = True
        
        # Remove vectors from Vector DB so it doesn't appear in QA/Search
        vector_service.delete_document(doc.id)
        
        # Audit Log
        audit = AuditLog(
            user_id=current_user.id,
            action="SOFT_DELETE",
            details=f"Soft deleted document '{doc.name}'",
            ip_address=None
        )
        db.add(audit)
        db.commit()
        return {"detail": "Document soft-deleted successfully."}

@router.post("/{doc_id}/summarize")
def summarize_document(
    doc_id: str,
    summary_type: str = Query("general", description="general, detailed, section, focused"),
    focus_query: Optional[str] = Query(None, description="Topic to focus on"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generates LLM summaries of document text content."""
    doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        
    # Read text content of current document version
    try:
        abs_path = settings.BASE_DIR / doc.file_path
        with abs_path.open("rb") as f:
            file_bytes = f.read()
            ext = os.path.splitext(doc.name)[1].lower()
            pages = []
            if ext == ".pdf":
                pages = DocProcessor.extract_text_from_pdf(file_bytes)
            elif ext in [".docx", ".doc"]:
                pages = DocProcessor.extract_text_from_docx(file_bytes)
            elif ext in [".pptx", ".ppt"]:
                pages = DocProcessor.extract_text_from_pptx(file_bytes)
            elif ext == ".csv":
                pages = DocProcessor.extract_text_from_csv(file_bytes)
            else:
                pages = DocProcessor.extract_text_from_txt(file_bytes)
                
            full_text = "\n\n".join(t for _, t in pages)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read file contents: {str(e)}")
        
    summary = Summarizer.generate_summary(full_text, summary_type, focus_query)
    
    # Log audit
    audit = AuditLog(
        user_id=current_user.id,
        action="SUMMARIZE",
        details=f"Generated '{summary_type}' summary for document '{doc.name}'",
        ip_address=None
    )
    db.add(audit)
    db.commit()
    
    return {"document_id": doc.id, "summary_type": summary_type, "summary": summary}

@router.get("/{doc_id}/compare/{v1}/{v2}", response_model=CompareVersionsResponse)
def compare_document_versions(
    doc_id: str,
    v1: int,
    v2: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Compares two historic document versions, returning the raw unified diff and AI difference summary."""
    doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        
    ver1 = db.query(DocumentVersion).filter(DocumentVersion.document_id == doc_id, DocumentVersion.version == v1).first()
    ver2 = db.query(DocumentVersion).filter(DocumentVersion.document_id == doc_id, DocumentVersion.version == v2).first()
    
    if not ver1 or not ver2:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Specified document versions not found")
        
    def read_text_from_rel_path(rel_path: str, filename: str) -> str:
        abs_path = settings.BASE_DIR / rel_path
        if not abs_path.exists():
            return ""
        with abs_path.open("rb") as f:
            bytes_content = f.read()
            ext = os.path.splitext(filename)[1].lower()
            pages = []
            if ext == ".pdf":
                pages = DocProcessor.extract_text_from_pdf(bytes_content)
            elif ext in [".docx", ".doc"]:
                pages = DocProcessor.extract_text_from_docx(bytes_content)
            elif ext in [".pptx", ".ppt"]:
                pages = DocProcessor.extract_text_from_pptx(bytes_content)
            elif ext == ".csv":
                pages = DocProcessor.extract_text_from_csv(bytes_content)
            else:
                pages = DocProcessor.extract_text_from_txt(bytes_content)
            return "\n\n".join(t for _, t in pages)
            
    text1 = read_text_from_rel_path(ver1.file_path, doc.name)
    text2 = read_text_from_rel_path(ver2.file_path, doc.name)
    
    text_diff = VersionDiff.generate_text_diff(text1, text2)
    ai_summary = VersionDiff.generate_ai_diff_summary(text1, text2)
    
    return CompareVersionsResponse(
        doc_id=doc.id,
        v1=v1,
        v2=v2,
        v1_name=f"{doc.name} (V{v1})",
        v2_name=f"{doc.name} (V{v2})",
        diff_summary=ai_summary,
        text_diff=text_diff
    )

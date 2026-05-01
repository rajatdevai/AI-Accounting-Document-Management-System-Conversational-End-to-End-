from fastapi import APIRouter, Depends, UploadFile, File, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from models.database import get_db
from models.models import Document
from services.document_service import DocumentService
import uuid

router = APIRouter()

@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    org_id: str = "default-org-id" # For assignment demo
):
    # 1. Read file and save locally
    file_bytes = await file.read()
    
    # 2. Register document in DB (Status: processing)
    # Using explicit strings for SQLite compatibility
    doc_id = str(uuid.uuid4())
    default_org_id = "02130000-0000-0000-0000-000000000000"
    
    new_doc = Document(
        id=doc_id,
        org_id=default_org_id, 
        filename=file.filename,
        status="processing"
    )
    db.add(new_doc)
    await db.commit()

    # 3. Trigger Background 'Worker'
    # We pass default_org_id as a string; services handle both or convert as needed.
    doc_service = DocumentService(None, default_org_id) 
    background_tasks.add_task(
        doc_service.process_document_background, 
        doc_id, 
        file_bytes, 
        file.content_type
    )

    return {
        "message": "File uploaded and processing in background",
        "document_id": new_doc.id,
        "status": "processing"
    }

@router.get("/{doc_id}")
async def get_document_status(
    doc_id: uuid.UUID,
    db: AsyncSession = Depends(get_db)
):
    from sqlalchemy import select
    from ...models.models import Document
    
    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalars().first()
    
    if not doc:
        return {"error": "Document not found"}
        
    return {
        "id": doc.id,
        "status": doc.status,
        "filename": doc.filename,
        "extracted_data": doc.extracted_data
    }

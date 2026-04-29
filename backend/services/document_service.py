import asyncio
from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from services.storage_service import StorageService
from services.ocr_service import OCRService
from services.ai_service import OllamaService
from models.models import Document
from uuid import UUID

class DocumentService:
    def __init__(self, db: AsyncSession, org_id: UUID):
        self.db = db
        self.org_id = org_id
        self.storage = StorageService()
        self.ocr = OCRService()
        self.ai = OllamaService()

    async def process_document_background(self, doc_id: UUID, file_bytes: bytes, file_type: str):
        """
        The 'Worker' function. This runs in the background 
        simulating a Redis task.
        """
        print(f"Background task started for document: {doc_id}")
        
        try:
            # 1. Physical Extraction (OCR) - Slow part
            raw_text = await self.ocr.extract_text_from_file(file_bytes, file_type)
            
            # 2. AI Structuring - Slow part
            extracted_json = await self.ai.extract_invoice_data(raw_text)
            
            # 3. Update Database
            from sqlalchemy import update
            from models.models import Document
            
            await self.db.execute(
                update(Document)
                .where(Document.id == doc_id)
                .values(
                    extracted_data=extracted_json,
                    status="completed",
                    confidence_score=95.0 # Mocked for demo
                )
            )
            await self.db.commit()
            print(f"✓ Background task completed for document: {doc_id}")
            
        except Exception as e:
            print(f"✗ Background task failed: {str(e)}")
            # In a real app, we'd update status to 'failed' here

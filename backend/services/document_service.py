import asyncio
from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from services.storage_service import StorageService
from services.ocr_service import OCRService
from services.ai_service import OllamaService
from services.ledger_service import LedgerService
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
            
            # 2. Classification
            intent_data = await self.ai.analyze_intent(raw_text[:300]) # Quick classification using the fast model
            doc_type = "invoice" if "invoice" in raw_text.lower() or intent_data.get("intent") != "unknown" else "receipt"
            
            # 3. AI Structuring - Slow part
            extracted_json = await self.ai.extract_invoice_data(raw_text)
            
            # 4. Update Database (Atomic Transaction to prevent race conditions at 1000 CCU)
            from sqlalchemy import update, select
            from models.models import Document, Invoice, Party
            from models.database import AsyncSessionLocal
            from datetime import date
            
            # Use dedicated session since the incoming REST request session is closed
            async with AsyncSessionLocal() as session:
                async with session.begin_nested():
                    await session.execute(
                        update(Document)
                        .where(Document.id == str(doc_id))
                        .values(
                            extracted_data=extracted_json,
                            status="completed",
                            doc_type=doc_type,
                            confidence_score=95.0
                        )
                    )
                    
                    # Automatically stage the invoice
                    if doc_type == "invoice" and extracted_json.get("total_amount"):
                        # Find or generic party
                        party_result = await session.execute(select(Party).where(Party.org_id == self.org_id).limit(1))
                        party = party_result.scalars().first()
                        if not party:
                            party = Party(org_id=self.org_id, name=extracted_json.get("party_name", "Walk-in Vendor"), party_type="vendor")
                            session.add(party)
                            await session.flush() # Ensure party.id exists
                            
                        new_invoice = Invoice(
                            org_id=self.org_id,
                            invoice_number=extracted_json.get("invoice_number", f"DOC-{str(doc_id)[:8]}"),
                            invoice_type="purchase",
                            party_id=party.id,
                            invoice_date=date.today(),
                            total_amount=extracted_json.get("total_amount", 0.0),
                            status="draft"
                        )
                        session.add(new_invoice)
                        await session.flush() # Get invoice.id

                        # 5. Automatically post to Ledger
                        ledger = LedgerService(session, self.org_id)
                        await ledger.create_ledger_entries_for_invoice(new_invoice.id)
                        
                        print(f"✓ Automatically posted Invoice {new_invoice.invoice_number} to Ledger")

                await session.commit()
            print(f"✓ Background task processing and staging completed for document: {doc_id}")
            
        except Exception as e:
            print(f"✗ Background task failed: {str(e)}")
            # In a real app, we'd update status to 'failed' here

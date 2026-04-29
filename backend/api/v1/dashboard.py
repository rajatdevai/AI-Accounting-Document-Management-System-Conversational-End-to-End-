from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from models.database import get_db
from models.models import LedgerEntry, Invoice, Task, Account
import uuid

router = APIRouter()

# Mock Org ID for demo
DEFAULT_ORG_ID = "02130000-0000-0000-0000-000000000000"

@router.get("/summary")
async def get_summary(db: AsyncSession = Depends(get_db)):
    # Total Revenue (Sum of Invoice totals)
    rev_res = await db.execute(select(func.sum(Invoice.total_amount)).where(Invoice.org_id == DEFAULT_ORG_ID, Invoice.invoice_type == 'sale'))
    revenue = rev_res.scalar() or 0

    # Pending Invoices
    inv_res = await db.execute(select(func.count(Invoice.id)).where(Invoice.org_id == DEFAULT_ORG_ID, Invoice.status != 'paid'))
    pending_invoices = inv_res.scalar() or 0

    # Pending Tasks
    task_res = await db.execute(select(func.count(Task.id)).where(Task.org_id == DEFAULT_ORG_ID, Task.status == 'pending'))
    pending_tasks = task_res.scalar() or 0

    return {
        "revenue": float(revenue),
        "pending_invoices": pending_invoices,
        "pending_tasks": pending_tasks,
        "compliance": 98.2 # Mocked
    }

@router.get("/ledger")
async def get_ledger(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(LedgerEntry).where(LedgerEntry.org_id == DEFAULT_ORG_ID).order_by(LedgerEntry.entry_date.desc()))
    entries = result.scalars().all()
    return [{"id": e.id, "date": e.entry_date, "desc": e.description, "ref": e.reference_number} for e in entries]

@router.get("/invoices")
async def get_invoices(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Invoice).where(Invoice.org_id == DEFAULT_ORG_ID).order_by(Invoice.invoice_date.desc()))
    invoices = result.scalars().all()
    return [{
        "id": i.id, 
        "number": i.invoice_number, 
        "date": i.invoice_date, 
        "amount": float(i.total_amount), 
        "status": i.status,
        "type": i.invoice_type
    } for i in invoices]

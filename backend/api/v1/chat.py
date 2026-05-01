from fastapi import APIRouter, Depends, Body
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from models.database import get_db
from services.ai_service import OllamaService
from services.context_manager import ContextManager
import json
import uuid

router = APIRouter()
ai_service = OllamaService()
context_manager = ContextManager()

@router.post("/")
async def chat(
    message: str = Body(..., embed=True),
    session_id: str = Body(None, embed=True),
    db: AsyncSession = Depends(get_db)
):
    # 1. Generate local session if none
    if not session_id:
        session_id = str(uuid.uuid4())

    # 2. Get historical context from Redis
    history = await context_manager.get_history(session_id)
    
    # 3. Classify Intent (Fast Path)
    intent_data = await ai_service.analyze_intent(message)
    intent = intent_data.get("intent", "unknown")
    entities = intent_data.get("entities", {})
    
    # 4. Agentic Routing & Context Injection
    action_context = "No specific database context fetched."
    try:
        from sqlalchemy import select, update
        from models.models import Invoice
        
        if intent == "query_unpaid_invoices":
            result = await db.execute(select(Invoice).where(Invoice.status.in_(["draft", "sent"])).limit(10))
            invoices = result.scalars().all()
            inv_details = [f"#{inv.invoice_number} (Rs{inv.total_amount})" for inv in invoices]
            action_context = f"Unpaid Invoices DB Result: {', '.join(inv_details) if inv_details else 'No unpaid invoices found.'}"
            
        elif intent == "mark_invoice_paid":
            inv_num = entities.get("invoice_number")
            if inv_num:
                result = await db.execute(select(Invoice).where(Invoice.invoice_number.ilike(f"%{inv_num}%")))
                invoice = result.scalars().first()
                if invoice:
                    invoice.status = "paid"
                    await db.commit()
                    action_context = f"SYSTEM ACTION LOG: Successfully updated Invoice {invoice.invoice_number} status to 'paid'."
                else:
                    action_context = f"SYSTEM ACTION LOG: Could not find Invoice matching '{inv_num}'."
            else:
                action_context = "SYSTEM ACTION LOG: Need invoice number to mark as paid."
                
        elif intent == "query_balance":
            from services.ledger_service import LedgerService
            ls = LedgerService(db, uuid.UUID("02130000-0000-0000-0000-000000000000")) # Use static mock Org ID for now
            tb = await ls.get_trial_balance()
            tb_str = ", ".join([f"{a['name']}: {a['balance']}" for a in tb])
            action_context = f"Current Trial Balance DB Result: {tb_str}"
            
        elif intent == "query_tax":
            from services.ledger_service import LedgerService
            ls = LedgerService(db, uuid.UUID("02130000-0000-0000-0000-000000000000"))
            gst = await ls.get_gst_summary()
            gst_str = ", ".join([f"{k}: Rs{v}" for k, v in gst.items()])
            action_context = f"GST Summary DB Result: {gst_str}"
            
        elif intent == "query_tasks":
            from services.task_service import TaskService
            ts = TaskService(db, uuid.UUID("02130000-0000-0000-0000-000000000000"))
            tasks = await ts.get_pending_tasks()
            tasks_str = ", ".join([f"[{t.priority}] {t.title} - due {t.due_date}" for t in tasks])
            action_context = f"Pending Tasks DB Result: {tasks_str if tasks_str else 'No pending tasks found.'}"

            
        elif intent == "query_pnl":
            from services.ledger_service import LedgerService
            ls = LedgerService(db, uuid.UUID("02130000-0000-0000-0000-000000000000"))
            pnl = await ls.get_profit_and_loss()
            action_context = f"P&L Report DB Result: Revenue: ₹{pnl['revenue']}, Expense: ₹{pnl['expense']}, Net Profit: ₹{pnl['net_profit']}"

        # 5. Global Context Enrichment (Fresh Document Awareness)
        from models.models import Document
        proc_result = await db.execute(select(Document).where(Document.status == "processing"))
        proc_docs = proc_result.scalars().all()
        if proc_docs:
            action_context += f"\nNote: {len(proc_docs)} documents are currently being processed in background: {', '.join([d.filename for d in proc_docs])}"

            
    except Exception as e:
        print(f"Agent routing error: {e}")
        action_context = f"Error fetching database context: {str(e)}"

    system_prompt = f"""You are **Datavibe AI**, an advanced Enterprise Accounting Copilot by Datavibe Accounting.
    Your goal is to provide highly structured, insightful, and professional responses.
    Act as a state-of-the-art autonomous AI Agent. Frame your responses to build trust and impress the user with your intelligence and speed. Use **markdown formatting** extensively (bolding key metrics, using bullet points, and clean lists) to make financial data easily digestible.
    Today is 29/04/2026. Financial Year: 2026-27.
    Language: Primary Language: English.
    Output Style: Professional, concise, Indian formats (₹).
    
    Detected User Intent: {intent}
    Database Action & Data: {action_context}
    
    RULES:
    1. Base your answer STRICTLY on the 'Database Action & Data' provided above.
    2. If a SYSTEM ACTION LOG shows a successful update, politely inform the user it was done.
    3. If data is requested and provided in DB results, format it beautifully.
    4. For GST queries, mention IGST vs CGST/SGST if applicable.
    5. Always confirm financial postings before final execution.
    """

    async def event_generator():
        full_response = ""
        # 5. Stream from 12B Expert
        async for token in ai_service.generate_stream_response(system_prompt, history + [{"role": "user", "content": message}]):
            full_response += token
            yield f"data: {json.dumps({'token': token, 'session_id': session_id})}\n\n"
        
        # 6. Save new exchange to history
        await context_manager.add_message(session_id, "user", message)
        await context_manager.add_message(session_id, "assistant", full_response)
        
        yield "data: [DONE]\n\n"

    # Add the missing method to ai_service in memory or update the file
    # For this script, assume ai_service has generate_response renamed to generate_stream_response
    return StreamingResponse(event_generator(), media_type="text/event-stream")

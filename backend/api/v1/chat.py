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
    
    # 3. Classify Intent (Fast Path - 4B)
    intent = await ai_service.classify_intent(message)
    
    # 4. Fetch context-specific data based on intent
    # Note: In a full project, we'd have various 'Agents' here.
    # For now, we enhance the system prompt with relevant static context.
    system_prompt = f"""You are FinAI, an expert Indian Accounting Assistant.
    Today is 29/04/2026. Financial Year: 2026-27.
    Language: Primary Language: English. (Support Hindi only if explicitly asked).
    Output Style: Professional, concise, Indian formats (₹).
    Detected User Intent: {intent}
    
    RULES:
    1. For GST queries, mention IGST vs CGST/SGST if applicable.
    2. For Invoice creation, ask for Party Name, GSTIN, and Amount if missing.
    3. Always confirm financial postings before final execution.
    4. Stay strictly within the accounting domain.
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

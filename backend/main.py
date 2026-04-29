from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from models.database import engine, Base
from api.v1.chat import router as chat_router
from api.v1.documents import router as doc_router
from api.v1.dashboard import router as dashboard_router

app = FastAPI(title="Datavibe Accounting System")

# CORS Setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.get("/health")
async def health_check():
    return {"status": "ok", "async_worker": "ready"}

# Include routers
app.include_router(chat_router, prefix="/api/v1/chat", tags=["Chat"])
app.include_router(doc_router, prefix="/api/v1/documents", tags=["Documents"])
app.include_router(dashboard_router, prefix="/api/v1/dashboard", tags=["Dashboard"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

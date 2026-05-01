# Datavibe: Conversational AI Accounting for Indian SMBs

Axiom is a production-grade, multi-tenant accounting and document management system. It leverages local Large Language Models (Gemma 3) to provide a conversational interface for GST/TDS compliance, double-entry bookkeeping, and automated financial document extraction.

## 🚀 Key Features

- **Conversational Accounting**: Query balances, create invoices, and check GST liability via a real-time streaming chat.
- **Double-Entry Ledger**: A professional-grade atomic ledger system ensuring financial integrity (Debit/Credit balance enforcement).
- **AI Document Extraction**: Automated OCR and data structuring for invoices and receipts using Tesseract and Gemma 12B.
- **GST/TDS Compliance**: Built-in logic for Indian tax laws, including State-Code aware GST (CGST/SGST/IGST) and TDS tracking.
- **Async Worker System**: Non-blocking background processing for heavy document analysis.
- **Premium UI**: High-fidelity dark-mode interface built with React 18 and Tailwind CSS.

## 🧠 Advanced AI Orchestration

- **Multi-Agent 'Scout-Expert' Handoff**: A specialized Gemma 3:4B "Scout" classifies user intent and hands off the interaction to a 12B "Expert" for complex document structuring.
- **Financial Guardrails**: Custom-tuned system prompts prevent the AI from generating incorrect tax advice (Hallucination mitigation).
- **Human-In-The-Loop (HITL)**: Crucial accounting operations like Ledger Posting require explicit user confirmation before final DB commit.
- **Context & Memory Management**: A Redis-backed sliding window manages short-term conversational threads, while the Postgres store maintains long-term financial context.

## 🛠️ Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React 18, Vite, Tailwind CSS, Zustand, Lucide Icons |
| **Backend** | FastAPI (Python 3.11), SQLAlchemy (Async), Uvicorn |
| **AI Models** | Gemma 3 (12B Expert & 4B Classifier) via Ollama |
| **Database** | PostgreSQL 16 (Relational & Audit Store) |
| **Messaging** | Redis (Sliding Window Context Management) |
| **Storage** | Local Filesystem / MinIO (S3 Compatible) |

## 🏗️ Project Structure

```text
├── backend/
│   ├── api/v1/         # API Routers (Chat, Documents)
│   ├── models/         # SQLAlchemy Models (Ledger, Invoices, Tasks)
│   ├── services/       # Core Logic (AI, Ledger, OCR, Storage)
│   ├── main.py         # Application Entry Point
│   └── seed_db.py      # Demo Data Initialization
├── frontend/
│   ├── src/components/ # Chat & UI Components
│   ├── src/store/      # State Management (Zustand)
│   └── tailwind.config # Premium Theme Configuration
└── docker-compose.yml  # Infrastructure Automation
```

## ⚙️ Quick Start (Native Windows Mode)

1. **Install Prerequisites**: PostgreSQL, Ollama, and Python 3.11.
2. **Setup Database**: Create a DB named `accounting` in Postgres.
3. **Configure Environment**: Update `.env` with your Postgres password.
4. **Seed Data**: 
   ```cmd
   cd backend && python seed_db.py
   ```
5. **Run Services**:
   - Backend: `uvicorn main:app --reload`
   - Frontend: `npm run dev`

## ⚖️ License
Proprietary / Assignment Submission
"# AI-Accounting-Document-Management-System-Conversational-End-to-End-" 

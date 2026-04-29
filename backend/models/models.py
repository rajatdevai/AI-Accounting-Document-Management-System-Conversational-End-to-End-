import uuid
from datetime import datetime, date
from typing import List, Optional
from sqlalchemy import Column, String, Integer, Numeric, Date, ForeignKey, Enum, Text, DateTime, JSON, Boolean
from sqlalchemy.orm import relationship
from .base import CoreBase, Base

class Organisation(Base):
    __tablename__ = "organisations"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    gstin = Column(String(15), unique=True)
    pan = Column(String(10), unique=True)
    address = Column(Text)
    state_code = Column(String(2))
    financial_year_start = Column(Date, default=lambda: date(date.today().year, 4, 1))
    timezone = Column(String(50), default="Asia/Kolkata")
    created_at = Column(DateTime, default=datetime.utcnow)

class User(Base):
    __tablename__ = "users"
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String(36), ForeignKey("organisations.id"))
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    role = Column(String(50)) # owner, admin, accountant, viewer
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

class Party(CoreBase):
    __tablename__ = "parties"
    party_type = Column(String(20)) # customer, vendor, both
    name = Column(String(255), nullable=False)
    gstin = Column(String(15))
    pan = Column(String(10))
    email = Column(String(255))
    phone = Column(String(20))
    address = Column(Text)
    state_code = Column(String(2))
    payment_terms_days = Column(Integer, default=30)
    is_active = Column(Boolean, default=True)

class Account(CoreBase):
    __tablename__ = "accounts"
    code = Column(String(20), nullable=False)
    name = Column(String(255), nullable=False)
    type = Column(String(50)) # asset, liability, equity, revenue, expense
    subtype = Column(String(100))
    parent_id = Column(String(36), ForeignKey("accounts.id"), nullable=True)
    is_system = Column(Boolean, default=False)
    opening_balance = Column(Numeric(15, 2), default=0)

class LedgerEntry(CoreBase):
    __tablename__ = "ledger_entries"
    entry_date = Column(Date, nullable=False, default=date.today)
    reference_number = Column(String(50))
    description = Column(Text)
    entry_type = Column(String(20)) # journal, payment, receipt, contra
    document_id = Column(String(36), nullable=True)
    narration = Column(Text)
    lines = relationship("LedgerLine", back_populates="entry")

class LedgerLine(CoreBase):
    __tablename__ = "ledger_lines"
    entry_id = Column(String(36), ForeignKey("ledger_entries.id"), nullable=False)
    account_id = Column(String(36), ForeignKey("accounts.id"), nullable=False)
    party_id = Column(String(36), ForeignKey("parties.id"), nullable=True)
    debit = Column(Numeric(15, 2), default=0)
    credit = Column(Numeric(15, 2), default=0)
    gst_type = Column(String(10)) # CGST, SGST, IGST, none
    gst_rate = Column(Numeric(5, 2), default=0)
    entry = relationship("LedgerEntry", back_populates="lines")

class Invoice(CoreBase):
    __tablename__ = "invoices"
    invoice_number = Column(String(50), nullable=False)
    invoice_type = Column(String(20)) # sale, purchase
    party_id = Column(String(36), ForeignKey("parties.id"), nullable=False)
    invoice_date = Column(Date, nullable=False)
    due_date = Column(Date)
    subtotal = Column(Numeric(15, 2), default=0)
    taxable_amount = Column(Numeric(15, 2), default=0)
    cgst = Column(Numeric(15, 2), default=0)
    sgst = Column(Numeric(15, 2), default=0)
    igst = Column(Numeric(15, 2), default=0)
    total_amount = Column(Numeric(15, 2), default=0)
    status = Column(String(20), default="draft") # draft, sent, paid, overdue
    ledger_entry_id = Column(String(36), ForeignKey("ledger_entries.id"), nullable=True)

class ChatSession(CoreBase):
    __tablename__ = "chat_sessions"
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    title = Column(String(255))
    messages = relationship("ChatMessage", back_populates="session")

class ChatMessage(CoreBase):
    __tablename__ = "chat_messages"
    session_id = Column(String(36), ForeignKey("chat_sessions.id"), nullable=False)
    role = Column(String(20)) # user, assistant, system
    content = Column(Text, nullable=False)
    intent = Column(String(50))
    session = relationship("ChatSession", back_populates="messages")

class Document(CoreBase):
    __tablename__ = "documents"
    uploaded_by = Column(String(36), ForeignKey("users.id"))
    filename = Column(String(255))
    file_path = Column(String(512))
    doc_type = Column(String(50))
    status = Column(String(20), default="uploaded")
    extracted_data = Column(JSON)
    confidence_score = Column(Numeric(5, 2))

class Task(CoreBase):
    __tablename__ = "tasks"
    title = Column(String(255), nullable=False)
    description = Column(Text)
    due_date = Column(Date)
    status = Column(String(20), default="pending")
    priority = Column(String(10), default="medium")
    assigned_to = Column(String(36), ForeignKey("users.id"))
    reminder_sent = Column(Boolean, default=False)

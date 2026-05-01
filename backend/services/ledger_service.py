from decimal import Decimal
from typing import List, Optional
from uuid import UUID
from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from ..models.models import LedgerEntry, LedgerLine, Account, Invoice

class LedgerService:
    def __init__(self, db: AsyncSession, org_id: UUID):
        self.db = db
        self.org_id = org_id

    async def post_transaction(
        self,
        entry_date: date,
        description: str,
        lines: List[dict], # List of {account_id, debit, credit, party_id, gst_type, gst_rate}
        reference_number: Optional[str] = None,
        entry_type: str = "journal"
    ) -> LedgerEntry:
        """
        Core Double-Entry Posting Logic.
        Validates that Sum(Debit) == Sum(Credit) before committing.
        """
        total_debit = sum(Decimal(str(line.get("debit", 0))) for line in lines)
        total_credit = sum(Decimal(str(line.get("credit", 0))) for line in lines)

        if abs(total_debit - total_credit) > Decimal("0.01"):
            raise ValueError(f"Transaction does not balance! Debit: {total_debit}, Credit: {total_credit}")

        # Create the parent Entry
        entry = LedgerEntry(
            org_id=self.org_id,
            entry_date=entry_date,
            description=description,
            reference_number=reference_number,
            entry_type=entry_type
        )
        self.db.add(entry)
        await self.db.flush() # Get entry ID

        # Create the Lines
        for line_data in lines:
            line = LedgerLine(
                org_id=self.org_id,
                entry_id=entry.id,
                account_id=line_data["account_id"],
                party_id=line_data.get("party_id"),
                debit=Decimal(str(line_data.get("debit", 0))),
                credit=Decimal(str(line_data.get("credit", 0))),
                gst_type=line_data.get("gst_type", "none"),
                gst_rate=line_data.get("gst_rate", 0)
            )
            self.db.add(line)

        await self.db.commit()
        return entry

    async def get_account_by_code(self, code: str) -> Optional[Account]:
        result = await self.db.execute(
            select(Account).where(Account.org_id == self.org_id, Account.code == code)
        )
        return result.scalars().first()

    async def get_trial_balance(self) -> List[dict]:
        """Calculates current balance for all accounts in the Org by summing ledger lines."""
        from sqlalchemy import func
        result = await self.db.execute(
            select(
                Account.name, 
                Account.code, 
                Account.type,
                func.coalesce(func.sum(LedgerLine.debit), Decimal('0')) - func.coalesce(func.sum(LedgerLine.credit), Decimal('0'))
            )
            .outerjoin(LedgerLine, Account.id == LedgerLine.account_id)
            .where(Account.org_id == self.org_id)
            .group_by(Account.id)
        )
        # Using Decimal to avoid precision loss in high concurrency / volume
        return [
            {
                "name": row[0],
                "code": row[1],
                "type": row[2],
                # Debit balance matches Positive value
                "balance": float(row[3])
            }
            for row in result.all() if float(row[3]) != 0
        ]

    async def get_gst_summary(self) -> dict:
        """Calculates total CGST, SGST, IGST from Ledger Lines"""
        from sqlalchemy import func
        result = await self.db.execute(
            select(
                LedgerLine.gst_type, 
                func.coalesce(func.sum(LedgerLine.credit), Decimal('0')) - func.coalesce(func.sum(LedgerLine.debit), Decimal('0'))
            )
            .where(LedgerLine.org_id == self.org_id)
            .where(LedgerLine.gst_type.in_(["CGST", "SGST", "IGST"]))
            .group_by(LedgerLine.gst_type)
        )
        
        summary = {"CGST": 0.0, "SGST": 0.0, "IGST": 0.0}
        for row in result.all():
            if row[0]:
                summary[row[0].upper()] = float(row[1])
            
        return summary

    async def get_profit_and_loss(self) -> dict:
        """Calculates Revenue vs Expense to generate P&L"""
        from sqlalchemy import func
        result = await self.db.execute(
            select(
                Account.type,
                func.sum(LedgerLine.credit - LedgerLine.debit)
            )
            .join(LedgerLine, Account.id == LedgerLine.account_id)
            .where(Account.org_id == self.org_id)
            .where(Account.type.in_(["revenue", "expense"]))
            .group_by(Account.type)
        )
        
        pnl = {"revenue": 0.0, "expense": 0.0, "net_profit": 0.0}
        for row in result.all():
            if row[0] == "revenue":
                pnl["revenue"] = float(row[1]) # Revenue normally has credit balance
            elif row[0] == "expense":
                pnl["expense"] = -float(row[1]) # Expenses have debit balance, so credit-debit is negative
        
        pnl["net_profit"] = pnl["revenue"] - pnl["expense"]
        return pnl

    async def create_ledger_entries_for_invoice(self, invoice_id: str) -> Optional[LedgerEntry]:
        """
        Automatically generates double-entry records for a purchase invoice.
        Debit: Office Expenses (4000)
        Credit: Accounts Payable (2000)
        """
        # 1. Fetch Invoice
        result = await self.db.execute(select(Invoice).where(Invoice.id == invoice_id))
        invoice = result.scalars().first()
        if not invoice:
            return None

        # 2. Get Accounts
        ap_account = await self.get_account_by_code("2000")
        expense_account = await self.get_account_by_code("4000")
        
        if not ap_account or not expense_account:
            # Fallback if accounts don't exist (though they should)
            return None

        # 3. Create Lines
        lines = [
            {
                "account_id": expense_account.id,
                "debit": invoice.total_amount,
                "credit": 0,
                "party_id": invoice.party_id
            },
            {
                "account_id": ap_account.id,
                "debit": 0,
                "credit": invoice.total_amount,
                "party_id": invoice.party_id
            }
        ]

        # 4. Post
        entry = await self.post_transaction(
            entry_date=invoice.invoice_date,
            description=f"Auto-generated entry for Invoice {invoice.invoice_number}",
            lines=lines,
            reference_number=invoice.invoice_number,
            entry_type="purchase"
        )
        
        # 5. Link Entry to Invoice
        invoice.ledger_entry_id = entry.id
        await self.db.commit()
        
        return entry

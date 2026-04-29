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
        """Calculates current balance for all accounts in the Org."""
        # Simple implementation for Assignment MVP
        result = await self.db.execute(
            select(Account.name, Account.code, Account.type)
            .where(Account.org_id == self.org_id)
        )
        accounts = result.all()
        # In production, we'd sum ledger lines here.
        return [{"name": a.name, "code": a.code, "type": a.type, "balance": 0} for a in accounts]

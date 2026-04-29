import asyncio
import uuid
from datetime import date, timedelta
from models.database import AsyncSessionLocal, engine
from models.models import Base, Organisation, Account, User, Invoice, Party

# MUST MATCH dashboard.py and chat.py
DEFAULT_ORG_ID = "02130000-0000-0000-0000-000000000000"

async def seed():
    # Ensure tables exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


    async with AsyncSessionLocal() as db:
        # Check if org exists
        from sqlalchemy import select
        res = await db.execute(select(Organisation).where(Organisation.id == DEFAULT_ORG_ID))
        if res.scalar():
            print("✓ Database already seeded.")
            return

        # 1. Create Org
        org = Organisation(
            id=DEFAULT_ORG_ID,
            name="Datavibe Demo Corp",
            gstin="27AAAAA0000A1Z5",
            pan="AAAAA0000A",
            state_code="27"
        )
        db.add(org)
        await db.flush()

        # 2. Create Default User
        user = User(
            org_id=DEFAULT_ORG_ID,
            email="admin@datavibe.com",
            hashed_password="secret",
            full_name="Datavibe Admin",
            role="owner"
        )
        db.add(user)

        # 3. Create Basic Chart of Accounts
        coa = [
            Account(org_id=DEFAULT_ORG_ID, code="1000", name="Cash in Hand", type="asset", is_system=True),
            Account(org_id=DEFAULT_ORG_ID, code="2000", name="Accounts Payable", type="liability", is_system=True),
            Account(org_id=DEFAULT_ORG_ID, code="3000", name="Sales Revenue", type="revenue", is_system=True),
            Account(org_id=DEFAULT_ORG_ID, code="4000", name="Office Expenses", type="expense", is_system=True),
        ]
        db.add_all(coa)
        
        # 4. Add a dummy Party
        party = Party(
            org_id=DEFAULT_ORG_ID,
            name="Global Tech Solutions",
            party_type="customer",
            gstin="27BBBBB1111B1Z1"
        )
        db.add(party)
        await db.flush()

        # 5. Create some Actionable Invoices
        invoices = [
            Invoice(
                org_id=DEFAULT_ORG_ID,
                invoice_number="INV-2026-001",
                invoice_type="sale",
                party_id=party.id,
                invoice_date=date.today() - timedelta(days=5),
                due_date=date.today() + timedelta(days=25),
                total_amount=45000.00,
                status="sent"
            ),
            Invoice(
                org_id=DEFAULT_ORG_ID,
                invoice_number="INV-2026-002",
                invoice_type="sale",
                party_id=party.id,
                invoice_date=date.today() - timedelta(days=2),
                due_date=date.today() + timedelta(days=28),
                total_amount=12200.50,
                status="paid"
            ),
             Invoice(
                org_id=DEFAULT_ORG_ID,
                invoice_number="PUR-2026-001",
                invoice_type="purchase",
                party_id=party.id,
                invoice_date=date.today() - timedelta(days=1),
                total_amount=8000.00,
                status="pending"
            )
        ]
        db.add_all(invoices)

        await db.commit()
        print("SUCCESS: Seeded Datavibe with demo invoices and accounts.")

if __name__ == "__main__":
    asyncio.run(seed())

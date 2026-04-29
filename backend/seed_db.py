import asyncio
import uuid
from models.database import AsyncSessionLocal, engine
from models.models import Base, Organisation, Account, User

async def seed():
    # Ensure tables exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # 1. Create Org
        org_id = str(uuid.uuid4())
        org = Organisation(
            id=org_id,
            name="Rajat SMB Services",
            gstin="27AAAAA0000A1Z5",
            pan="AAAAA0000A",
            state_code="27"
        )
        db.add(org)
        await db.commit()
        print(f"✓ Created Org: {org.name}")

        # 2. Create Default User
        user = User(
            org_id=org_id,
            email="admin@rajat.com",
            hashed_password="secret",
            full_name="Rajat Admin",
            role="owner"
        )
        db.add(user)
        await db.commit()
        print("✓ Created Admin User")

        # 3. Create Basic Chart of Accounts
        coa = [
            Account(org_id=org_id, code="1000", name="Cash in Hand", type="asset", is_system=True),
            Account(org_id=org_id, code="2000", name="Accounts Payable", type="liability", is_system=True),
            Account(org_id=org_id, code="3000", name="Sales Revenue", type="revenue", is_system=True),
            Account(org_id=org_id, code="4000", name="Office Expenses", type="expense", is_system=True),
        ]
        db.add_all(coa)
        await db.commit()
        print("✓ Seeded Chart of Accounts")

if __name__ == "__main__":
    asyncio.run(seed())

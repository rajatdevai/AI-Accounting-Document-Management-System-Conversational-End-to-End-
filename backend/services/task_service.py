from typing import List, Optional
from uuid import UUID
from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from ..models.models import Task

class TaskService:
    def __init__(self, db: AsyncSession, org_id: UUID):
        self.db = db
        self.org_id = org_id

    async def get_pending_tasks(self) -> List[Task]:
        """Fetches all pending tasks for the organization."""
        result = await self.db.execute(
            select(Task)
            .where(Task.org_id == self.org_id)
            .where(Task.status == "pending")
        )
        return list(result.scalars().all())

    async def create_task(self, title: str, description: str, due_date: Optional[date] = None, priority: str = "medium") -> Task:
        """Creates a new workflow task."""
        new_task = Task(
            org_id=self.org_id,
            title=title,
            description=description,
            due_date=due_date,
            status="pending",
            priority=priority
        )
        self.db.add(new_task)
        await self.db.commit()
        return new_task

    async def update_task_status(self, task_id: UUID, new_status: str) -> Optional[Task]:
        """Updates task status, e.g. marking it as completed."""
        result = await self.db.execute(select(Task).where(Task.id == str(task_id), Task.org_id == self.org_id))
        task = result.scalars().first()
        if task:
            task.status = new_status
            await self.db.commit()
            return task
        return None

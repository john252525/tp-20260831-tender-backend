import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.tender_source import TenderSource
from app.models.task import Task
from app.schemas.tender_sources import TenderSourceCreateRequest, TenderSourceUpdateRequest
from app.services.encryption_service import encryption_service
from app.workers.tasks import sync_tenders_task
from datetime import datetime, timezone

router = APIRouter()

# ... существующие GET/POST/PUT/PATCH/DELETE/test-connection ...

@router.post('/{source_id}/sync', status_code=status.HTTP_202_ACCEPTED)
async def sync_source(source_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    source = await db.get(TenderSource, source_id)
    if not source:
        raise NotFoundError('Источник не найден')

    task = Task(
        task_type='SYNC_TENDERS',
        status='PENDING',
        entity_type='tender_source',
        entity_id=source.id,
        progress_percent=0.0,
        input_data={'source_id': str(source_id)}
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    # Ставим Celery-задачу
    celery_result = sync_tenders_task.delay(str(task.id))
    task.celery_task_id = celery_result.id
    await db.commit()

    return {
        'success': True,
        'data': {
            'task_id': str(task.id),
            'status': 'ACCEPTED',
            'estimated_time_seconds': 120,
            'check_url': f'/api/v1/tasks/{task.id}'
        }
    }

import uuid
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select, func, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.tender import Tender
from app.models.tender_source import TenderSource
from app.models.tender_document import TenderDocument
from app.models.tender_position import TenderPosition
from app.models.tender_requirements import TenderRequirements
from app.models.tender_status_history import TenderStatusHistory
from app.models.task import Task
from app.models.category import Category
from app.schemas.tenders import TenderCreateRequest, TenderUpdateRequest, ReprocessRequest, SearchSuppliersRequest, ConfirmSuppliersRequest
from app.services.tender_processor import process_tender
from app.services.supplier_search import search_suppliers_for_tender
from app.workers.tasks import process_tender_task, search_suppliers_task

router = APIRouter()

MANUAL_SOURCE_ID = uuid.UUID('00000000-0000-0000-0000-000000000001')

# ... существующие list_tenders, stats, get_tender, patch, timeline ...

@router.post('', status_code=status.HTTP_201_CREATED)
async def create_tender(payload: TenderCreateRequest, db: AsyncSession = Depends(get_db)):
    source = await db.get(TenderSource, MANUAL_SOURCE_ID)
    if not source:
        raise NotFoundError('Источник для ручного ввода не найден')

    tender = Tender(
        source_id=MANUAL_SOURCE_ID,
        source_tender_id=uuid.uuid4().hex,
        title=payload.title,
        description=payload.description,
        nmck=payload.nmck,
        published_at=payload.published_at,
        deadline_at=payload.deadline_at,
        customer_name=payload.customer_name,
        customer_inn=payload.customer_inn,
        customer_kpp=payload.customer_kpp,
        platform=payload.platform,
        source_url=payload.source_url,
        status='NEW'
    )
    db.add(tender)
    await db.flush()

    history = TenderStatusHistory(tender_id=tender.id, status='NEW', previous_status=None, note='Создан вручную')
    db.add(history)
    await db.commit()
    await db.refresh(tender)

    if not payload.skip_auto_processing:
        task = Task(
            task_type='PROCESS_TENDER',
            status='PENDING',
            entity_type='tender',
            entity_id=tender.id,
            progress_percent=0.0,
            input_data={'tender_id': str(tender.id)}
        )
        db.add(task)
        await db.commit()
        await db.refresh(task)
        celery_result = process_tender_task.delay(str(task.id))
        task.celery_task_id = celery_result.id
        await db.commit()
        return {'success': True, 'data': {'id': str(tender.id), 'title': tender.title, 'status': tender.status, 'task_id': str(task.id)}}

    return {'success': True, 'data': {'id': str(tender.id), 'title': tender.title, 'status': tender.status}}

@router.post('/{tender_id}/reprocess', status_code=status.HTTP_202_ACCEPTED)
async def reprocess_tender(tender_id: uuid.UUID, payload: ReprocessRequest, db: AsyncSession = Depends(get_db)):
    tender = await db.get(Tender, tender_id)
    if not tender:
        raise NotFoundError('Тендер не найден')

    task = Task(
        task_type='PROCESS_TENDER',
        status='PENDING',
        entity_type='tender',
        entity_id=tender.id,
        progress_percent=0.0,
        input_data={'tender_id': str(tender_id), 'from_stage': payload.from_stage}
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    celery_result = process_tender_task.delay(str(task.id))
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

@router.post('/{tender_id}/search-suppliers', status_code=status.HTTP_202_ACCEPTED)
async def search_suppliers(tender_id: uuid.UUID, payload: SearchSuppliersRequest, db: AsyncSession = Depends(get_db)):
    tender = await db.get(Tender, tender_id)
    if not tender:
        raise NotFoundError('Тендер не найден')

    task = Task(
        task_type='SEARCH_SUPPLIERS',
        status='PENDING',
        entity_type='tender',
        entity_id=tender_id,
        progress_percent=0.0,
        input_data={
            'tender_id': str(tender_id),
            'max_suppliers': payload.max_suppliers,
            'channels': payload.channels,
            'priority_order': payload.priority_order,
        }
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    celery_result = search_suppliers_task.delay(str(task.id))
    task.celery_task_id = celery_result.id
    await db.commit()

    return {
        'success': True,
        'data': {
            'task_id': str(task.id),
            'status': 'ACCEPTED',
            'estimated_time_seconds': 30,
            'check_url': f'/api/v1/tasks/{task.id}'
        }
    }

# Остальные эндпоинты (get_supplier_search_results, confirm_suppliers) остаются без изменений.

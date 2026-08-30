from uuid import UUID
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.tasks import TaskStatus

router = APIRouter()

@router.get('/{task_id}')
async def get_task_status(
    task_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Заглушка: возвращает статус COMPLETED для любого task_id.
    Полноценная реализация появится вместе с Celery."""
    # TODO: брать данные из таблицы tasks, когда она будет создана
    return {
        'success': True,
        'data': {
            'id': str(task_id),
            'celery_task_id': None,
            'task_type': 'BULK_IMPORT',
            'status': 'COMPLETED',
            'progress_percent': 100.0,
            'entity_type': None,
            'entity_id': None,
            'result_summary': 'Заглушка: задача выполнена',
            'error_message': None,
            'created_at': None,
            'started_at': None,
            'completed_at': None
        }
    }

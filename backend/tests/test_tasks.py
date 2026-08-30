import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient, ASGITransport

@pytest.mark.asyncio
async def test_get_task_status(app_without_auth):
    task_id = '123e4567-e89b-12d3-a456-426614174000'
    mock_session = AsyncMock()
    with patch('app.api.v1.tasks.get_db') as mock_get_db:
        mock_get_db.return_value = mock_session
        transport = ASGITransport(app=app_without_auth)
        async with AsyncClient(transport=transport, base_url='http://test') as client:
            response = await client.get(f'/api/v1/tasks/{task_id}')
    assert response.status_code == 200
    data = response.json()
    assert data['success'] is True
    assert data['data']['status'] == 'COMPLETED'
    assert data['data']['progress_percent'] == 100.0

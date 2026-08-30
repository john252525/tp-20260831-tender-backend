import pytest
from unittest.mock import patch, AsyncMock
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.mark.asyncio
async def test_health_without_token():
    with patch('app.api.v1.system.engine.connect') as mock_engine_connect, patch('app.api.v1.system.redis.from_url') as mock_redis_from_url:
        mock_conn = AsyncMock()
        mock_conn.execute = AsyncMock(return_value=None)
        mock_conn_context = AsyncMock()
        mock_conn_context.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_conn_context.__aexit__ = AsyncMock(return_value=None)
        mock_engine_connect.return_value = mock_conn_context

        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=True)
        mock_redis.aclose = AsyncMock(return_value=None)
        mock_redis_from_url.return_value = mock_redis

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url='http://test') as client:
            response = await client.get('/api/v1/health')
    assert response.status_code == 200
    data = response.json()
    assert data['data']['components']['database'] == 'healthy'
    assert data['data']['components']['redis'] == 'healthy'
    assert data['data']['status'] == 'healthy'

@pytest.mark.asyncio
async def test_health_db_failure():
    with patch('app.api.v1.system.engine.connect', side_effect=Exception('DB unavailable')), patch('app.api.v1.system.redis.from_url') as mock_redis_from_url:
        mock_redis = AsyncMock()
        mock_redis.ping = AsyncMock(return_value=True)
        mock_redis.aclose = AsyncMock(return_value=None)
        mock_redis_from_url.return_value = mock_redis

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url='http://test') as client:
            response = await client.get('/api/v1/health')
    assert response.status_code == 200
    data = response.json()
    assert data['data']['components']['database'] == 'unhealthy'
    assert data['data']['status'] == 'degraded'

@pytest.mark.asyncio
async def test_metrics_without_token():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://test') as client:
        response = await client.get('/api/v1/metrics')
    assert response.status_code == 200
    assert 'text/plain' in response.headers['content-type']

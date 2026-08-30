import pytest
from unittest.mock import AsyncMock
from app.core.middleware import RateLimitMiddleware

@pytest.mark.asyncio
async def test_rate_limit_uses_personal_limit_from_scope():
    async def fake_app(scope, receive, send):
        await send({'type': 'http.response.start', 'status': 200, 'headers': []})
        await send({'type': 'http.response.body', 'body': b'', 'more_body': False})
        return

    middleware = RateLimitMiddleware(fake_app)

    scope1 = {
        'type': 'http',
        'path': '/api/v1/test',
        'headers': [(b'x-api-token', b'rate-limited-token')],
        'api_token_rate_limit': 1,
    }
    receive = AsyncMock()
    send = AsyncMock()
    await middleware(scope1, receive, send)
    assert send.await_count == 2
    args, _ = send.call_args_list[0]
    assert args[0]['status'] == 200

    send.reset_mock()
    scope2 = {
        'type': 'http',
        'path': '/api/v1/test',
        'headers': [(b'x-api-token', b'rate-limited-token')],
        'api_token_rate_limit': 1,
    }
    await middleware(scope2, receive, send)
    assert send.await_count == 2
    args, _ = send.call_args_list[0]
    assert args[0]['status'] == 429

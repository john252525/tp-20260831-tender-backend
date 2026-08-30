from fastapi import APIRouter
from app.api.v1 import system, tokens, settings, categories, tasks

api_router = APIRouter()
api_router.include_router(system.router, tags=['System'])
api_router.include_router(tokens.router, prefix='/tokens', tags=['Tokens'])
api_router.include_router(settings.router, prefix='/settings', tags=['Settings'])
api_router.include_router(categories.router, prefix='/categories', tags=['Categories'])
api_router.include_router(tasks.router, prefix='/tasks', tags=['Tasks'])

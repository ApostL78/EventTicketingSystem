from fastapi import APIRouter

from app.api.v1.endpoints import events, tickets


api_router = APIRouter()
api_router.include_router(tickets.router, prefix="/tickets", tags=["tickets"])
api_router.include_router(events.router, prefix="/admin/events", tags=["admin"])

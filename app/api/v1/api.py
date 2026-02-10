from fastapi import APIRouter

from app.api.v1.endpoints import admin_auth, admin_locks, events, tickets


api_router = APIRouter()
api_router.include_router(tickets.router, prefix="/tickets", tags=["tickets"])
api_router.include_router(events.router, prefix="/admin/events", tags=["admin"])
api_router.include_router(admin_locks.router, prefix="/admin/locks", tags=["admin-locks"])
api_router.include_router(admin_auth.router, prefix="/admin", tags=["admin-auth"])
